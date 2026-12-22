"""Project-local Strata 0.2.34 for Windows x64, NVIDIA CUDA 13."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tarfile
import time
import zipfile

import psutil

import download
from local_api import BASE, CONFIG, KEY, PORT, RUNTIME, client

CONTROL = RUNTIME / "control"
ENGINE = RUNTIME / "engine"
READY = RUNTIME / "ready.json"
SERVER = CONTROL / "serve/server.py"
DEFAULT_CONTEXT = 131072
KV_RESIDENT = 20480
TRAINED_CONTEXT = 262144


def install(quant):
    if running():
        raise SystemExit("Stop the server before reinstalling its engine.")
    RUNTIME.mkdir(exist_ok=True)
    releases = "https://github.com/Niko1221/Strata/releases/download/v0.2.34/"
    for dest, asset, name, sha in [
        (CONTROL, "strata-control-0.1.84-windows-x86_64.zip", "control.zip",
         "f3e80c9286b5d9af1a75a136d7ce0e29d2d913447e06875acd6c6c782b18e826"),
        (ENGINE, "strata-q4-lite-0.1.84-windows-x86_64-cuda-cuda13.tar.gz", "q4.tar.gz",
         "6c7802119c9f179e1c1a39e6c15e55c02df3763a0066ac831d59217e5281b795"),
    ]:
        archive = RUNTIME / name
        path = archive
        if not archive.exists():
            path = archive.with_suffix(".part")
            subprocess.run(["curl.exe", "-q", "-fL", "--retry", "5", "-o", path,
                            releases + asset], check=True)
        with path.open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != sha:
                raise ValueError(f"Checksum mismatch: {path}")
        if path != archive:
            path.replace(archive)
        if name.endswith(".zip"):
            with zipfile.ZipFile(archive) as z:
                z.extractall(dest)
        else:
            with tarfile.open(archive) as tar:
                tar.extractall(dest, filter="data")
    download.ROOT.mkdir(exist_ok=True)
    for file in [download.WEIGHTS[quant], download.TABLE]:
        download.fetch(*file)
    prepare(quant)


def prepare(quant):
    sys.path.insert(0, str(CONTROL))
    import setup as strata
    from strata_control import qwen4_family as q4

    models = download.ROOT
    build = "GSQ-RCO-" + quant
    shard = models / download.WEIGHTS[quant][0]
    folder = models if quant == "IQ3_XXS" else models / quant
    folder.mkdir(exist_ok=True)
    pack = folder / "pack"
    trunk = strata.qwen4_gguf_prepare(folder, shard, pack, build)
    mtp = strata.qwen4_gguf_file_mtp_rt(folder, build, shard, own=True)
    if not mtp:
        raise RuntimeError("MTP pack was not created")
    profile = RUNTIME / "experts.bin"
    print("Expert profile:", q4.ensure_gguf_profile(profile, backend="cuda"))
    args = q4.gguf_engine_args(trunk, models / Path(download.TABLE[0]).name, pack=pack,
                               profile=profile, ctx=16384, kv="int8", backend="cuda")
    config = dict(exe=str(ENGINE / "strata.exe"), args=args, cwd=str(CONTROL),
                  tokenizer=str(pack / "tokenizer"), model_name=q4.model_key(build), arch=q4.ARCH,
                  lib_dirs=[str(ENGINE)], log=str(RUNTIME / "engine.log"), port=PORT,
                  drafting="off", qwen4_mtp=str(mtp), **q4.effort_keys("off"))
    (RUNTIME / f"{quant}.json").write_text(json.dumps(config, indent=2))
    if not KEY.exists():
        KEY.write_text(secrets.token_urlsafe(32))


def running():
    if READY.exists():
        try:
            process = psutil.Process(json.loads(READY.read_text())["pid"])
            cmd = process.cmdline()
            if str(SERVER) in cmd and str(CONFIG) in cmd:
                return process
        except psutil.NoSuchProcess:
            pass
    return None


def stop():
    proc = running()
    if proc:
        with client() as session:
            response = session.post(BASE + "/unload", json={}, timeout=60, allow_redirects=False)
            response.raise_for_status()
        proc.terminate()
        proc.wait(15)
        READY.unlink(missing_ok=True)


def launch_config(quant="Q3_K", spec=None, prefill=None, parallel=1, ple_io="mmap", ram_keep=5):
    cfg = json.loads((RUNTIME / f"{quant}.json").read_text())
    args = cfg["args"]
    index = args.index("--max-context") + 1
    default = DEFAULT_CONTEXT if quant == "Q3_K" else args[index]
    context = int(os.environ.get("QWEN4_CONTEXT_TOKENS", default))
    if not 0 < context <= 1048576:
        raise ValueError("QWEN4_CONTEXT_TOKENS must be between 1 and 1048576")
    args[index] = str(context)
    if context > KV_RESIDENT:
        args += ["--kv-resident", str(KV_RESIDENT)]
    if context > TRAINED_CONTEXT:
        args += ["--rope-scaling", "yarn", "--rope-scale", f"{context / TRAINED_CONTEXT:g}"]
    long_context = context >= 524288
    if long_context:
        args[args.index("--kv") + 1] = "q4_0"
        args[args.index("--vram-reserve-mib") + 1] = "1280"
    if spec is None:
        spec = 0 if long_context else 3
    if prefill is None:
        prefill = 512 if long_context else 2048
    cfg["qwen4_mtp_mode"] = "on" if spec else "off"
    cfg["qwen4_mtp_spec"] = spec
    args[args.index("--prefill") + 1] = str(prefill)
    args += ["--ple-io", ple_io]
    cfg["parallel"] = parallel
    cfg["env"] = {"STRATA_RAM_KEEP_GIB": str(ram_keep), "STRATA_ARENA_RAM_WAIT_S": "2",
                  "STRATA_RESIDENT_HEADROOM_GIB": str(ram_keep)}
    return cfg


def start(*args, **options):
    if running():
        raise SystemExit("Strata already running. Use stop before changing settings.")
    with socket.socket() as port_check:
        port_check.bind(("127.0.0.1", PORT))
    READY.unlink(missing_ok=True)
    cfg = launch_config(*args, **options)
    CONFIG.write_text(json.dumps(cfg, indent=2))
    env = dict(os.environ, STRATA_API_KEY=KEY.read_text().strip(), PYTHONUTF8="1",
               STRATA_NO_ACQUIRE="1")
    env.pop("HF_TOKEN", None)
    log = RUNTIME / "server.log"
    with log.open("wb") as out:
        proc = subprocess.Popen(
            [sys.executable, "-u", SERVER, "--engine", "strata", "--config", CONFIG,
             "--host", "127.0.0.1", "--port", str(PORT), "--ready-file", READY,
             "--offline", "--idle-unload", "900", "--parallel", str(cfg["parallel"])],
            env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=out,
            creationflags=subprocess.CREATE_NO_WINDOW)
    while not READY.exists() and proc.poll() is None:
        time.sleep(0.5)
    if not running():
        raise SystemExit(f"Startup failed, see {log}")
    with client() as session:
        r = session.get(BASE + "/models", timeout=10, allow_redirects=False)
        r.raise_for_status()
        print(BASE, r.json()["data"][0]["id"], "PID", running().pid)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["install", "start", "stop", "status"])
    parser.add_argument("--quant", choices=download.WEIGHTS, default="Q3_K")
    parser.add_argument("--spec", type=int, choices=[0, 2, 3, 4],
                        help="MTP draft length (0 keeps only Strata lookup drafting)")
    parser.add_argument("--prefill", type=int, choices=[512, 1024, 2048, 4096])
    parser.add_argument("--parallel", type=int, choices=[1, 2], default=1)
    parser.add_argument("--ple-io", choices=["direct", "mmap"], default="mmap")
    parser.add_argument("--ram-keep", type=int, choices=[5, 6, 7], default=5)
    args = parser.parse_args()
    if args.action == "install":
        install(args.quant)
    elif args.action == "start":
        start(quant=args.quant, spec=args.spec, prefill=args.prefill, parallel=args.parallel,
              ple_io=args.ple_io, ram_keep=args.ram_keep)
    elif args.action == "stop":
        stop()
    else:
        print(running() or "Stopped")
