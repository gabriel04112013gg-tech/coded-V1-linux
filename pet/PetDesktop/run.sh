#!/usr/bin/env bash
# Inicia o Pip. No GNOME/Wayland força o XWayland (xcb) porque é onde o
# sinal "sempre no topo" (WindowStaysOnTopHint) é respeitado corretamente.
#
# Se PET_WATCH_PID estiver definido, este script fica como watchdog e encerra
# o pet assim que esse processo (o OpenCode) desaparecer.
set -e
cd "$(dirname "$0")"

if [ -n "${DISPLAY:-}" ] && [ -z "${QT_QPA_PLATFORM:-}" ]; then
    export QT_QPA_PLATFORM=xcb
fi

if [ -z "${PET_WATCH_PID:-}" ]; then
    exec python3 pet.py
fi

python3 pet.py &
pet_pid=$!

cleanup() {
    kill "$pet_pid" 2>/dev/null || true
    wait "$pet_pid" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

while kill -0 "$PET_WATCH_PID" 2>/dev/null; do
    sleep 1
done

cleanup
trap - EXIT INT TERM
