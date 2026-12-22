"""Download the public GGUFs from Hugging Face or an explicit HF_ENDPOINT mirror."""
import hashlib
import os
from pathlib import Path
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parent / "models"
ENDPOINT = os.environ.get("HF_ENDPOINT", "https://huggingface.co").rstrip("/")
REPO = ENDPOINT + "/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/resolve/main/"
WEIGHTS = {
    "IQ3_XXS": ("Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf", 15537914144,
                "6c9edd5ee7913f23bb57160408b0f9c7acf9d92354b84dcaba7bdbc0a0e5b033"),
    "Q3_K": ("Qwen4-35B-A3B-GSQ-RCO-Q3_K-00001-of-00002.gguf", 16614736160,
             "9dfb9b4696d471f16497e8053fd209550858f3dd64ebee7e2572a6e76cfc54f5"),
}
TABLE = ("ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf", 21760487616,
         "537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e")
BLOCK = 64 * 1024**2


def part(remote, size, start):
    end = min(start + BLOCK, size) - 1
    path = ROOT / (Path(remote).name + f".{start}.part")
    if path.exists() and path.stat().st_size == end - start + 1:
        return path
    for attempt in range(8):
        cmd = ["curl.exe", "-q", "-fsSL", "--connect-timeout", "12", "--speed-time", "25",
               "--speed-limit", "100000", "--max-time", "360", "--range", f"{start}-{end}",
               "-o", str(path), "-w", "%{response_code}", REPO + remote]
        if attempt % 2 == 0:
            cmd += ["--noproxy", "*"]
        r = subprocess.run(cmd, capture_output=True)
        if r.returncode == 0 and r.stdout == b"206" and path.stat().st_size == end - start + 1:
            return path
        print("retry", start, r.returncode, r.stdout, flush=True)
        time.sleep(attempt + 1)
    raise RuntimeError(f"Could not download {remote} at {start}")


def fetch(remote, size, sha):
    dest = ROOT / Path(remote).name
    if dest.exists():
        with dest.open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != sha:
                raise ValueError(f"SHA256 mismatch for {dest}")
        return
    start = time.monotonic()
    with ThreadPoolExecutor(int(os.getenv("SWARM_DOWNLOAD_WORKERS", "8"))) as pool:
        positions = range(0, size, BLOCK)
        jobs = {pos: pool.submit(part, remote, size, pos) for pos in positions}
        for i, job in enumerate(as_completed(jobs.values()), 1):
            job.result()
            elapsed = time.monotonic() - start
            print(f"{dest.name} {i}/{len(jobs)} {elapsed:.1f}s", flush=True)
    h = hashlib.sha256()
    tmp = dest.with_suffix(".tmp")
    with tmp.open("wb") as out:
        for pos in positions:
            data = jobs[pos].result().read_bytes()
            h.update(data)
            out.write(data)
    if h.hexdigest() != sha:
        raise ValueError(f"SHA256 mismatch for {dest}")
    tmp.replace(dest)
    print("verified", dest, sha, flush=True)
    for job in jobs.values():
        job.result().unlink()
