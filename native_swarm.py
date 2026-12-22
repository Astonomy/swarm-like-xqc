"""Run one official Codex multi-agent session with a local Qwen4 model."""
from contextlib import contextmanager, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time
import tomllib

import requests
import zstandard

from experiment.isolation import monitor
from local_api import BASE, CONFIG, RUNTIME, client
import strata_local

ROOT = Path(__file__).resolve().parent
CLI = ROOT / "experiment/cli/package/vendor/x86_64-pc-windows-msvc/bin/codex.exe"
CLOUD = "https://chatgpt.com/backend-api/codex"
ASTRA = "gpt-6.3-astra"
LOCAL = "qwen4"
CODEX_HOME = Path(os.environ.get("CODEX_HOME", Path.home()/".codex"))
INSTRUCTIONS = """Only the root planner delegates. Use Codex native spawn_agent with
fork_turns="none", model="qwen4", reasoning_effort="low" for independent implementation tasks.
BEFORE spawning, write qwen_tasks/<task_name>.md using apply_patch. This file is the ONLY
assignment the local worker can read. The chat message body is unavailable across providers.
Include exclusive target files, relevant paths, constraints and acceptance checks. Use a fresh
task_name each time, no follow-up messages. Local workers never delegate.
Workers share one GPU. Do not forward history or images. Write long modules in small patches.
Wait for completion with native tools. Review the actual changes before integrating.
Do not start Blender, Docker or WSL during this session. Never launch nested AI CLIs."""


def catalog(path, worker_instructions, context):
    cache = CODEX_HOME/"models_cache.json"
    models = json.loads(cache.read_bytes())["models"]
    planner = next((m for m in models if m["slug"] == ASTRA),None)
    if not planner:
        raise RuntimeError(f"{ASTRA} is missing from {cache}. Refresh your ChatGPT login in Codex.")
    worker = dict(slug=LOCAL, display_name="Qwen4 (Strata)", description="Local implementation worker",
                  base_instructions="You are a local coding worker. A NEW_TASK for /root/NAME means first read "
                  "qwen_tasks/NAME.md via Get-Content -LiteralPath. This is your actual assignment even when "
                  "the message says unreadable. If missing, report blocked immediately. Do not guess or "
                  "explore unrelated files. Use apply_patch for edits. Never delegate, read secrets or "
                  "launch other AI, Blender, Docker or WSL. Verify the change and report a concise summary.",
                  priority=2, visibility="list", supported_in_api=True, shell_type="unified_exec",
                  default_reasoning_level="low", supported_reasoning_levels=[
                      {"effort":"low", "description":"Local worker"}],
                  # Leave room for generation, tool results and token-count differences.
                  context_window=context, max_context_window=context, auto_compact_token_limit=context*3//4,
                  truncation_policy={"mode":"tokens","limit":1200},
                  input_modalities=["text"], experimental_supported_tools=[],
                  default_reasoning_summary="none", support_verbosity=False,
                  apply_patch_tool_type="freeform", tool_mode="direct", multi_agent_version="v2",
                  node_repl_disabled=True)
    if worker_instructions:
        worker["base_instructions"] += "\n" + worker_instructions
    path.write_text(json.dumps({"models":[planner,worker]}), encoding="utf8")


def output_limit(requested, ceiling):
    """Zero leaves the remaining context to Strata. Respect smaller client limits."""
    if requested is None or requested in (0,-1):
        return ceiling
    return min(requested,ceiling) if ceiling else requested


