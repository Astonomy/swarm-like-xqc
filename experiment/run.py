"""Launch a fresh native Codex process per treatment. Run only one trial at a time."""
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import psutil

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from local_api import BASE, client
from isolation import BLOCK, monitor, running, now as timestamp
import strata_local
import strategy
import native_swarm

CLI = ROOT / "cli/package/vendor/x86_64-pc-windows-msvc/bin/codex.exe"
MODEL = "gpt-6.3-astra"
OUT = ROOT / "batch-native"
EFFORT = "high"



def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path,data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf8")


def hashes(folder):
    return {f.relative_to(folder).as_posix():sha(f.read_bytes()) for f in sorted(folder.rglob("*")) if f.is_file()}


def run(folder,log,arm,phase,feedback):
    if arm=="C":
        with native_swarm.provider(log/"qwen.jsonl",worker_instructions=strategy.LOCAL_WORKER) as settings:
            return launch(folder,log,arm,phase,feedback,settings)
    return launch(folder,log,arm,phase,feedback,{})


def launch(folder,log,arm,phase,feedback,settings):
    task="blender"
    initial=sha(json.dumps(hashes(folder),sort_keys=True).encode())
    cfg = {"model_reasoning_effort":EFFORT, "features.multi_agent_v2":arm!="A",
           "features.multi_agent":arm!="A","features.apps":False,"features.plugins":False,
           "features.memories":False, "web_search":"disabled","approval_policy":"never",
           "windows.sandbox":"unelevated",
           **settings}
    cmd = [str(CLI),"exec","--ignore-user-config","--skip-git-repo-check","--json",
           "-C",str(folder),"-m",MODEL,"-s","workspace-write",
           "--subagents" if arm!="A" else "--no-subagents"]
    reference = ROOT/"style-reference.jpg"
    cmd.extend(["--image",str(reference)])
    if (folder/"contact.png").exists():
        cmd.extend(["--image",str(folder/"contact.png")])
    for k,v in cfg.items():
        cmd.extend(["-c",k+"="+json.dumps(v)])
    cmd.append("-")
    env = {k:v for k,v in os.environ.items() if not k.startswith("CODEX_") and k not in
           ("HF_TOKEN","OPENAI_API_KEY","VIRTUAL_ENV")}
    env.update(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    task_body = (ROOT/"brief.md").read_text(encoding="utf8")
    limit = 3600 if phase=="initial" else 900
    now = datetime.now(timezone.utc)
    deadline = now+timedelta(seconds=limit)
    prompt = f"""Complete the task in your current directory. You have {limit} seconds including tools and permitted checks. Hard deadline {deadline.isoformat()} UTC. Finish once complete.
{strategy.role(arm, phase!="initial")}
Only use the provided workspace and tools. Do not read other workspaces, parent files, other submissions, evaluation harnesses, history or outside resources. No online research. Respect the global karpathy-guidelines instruction for coding. Do not invoke any other AI CLI. Keep outputs in this directory.

First read API.md before any implementation. All gpt-6.3-astra calls must use high.
{task_body}
{feedback}"""
    (log/"prompt.txt").write_text(prompt,encoding="utf8")
    data = dict(task=task, arm=arm, budget=limit, task_sha256=sha(task_body.encode()), initial=initial,
                start=now.isoformat(), model=MODEL, effort=EFFORT, phase=phase, command=[v if not v.startswith("model_providers.hybrid.base_url=") else
                    "model_providers.hybrid.base_url=<ephemeral-loopback>" for v in cmd],
                native_qwen=arm=="C",style_sha256=sha(reference.read_bytes()))
    meta = log/"record.json"
    meta.write_text(json.dumps(data,indent=2))
    print(task,arm,now.isoformat(),flush=True)
    t=time.monotonic()
    with (log/"events.jsonl").open("wb") as out,(log/"stderr.log").open("wb") as err:
        proc=subprocess.Popen(cmd,cwd=folder,env=env,stdin=subprocess.PIPE,stdout=out,stderr=err,
                              creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            proc.communicate(prompt.encode(),timeout=limit)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
            data["timeout"]=isinstance(exc,subprocess.TimeoutExpired)
            root=psutil.Process(proc.pid)
            for child in reversed(root.children(recursive=True)):
                try:
                    child.terminate()
                except psutil.NoSuchProcess:
                    pass
            proc.kill()
            proc.wait()
            if not data["timeout"]:
                raise
    data.update(seconds=round(time.monotonic()-t,3),exit=proc.returncode,
                end=datetime.now(timezone.utc).isoformat())
    meta.write_text(json.dumps(data,indent=2))
    print(task,arm,data["seconds"],proc.returncode,flush=True)
    for line in (log/"events.jsonl").read_text(encoding="utf8").splitlines():
        item=json.loads(line).get("item",{})
        if item.get("type")=="agent_message":
            (log/"final.md").write_text(item["text"],encoding="utf8")
    if proc.returncode and not data.get("timeout"):
        raise SystemExit(proc.returncode)


def copy_for_repair(previous,folder):
    # A sandbox-created copy inherits the trial's write permissions on Windows.
    env={k:v for k,v in os.environ.items() if not k.startswith("CODEX_")}
    subprocess.run([str(CLI),"sandbox","-C",str(folder),"-c",'windows.sandbox="unelevated"',
                    "-P",":workspace","--",sys.executable,"-c",
                    "import shutil,sys; from pathlib import Path; "
                    "shutil.copytree(sys.argv[1],'.',dirs_exist_ok=True,"
                    "ignore=shutil.ignore_patterns('contact.png','__pycache__')); "
                    "p=Path('engine.py'); p.is_file() and p.write_bytes(p.read_bytes())",
                    str(previous)],cwd=folder,env=env,check=True,timeout=90)


def seal_timeout(folder,log):
    rec=json.loads((log/"record.json").read_bytes())
    if not rec.get("timeout") or rec["phase"]=="initial" or not (folder/"engine.py").exists():
        return False
    cutoff=datetime.fromisoformat(rec["end"]).timestamp()
    if any(f.stat().st_mtime>cutoff for f in folder.rglob("*") if f.is_file()):
        raise RuntimeError("Modification after deadline")
    save(log/"files.json",hashes(folder))
    print("Using on-disk repair checkpoint at timeout",log,flush=True)
    return True


def generate(arm, phase="initial", previous=None, feedback="", contact=None):
    import shutil
    folder=OUT/"work"/phase/arm
    log=OUT/"logs"/phase/arm
    seal=log/"files.json"
    if seal.is_file():
        if hashes(folder)!=json.loads(seal.read_bytes()):
            raise RuntimeError(f"Changed submission {folder}")
        return folder
    if (log/"record.json").is_file() and (log/"guard.json").is_file() and seal_timeout(folder,log):
        return folder
    if log.exists() or folder.exists():
        raise FileExistsError(f"Inspect interrupted trial {log}")
    while any(arm=="C" or n.lower().startswith("blender") for n in running(BLOCK).values()):
        print(timestamp(),"Waiting for free resources",running(BLOCK),flush=True)
        time.sleep(20)
    log.mkdir(parents=True)
    folder.mkdir(parents=True)
    if previous:
        copy_for_repair(previous,folder)
    else:
        for name in ("API.md","check_modules.py"):
            shutil.copyfile(ROOT/name,folder/name)
    if contact:
        shutil.copyfile(contact,folder/"contact.png")
    guard={}
    owns=False
    try:
        with monitor(guard,require_idle=arm=="C"):
            if arm=="C" and not strata_local.running():
                strata_local.start()
                owns=True
            try:
                run(folder,log,arm,phase,feedback)
            finally:
                if owns:
                    strata_local.stop()
                elif arm=="C" and strata_local.running():
                    with client() as api:
                        api.post(BASE+"/unload",json={},timeout=60).raise_for_status()
    finally:
        save(log/"guard.json",guard)
    rec=json.loads((log/"record.json").read_bytes())
    if rec.get("timeout") and seal_timeout(folder,log):
        return folder
    if rec["exit"] or not (log/"final.md").exists():
        raise RuntimeError(f"Trial incomplete {log}")
    if arm=="C" and phase=="initial":
        requests=log/"qwen.jsonl"
        if not requests.exists() or not any(json.loads(line).get("output") for line in requests.read_bytes().splitlines()):
            raise RuntimeError("No completed local Qwen4 response")
    save(seal,hashes(folder))
    return folder


def initial():
    if not (ROOT/"style-reference.jpg").is_file():
        raise SystemExit("Provide experiment/style-reference.jpg first. See README.md.")
    if not CLI.is_file():
        raise SystemExit("Install the pinned official CLI with uv run install_codex.py first.")
    for arm in "ABC":
        generate(arm)
    if not (OUT/"initial.json").exists():
        save(OUT/"initial.json",dict(closed=timestamp(),digests={
            a:sha((OUT/"logs/initial"/a/"files.json").read_bytes()) for a in "ABC"}))


if __name__=="__main__":
    initial()
