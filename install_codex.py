"""Install the official Windows x64 CLI under the ignored experiment/cli directory."""
import hashlib
from pathlib import Path
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parent / "experiment/cli"
URL = "https://registry.npmjs.org/@openai/codex/-/codex-0.179.0-win32-x64.tgz"
SHA256 = "af7baa2ba1106e278cb26da29cb6e3f9b7fc8d358e6ed5363aa3a50313889799"


def install():
    ROOT.mkdir(parents=True, exist_ok=True)
    archive = ROOT / "codex.tgz"
    source = archive if archive.exists() else ROOT / "codex.tgz.part"
    if source != archive:
        subprocess.run(["curl.exe", "-q", "-fL", "--retry", "3", "-o", source, URL], check=True)
    with source.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError(f"Unexpected SHA-256 for {source}")
    if source != archive:
        source.replace(archive)
    with tarfile.open(archive) as tar:
        tar.extractall(ROOT, filter="data")
    exe = ROOT / "package/vendor/x86_64-pc-windows-msvc/bin/codex.exe"
    subprocess.run([exe, "--version"], check=True)


if __name__ == "__main__":
    install()
