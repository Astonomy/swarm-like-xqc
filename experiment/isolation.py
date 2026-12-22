"""Observe the Windows processes directly without invoking a WSL client."""
from contextlib import contextmanager
from datetime import datetime, timezone
import threading
import psutil

BLOCK = {"vmmem", "vmmemwsl", "wsl", "wslhost", "wslrelay", "wslg", "wslsettings",
         "blender", "blender-launcher", "docker desktop", "com.docker.backend"}


def now():
    return datetime.now(timezone.utc).isoformat()


def running(names):
    return {p.pid:p.info["name"] for p in psutil.process_iter(["name"])
            if (p.info["name"] or "").lower().removesuffix(".exe") in names}


@contextmanager
def monitor(row, *, require_idle=True):
    stop = threading.Event()
    row.update(start=now(), samples=0, conflicts={}, min_available_bytes=psutil.virtual_memory().total)

    def sample():
        row["conflicts"].update(running(BLOCK))
        row["samples"] += 1
        row["min_available_bytes"] = min(row["min_available_bytes"], psutil.virtual_memory().available)

    def watch():
        try:
            while not stop.wait(0.25):
                sample()
        except Exception as exc:
            row["monitor_error"] = repr(exc)

    sample()
    def blocked():
        return any(require_idle or name.lower().startswith("blender") for name in row["conflicts"].values())
    if blocked():
        raise RuntimeError(row["conflicts"])
    thread = threading.Thread(target=watch, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join()
        sample()
        row["end"] = now()
        if blocked() or row.get("monitor_error"):
            raise RuntimeError("Isolation failed: " + str(row.get("monitor_error",row["conflicts"])))
