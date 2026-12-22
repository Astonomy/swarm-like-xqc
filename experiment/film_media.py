"""Blocking media stages. Run from uv only after all model work for a phase has stopped."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

import psutil

import animation
from isolation import now, running

ROOT = Path(__file__).resolve().parent
BLENDER = Path(os.environ.get("BLENDER_EXE", "D:/Blender/blender.exe"))
DRIVER = ROOT/"render_batch.py"


def _record(folder, row):
    with (folder/"media.jsonl").open("a", encoding="utf8") as stream:
        print(json.dumps(row, ensure_ascii=False),file=stream)


def _terminate(proc):
    try:
        children=psutil.Process(proc.pid).children(recursive=True)
    except psutil.NoSuchProcess:
        children=[]
    for child in reversed(children):
        try:
            child.kill()
        except psutil.NoSuchProcess:
            pass
    proc.kill()
    proc.wait(timeout=15)
    psutil.wait_procs(children,timeout=10)


def _execute(folder,label,argv,timeout):
    start=time.monotonic()
    row=dict(step=label,argv=list(map(str,argv)),start=now(),exit=None)
    log=folder/f"{label}.log"
    if log.exists():
        log.replace(folder/f"{label}.previous.log")
    try:
        with log.open("wb") as output:
            proc=subprocess.Popen(argv, cwd=folder, env=dict(os.environ,PYTHONUTF8="1",
                                  PYTHONUNBUFFERED="1",PYTHONDONTWRITEBYTECODE="1"),
                                  stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
            row["pid"]=proc.pid
            try:
                row["exit"]=proc.wait(timeout=timeout)
            except BaseException as exc:
                _terminate(proc)
                row["exit"]=proc.returncode
                row["interrupted"]=type(exc).__name__
                raise
    finally:
        row.update(end=now(),seconds=round(time.monotonic()-start,3))
        _record(folder,row)
        (folder/f"{label}.json").write_text(json.dumps(row,indent=2),encoding="utf8")
        print(folder.name,label,row["seconds"],row["exit"],flush=True)
    if row["exit"]!=0:
        with log.open("rb") as f:
            f.seek(max(0,log.stat().st_size-3500))
            tail=f.read().decode("utf8","replace")
        raise RuntimeError(f"{label} exited {row['exit']}\n{tail}")


def _blender(folder,mode):
    active=running({"strata","blender","blender-launcher"})
    if active:
        raise RuntimeError(f"Waiting for exclusive GPU. Processes still active: {active}")
    args=[BLENDER,"-b","--factory-startup","--disable-autoexec"]
    script=["--python-exit-code","1","-P"]
    if mode=="build":
        args.extend([*script,folder/"engine.py"])
    else:
        args.extend([folder/"engine.blend",*script,ROOT/"check_blend.py"])
    args.extend([*script,DRIVER,"--",mode])
    if mode=="preview":
        args.extend(map(str,animation.PREVIEWS))
    _execute(folder,mode,args,21600 if mode=="render" else 1800)
    log=folder/f"{mode}.log"
    with log.open("rb") as f:
        f.seek(max(0,log.stat().st_size-8192))
        tail=f.read().decode("utf8","replace")
    if f"FINISHED {mode}" not in tail:
        raise RuntimeError(f"Blender did not reach the end of {mode}\n{tail[-2000:]}")


def _stage(folder,mode):
    folder=Path(folder).resolve(strict=True)
    error=folder/"error.txt"
    error.unlink(missing_ok=True)
    project=folder/"engine.blend"
    try:
        if mode=="build":
            _blender(folder,mode)
            if not project.stat().st_size:
                raise RuntimeError("Empty engine.blend")
        elif mode=="preview":
            (folder/"preview").mkdir(exist_ok=True)
            _blender(folder,mode)
            animation.contact(folder)
        elif mode=="render":
            if not _resume_frames(folder,project):
                _blender(folder,mode)
            animation.encode(folder,_execute)
        elif mode=="compare":
            animation.compare(folder,_execute)
        else:
            raise ValueError(mode)
    except Exception as exc:
        message=f"{mode} failed\n{str(exc)[:3800]}"
        error.write_text(message,encoding="utf8")
        _record(folder,dict(step=mode,failed=now(),error=message))
        print(folder.name,message,flush=True)
        return False
    return True


def _resume_frames(folder,project):
    """Keep complete frames for one exact project + driver pair, quarantine partial files."""
    folder=folder.resolve(strict=True)
    frames=folder/"frames"
    if frames.is_symlink() or frames.is_junction():
        raise RuntimeError("The frames directory must be local")
    with project.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    source=digest+" "+hashlib.sha256(DRIVER.read_bytes()).hexdigest()
    stamp=folder/"render-source.txt"
    if frames.exists() and (not stamp.exists() or stamp.read_text()!=source):
        backup=folder/f"frames.previous.{time.time_ns()}"
        if frames.resolve().parent!=folder or backup.resolve().parent!=folder:
            raise RuntimeError("Invalid prior frame location")
        frames.rename(backup)
    frames.mkdir(exist_ok=True)
    stamp.write_text(source)
    complete=0
    for frame in range(1,animation.COUNT+1):
        path=frames/f"engine_{frame:04d}.png"
        if path.exists():
            try:
                animation.check_png(path,animation.SIZE)
            except (OSError,SyntaxError,ValueError):
                path.replace(path.with_suffix(".partial"))
            else:
                complete+=1
    return complete==animation.COUNT


def build(folder:Path)->bool:
    return _stage(folder,"build")


def preview(folder:Path)->bool:
    return _stage(folder,"preview")


def render(folder:Path)->bool:
    return _stage(folder,"render")


def compare(parent:Path)->bool:
    return _stage(parent,"compare")
