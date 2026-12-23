#!/bin/bash
# Serve Qwen4-35B-A3B and Muse Glimmer 1.5 at once on a 48 GB Mac (Splash 1.9.1).
# Qwen4 streams its routed experts from the SSD through a store of EXPERT_MEMORY,
# which leaves Muse, a dense model that cannot stream, room to stay loaded whole.
# Both ports must be free: stop the LaunchAgent local.splash-qwen4-uncensored first.
set -euo pipefail

expert_memory="${EXPERT_MEMORY:-8}"    # GiB; 10 is faster but kept macOS at memory warning, 12 swapped
qwen_port="${QWEN_PORT:-8080}"
muse_port="${MUSE_PORT:-8081}"
idle_release="${IDLE_RELEASE:-10m}"    # "off" keeps both loaded while idle
logs="${LOG_DIR:-$HOME/Library/Logs/splash-coexist}"
splash=/opt/homebrew/bin/splash

hub="${HF_HUB_CACHE:-${HF_HOME:-$HOME/.cache/huggingface}/hub}"
qwen_dir="$hub/models--JJchih--Qwen4-35B-A3B-Uncensored-zhTW-oQ4e/snapshots/84c42e3479ac9d812b433197b3a005f2da5df540"
draft_dir="$hub/models--incoai--Qwen4-35B-A3B-DFlash2/snapshots/c5a9152602aa9af9165e518f1df3aa09688217fe"

mkdir -p "$logs"
pids=()
cleanup() {
  trap - EXIT INT TERM
  kill "${pids[@]}" 2>/dev/null || true
  wait || true
}
trap cleanup EXIT
trap 'exit 0' INT TERM

wait_ready() { # name pid port
  until curl -fs -m 2 "http://127.0.0.1:$3/ready" >/dev/null; do
    kill -0 "$2" 2>/dev/null || { echo "$1 exited; see $logs/$1.log" >&2; exit 1; }
    sleep 1
  done
  echo "$1 ready on 127.0.0.1:$3"
}

"$splash" serve --offline --no-webui --port "$muse_port" \
  --model meta-models/Muse-Glimmer-1.5-30B-GGUF:INT4-Q4_K --language-only \
  --served-model-name muse --announce-served-name \
  --max-memory 19G --max-context 32K --max-concurrent-requests 1 \
  --idle-release "$idle_release" --request-timeout 30m \
  --allowed-origin "http://127.0.0.1:$muse_port" >"$logs/muse.log" 2>&1 &
pids+=($!)
wait_ready muse "${pids[0]}" "$muse_port"

"$splash" serve --offline --no-webui --port "$qwen_port" \
  --model JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e \
  --model-dir "$qwen_dir" --draft-model "$draft_dir" \
  --served-model-name qwen4 --announce-served-name \
  --max-memory "$((expert_memory + 8))G" --expert-memory "${expert_memory}G" \
  --max-context 192K --max-concurrent-requests 2 \
  --idle-release "$idle_release" --request-timeout 30m \
  --default-reasoning-effort low --allowed-origin "http://127.0.0.1:$qwen_port" \
  --sampling-default temperature=1.0 --sampling-default top_p=0.95 \
  --sampling-default top_k=20 --sampling-default min_p=0.0 >"$logs/qwen4.log" 2>&1 &
pids+=($!)
wait_ready qwen4 "${pids[1]}" "$qwen_port"

# One engine gone takes the other down, so launchd restarts the pair.
while kill -0 "${pids[0]}" 2>/dev/null && kill -0 "${pids[1]}" 2>/dev/null; do sleep 2; done
echo "an engine exited; see $logs" >&2
exit 1
