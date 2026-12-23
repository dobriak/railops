"""Step 6: turn the trained adapter into one file that llama.cpp can load.

    uv run convert.py
"""

import argparse
import hashlib
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

from huggingface_hub import snapshot_download

from train import BASE, HERE, REVISION

# llama.cpp's own converter, from the same version as the server in 00-setup.
BUILD = "b13368"
SHA256 = "81e1232e7d10e175aeb1fcde4457c8f560475883c227639f18e7a7d995039f19"
SOURCE = HERE.parent / "tools" / f"llama.cpp-{BUILD}"


def fetch_converter() -> None:
    if (SOURCE / "convert_lora_to_gguf.py").exists():
        return
    print("Downloading the llama.cpp converter (40 MB)...")
    SOURCE.parent.mkdir(exist_ok=True)
    archive = SOURCE.parent / "llama-source.tar.gz"
    urllib.request.urlretrieve(f"https://github.com/ggml-org/llama.cpp/archive/refs/tags/{BUILD}.tar.gz", archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        archive.unlink()
        sys.exit("Checksum mismatch: the download is not the file we expected. Try again.")
    wanted = ("convert_lora_to_gguf.py", "conversion/", "gguf-py/")
    with tarfile.open(archive) as tar:
        members = [m for m in tar.getmembers() if m.name.partition("/")[2].startswith(wanted)]
        tar.extractall(SOURCE.parent, members=members, filter="data")
    archive.unlink()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--adapter", type=Path, default=HERE / "out" / "adapter")
    p.add_argument("--out", type=Path, default=HERE / "out" / "adapter.gguf")
    a = p.parse_args()
    if not (a.adapter / "adapter_config.json").exists():
        sys.exit(f"No adapter in {a.adapter}. Run train.py first, or unpack the one from Colab there.")
    fetch_converter()
    base = snapshot_download(BASE, revision=REVISION, allow_patterns=["*.json", "*.txt"])
    run = subprocess.run([sys.executable, SOURCE / "convert_lora_to_gguf.py", "--base", base, "--outtype", "f16",
                          "--outfile", a.out.resolve(), a.adapter.resolve()], capture_output=True, text=True)
    if run.returncode:
        sys.exit(f"Conversion failed:\n{run.stderr[-2000:]}")
    print(f"{a.out}: {a.out.stat().st_size / 1e6:.0f} MB")
    print("Restart the server to load it: ../00-setup/servers.sh stop extract && ../00-setup/servers.sh start extract")


if __name__ == "__main__":
    main()