class Router(BaseHTTPRequestHandler):
    """The client shares one provider across threads. Dispatch only by exact model ID."""
    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.path != self.server.route + "/responses" or self.headers.get("Origin"):
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 0 < size <= 64*1024**2:
                return self.send_error(413)
            raw = self.rfile.read(size)
            if self.headers.get("Content-Encoding") == "zstd":
                raw = zstandard.ZstdDecompressor().decompress(raw, max_output_size=64*1024**2)
            body = json.loads(raw)
            model = body["model"]
        except (ValueError, KeyError, TypeError, zstandard.ZstdError):
            return self.send_error(400)
        try:
            if model == LOCAL:
                self.local(body)
            elif model == ASTRA:
                self.cloud(raw)
            else:
                self.send_error(400,"Model not enabled")
        except (OSError, requests.RequestException, RuntimeError) as exc:
            print("Router:",model,type(exc).__name__,file=sys.stderr,flush=True)
            if not getattr(self,"started",False):
                self.send_error(502)

    def cloud(self, raw):
        if not self.headers.get("Authorization"):
            return self.send_error(401)
        skip = {"host","connection","content-encoding","content-length","transfer-encoding",
                "accept-encoding","proxy-authorization","cookie"}
        headers = {k:v for k,v in self.headers.items() if k.lower() not in skip}
        headers["Accept-Encoding"] = "identity"
        with requests.post(CLOUD+"/responses",data=raw,headers=headers,timeout=(15,360),
                           stream=True,allow_redirects=False) as res:
            self.relay(res)

    def local(self, body):
        row = {"id":secrets.token_hex(8), "model":self.server.local_model}
        with self.server.gpu:
            t = time.monotonic()
            try:
                with monitor(row):
                    body["model"] = self.server.local_model
                    body["max_output_tokens"] = output_limit(body.get("max_output_tokens"),self.server.ceiling)
                    row.update(max_output_tokens=body["max_output_tokens"],context_window=self.server.context)
                    with client() as api, api.post(BASE+"/responses",json=body,stream=True,
                            allow_redirects=False, timeout=(5,360)) as res:
                        self.relay(res,row)
                    if "output" not in row:
                        row["error"] = "Missing local completion"
            except Exception as exc:
                row["error"] = type(exc).__name__
                raise
            finally:
                row["wall_s"] = round(time.monotonic()-t,4)
                with self.server.log.open("a",encoding="utf8") as log:
                    print(json.dumps(row),file=log)

    def relay(self, res, row=None):
        self.send_response(res.status_code)
        for k,v in res.headers.items():
            if k.lower() in ("content-type","retry-after","x-request-id") or k.lower().startswith("x-codex-"):
                self.send_header(k,v)
        self.end_headers()
        self.started = True
        if row is None or res.status_code != 200:
            for chunk in res.iter_content(chunk_size=1024):
                self.wfile.write(chunk)
            return
        for line in res.iter_lines(chunk_size=512):
            if line.startswith(b"data:") and (b'"response.completed"' in line or b'"response.incomplete"' in line):
                event = json.loads(line[5:])
                if event.get("type") in ("response.completed","response.incomplete"):
                    data = event["response"]
                    usage = data["usage"]
                    row.update(response=data["id"], input=usage["input_tokens"], output=usage["output_tokens"],
                               timings=data.get("timings"))
                    if event["type"]=="response.incomplete":
                        row["error"] = "Incomplete local response"
            self.wfile.write(line+b"\n")


@contextmanager
def provider(log, *, worker_instructions=""):
    config = json.loads(CONFIG.read_bytes())
    local = config["model_name"]
    args = config["args"]
    context = int(args[args.index("--max-context")+1])
    ceiling = int(os.environ.get("QWEN4_MAX_OUTPUT_TOKENS","0"))
    if ceiling < 0:
        raise ValueError("QWEN4_MAX_OUTPUT_TOKENS must be zero or a positive integer")
    if not local.startswith("qwen4-") or not strata_local.running():
        raise RuntimeError("Start the local Strata Qwen4 service first")
    with ThreadingHTTPServer(("127.0.0.1",0),Router) as server:
        server.route = "/"+secrets.token_urlsafe(24)
        server.gpu = threading.Lock()
        server.local_model = local
        server.ceiling = ceiling
        server.context = context
        server.log = log
        path = log.parent/"native-models.json"
        catalog(path, worker_instructions, context)
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield {"model_provider":"hybrid", "model_catalog_json":str(path.resolve()),
                   "model_providers.hybrid.name":"Codex and local Strata",
                   "model_providers.hybrid.base_url":f"http://127.0.0.1:{server.server_port}{server.route}",
                   "model_providers.hybrid.wire_api":"responses",
                   "model_providers.hybrid.requires_openai_auth":True,
                   "model_providers.hybrid.supports_websockets":False,
                   "model_providers.hybrid.stream_idle_timeout_ms":600000,
                   "features.multi_agent_v2":True,"agents.default_subagent_model":LOCAL,
                   "agents.default_subagent_reasoning_effort":"low"}
        finally:
            server.shutdown()
            thread.join()


def main():
    args = sys.argv[1:]
    if args and args[0] in ("--help","-h","--version","-V"):
        return subprocess.call([str(CLI),*args])
    log = RUNTIME/("native-"+time.strftime("%Y%m%d-%H%M%S")+f"-{os.getpid()}")
    log.mkdir()
    owns = not strata_local.running()
    with monitor({}):
        if owns:
            with redirect_stdout(sys.stderr):
                strata_local.start()
        try:
            with provider(log/"qwen.jsonl") as cfg:
                cfg.update({"model_reasoning_effort":"high","features.apps":False,
                            "features.plugins":False,"features.memories":False,
                            "web_search":"disabled","developer_instructions":INSTRUCTIONS})
                # Desktop tool schemas alone can push the first worker request above 12K.
                user_config = CODEX_HOME/"config.toml"
                if user_config.exists():
                    servers = tomllib.loads(user_config.read_text(encoding="utf-8-sig")).get("mcp_servers",{})
                    for name in {"node_repl","cua_repl","swarm"}.intersection(servers):
                        cfg[f"mcp_servers.{name}.enabled"] = False
                cmd = [str(CLI),"-m",ASTRA]
                for key,value in cfg.items():
                    cmd.extend(["-c",key+"="+json.dumps(value)])
                return subprocess.call(cmd+args)
        finally:
            if owns:
                strata_local.stop()


if __name__ == "__main__":
    raise SystemExit(main())
