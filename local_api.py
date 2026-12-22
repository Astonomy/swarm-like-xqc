"""Local, authenticated OpenAI-compatible client. No network proxy or redirects."""
from pathlib import Path
import json
import time

import requests

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / ".runtime"
KEY = RUNTIME / "api.key"
PORT = 18184
BASE = f"http://127.0.0.1:{PORT}/v1"
CONFIG = RUNTIME / "config.json"


def client():
    session = requests.Session()
    session.trust_env = False
    session.headers["Authorization"] = "Bearer " + KEY.read_text().strip()
    return session


def complete(prompt, limit=512, *, think=False):
    body = {
        "model": json.loads(CONFIG.read_bytes())["model_name"],
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": limit, "temperature": 0, "chat_template_kwargs": {"enable_thinking": think},
        "stream": True, "stream_options": {"include_usage": True},
    }
    if think:
        body.update(reasoning_effort="low", reasoning_budget_tokens=768)
    content, usage, timing = [], {}, {}
    first = finish = None
    with client() as session:
        start = time.perf_counter()
        with session.post(BASE + "/chat/completions", json=body, stream=True,
                          timeout=(5, 180), allow_redirects=False) as r:
            if r.status_code != 200:
                raise RuntimeError(f"Strata HTTP {r.status_code} {r.text[:300]}")
            for line in r.iter_lines(chunk_size=1):
                if line == b"data: [DONE]":
                    break
                if not line.startswith(b"data:"):
                    continue
                event = json.loads(line[5:])
                if "error" in event:
                    raise RuntimeError(str(event["error"]))
                for choice in event.get("choices", []):
                    piece = choice.get("delta", {}).get("content")
                    if piece:
                        first = first or time.perf_counter()
                        content.append(piece)
                    finish = choice.get("finish_reason") or finish
                usage = event.get("usage") or usage
                timing = event.get("timings") or timing
        wall = time.perf_counter() - start
    if not first or not finish or not usage:
        raise RuntimeError(f"Incomplete Strata answer ({finish=}, {usage=})")
    return {"text": "".join(content), "finish": finish, "input": usage["prompt_tokens"],
            "output": usage["completion_tokens"], "ttft_s": round(first - start, 4),
            "wall_s": round(wall, 4), "e2e_tps": round(usage["completion_tokens"] / wall, 2),
            "timings": timing}
