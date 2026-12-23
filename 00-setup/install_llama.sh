#!/usr/bin/env bash
# Download one pinned llama.cpp build into tools/llama, so the whole class runs
# the same version. Nothing is installed outside this repository.
set -euo pipefail
cd "$(dirname "$0")/.."

BUILD=b13368
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64)  NAME=ubuntu-x64;   SHA=20bc773e5520fd593df1cd7f51d9845f4b7e565296fbda940db739727358ba83 ;;
  Linux-aarch64) NAME=ubuntu-arm64; SHA=d8d87879ea308f4f3e6bfcd2ed2b913e39da20d1da890958607be6aa51494580 ;;
  Darwin-arm64)  NAME=macos-arm64;  SHA=615d610946ca893197d29d6fe4fced29db4a65aafc06c6883617902cdf8b066c ;;
  *) echo "No pinned build for $(uname -sm). Install with 'brew install llama.cpp'; servers.sh will find it."; exit 1 ;;
esac

if [ -x tools/llama/llama-server ] && [ "$(cat tools/llama/BUILD 2>/dev/null)" = "$BUILD" ]; then
  echo "llama.cpp $BUILD is already in tools/llama"; exit 0
fi

tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
echo "Downloading llama.cpp $BUILD ($NAME)..."
curl -fL --progress-bar -o "$tmp/llama.tar.gz" \
  "https://github.com/ggml-org/llama.cpp/releases/download/$BUILD/llama-$BUILD-bin-$NAME.tar.gz"
if command -v sha256sum >/dev/null; then got=$(sha256sum "$tmp/llama.tar.gz"); else got=$(shasum -a 256 "$tmp/llama.tar.gz"); fi
[ "${got%% *}" = "$SHA" ] || { echo "Checksum mismatch: do not use this file."; exit 1; }

rm -rf tools/llama; mkdir -p tools/llama
tar xzf "$tmp/llama.tar.gz" -C tools/llama --strip-components 1
echo "$BUILD" > tools/llama/BUILD
echo "Installed in tools/llama"
