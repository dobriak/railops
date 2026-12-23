#!/usr/bin/env bash
# Start, stop or check the local model servers.
#   chat    http://127.0.0.1:8080   writes text          (01)
#   embed   http://127.0.0.1:8081   turns text to vectors (01)
#   decide  http://127.0.0.1:8082   answers with probabilities (02)
#   extract http://127.0.0.1:8083   small model, plus your adapter once it exists (03)
# Exercise 05 uses all four at once, about 6 GB of memory.
# Without a name, "start" means chat and embed; "stop" and "status" mean all of them.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .run

BIN=tools/llama/llama-server
[ -x "$BIN" ] || BIN=$(command -v llama-server || true)

# llama.cpp may pick only the few fastest cores. Without a GPU, reading text gains
# from nearly all of them, and writing from about half.
CPUS=$(getconf _NPROCESSORS_ONLN)
READ=$(( CPUS > 4 ? CPUS - 2 : CPUS ))
THREADS=(-t "$(( CPUS > 2 ? CPUS / 2 : 1 ))" -tb "$READ")

# By default llama.cpp keeps up to 8 GB of old prompts in memory, too much for a 16 GB laptop.
CACHE=(--cache-ram 0)

running() { [ -f ".run/$1.pid" ] && ps -p "$(cat ".run/$1.pid")" -o command= 2>/dev/null | grep -q llama-server; }
healthy() { curl -sf "http://127.0.0.1:$1/health" >/dev/null 2>&1; }

start() { # name port arguments...
  local name=$1 port=$2; shift 2
  if running "$name"; then echo "$name: already running"; return; fi
  if (: < "/dev/tcp/127.0.0.1/$port") 2>/dev/null; then echo "$name: port $port is used by another program"; exit 1; fi
  nohup "$BIN" --host 127.0.0.1 --port "$port" "${THREADS[@]}" "$@" > ".run/$name.log" 2>&1 &
  echo $! > ".run/$name.pid"
  for _ in $(seq 90); do
    healthy "$port" && { echo "$name: ready on port $port"; return; }
    running "$name" || break
    sleep 1
  done
  echo "$name: did not start. Last lines of .run/$name.log:"; tail -5 ".run/$name.log"; exit 1
}

stop() {
  if running "$1"; then
    kill "$(cat ".run/$1.pid")"
    for _ in $(seq 30); do running "$1" || break; sleep 0.5; done
    if running "$1"; then echo "$1: still shutting down, try again shortly"; return 1; fi
    echo "$1: stopped"
  else echo "$1: not running"; fi
  rm -f ".run/$1.pid"
}

status() { if running "$1" && healthy "$2"; then echo "$1: ready on port $2"; else echo "$1: not running"; fi; }

run() {
  case "$1" in
    embed)  start embed 8081 -m models/embeddinggemma-2-Q8_0.gguf --embeddings -c 8192 -b 2048 -ub 2048 -np 4 ;;
    chat)   start chat 8080 -m models/Qwen3.5-4B-Q4_K_M.gguf -c 8192 -np 1 "${CACHE[@]}" ;;
    decide) start decide 8082 -m models/vllm-d3-edge-Q8_0.gguf -c 4096 -b 2048 -ub 2048 -np 1 ;;
    extract)
      local adapter=${ADAPTER:-03-lora/out/adapter.gguf}
      if [ -f "$adapter" ]; then echo "extract: with adapter $adapter"; set -- --lora "$adapter"; else set --; fi
      start extract 8083 -m models/smollm2-360m-instruct-q8_0.gguf -c 4096 -np 1 "${CACHE[@]}" "$@" ;;
  esac
}
port() { case "$1" in chat) echo 8080 ;; embed) echo 8081 ;; decide) echo 8082 ;; extract) echo 8083 ;; esac; }

action=${1:-}; [ $# -gt 0 ] && shift
for name in "$@"; do
  [ -n "$(port "$name")" ] || { echo "unknown server: $name (use chat, embed, decide or extract)"; exit 2; }
done
case "$action" in
  start)
    [ -n "$BIN" ] || { echo "llama-server not found. Run 00-setup/install_llama.sh first."; exit 1; }
    [ $# -gt 0 ] || set -- embed chat
    for name in "$@"; do run "$name"; done ;;
  stop)
    [ $# -gt 0 ] || set -- chat embed decide extract
    for name in "$@"; do stop "$name"; done ;;
  status)
    [ $# -gt 0 ] || set -- chat embed decide extract
    for name in "$@"; do status "$name" "$(port "$name")"; done ;;
  *) echo "usage: $0 start|stop|status [chat|embed|decide|extract]"; exit 2 ;;
esac
