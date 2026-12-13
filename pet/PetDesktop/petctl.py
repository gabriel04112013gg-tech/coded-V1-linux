#!/usr/bin/env python3
"""Controla o ciclo de vida do pet: liga, desliga ou mostra o estado."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
PID_FILE = Path("/tmp/opencode/pet_opencode.pid")
SERVER_PID_FILE = Path("/tmp/opencode/opencode_server.pid")


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def read_pid(path: Path) -> int | None:
    try:
        value = int(path.read_text(encoding="utf-8").strip())
        return value if value > 1 else None
    except (OSError, ValueError):
        return None


def find_pet_pids() -> list[int]:
    pids: list[int] = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            args = (entry / "cmdline").read_bytes().decode("utf-8", "ignore").split("\0")
        except OSError:
            continue
        if (
            len(args) >= 2
            and args[0].rsplit("/", 1)[-1].startswith("python3")
            and args[1].rsplit("/", 1)[-1] == "pet.py"
        ):
            pids.append(int(entry.name))
    return pids


def server_pid() -> int | None:
    pid = read_pid(SERVER_PID_FILE)
    if pid and alive(pid):
        return pid
    # fallback: procura o processo `opencode serve --service`
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            cmd = (entry / "cmdline").read_bytes().decode("utf-8", "ignore")
        except OSError:
            continue
        if "opencode" in cmd and "serve" in cmd and "--service" in cmd:
            return int(entry.name)
    return None


def start() -> None:
    pid = read_pid(PID_FILE)
    if pid and alive(pid) and find_pet_pids():
        print("Pet já está ligado.")
        return

    env = os.environ.copy()
    server = server_pid()
    if server:
        env["PET_WATCH_PID"] = str(server)
    log = open("/tmp/opencode/pet_launch.log", "ab")
    process = subprocess.Popen(
        [str(BASE / "run.sh")], env=env, stdout=log, stderr=log,
        stdin=subprocess.DEVNULL, start_new_session=True,
    )
    PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    PID_FILE.write_text(str(process.pid), encoding="utf-8")
    time.sleep(1.5)
    if alive(process.pid) and find_pet_pids():
        if server:
            print(f"Pet ligado (watchdog {process.pid}, OpenCode {server}).")
        else:
            print(f"Pet ligado (modo avulso, PID do watchdog {process.pid}).")
    else:
        print("Falha ao ligar o pet. Veja /tmp/opencode/pet_launch.log")


def stop() -> None:
    stopped = False
    watchdog = read_pid(PID_FILE)
    if watchdog and alive(watchdog):
        os.kill(watchdog, signal.SIGTERM)
        stopped = True
    for pid in find_pet_pids():
        try:
            os.kill(pid, signal.SIGTERM)
            stopped = True
        except OSError:
            pass
    if stopped:
        for _ in range(30):
            if not find_pet_pids():
                break
            time.sleep(0.1)
    PID_FILE.unlink(missing_ok=True)
    print("Pet desligado." if stopped else "Pet já estava desligado.")


def status() -> None:
    pids = find_pet_pids()
    if pids:
        print(f"Pet ligado (PID {pids[0]}).")
    else:
        print("Pet desligado.")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"on": start, "off": stop, "status": status}.get(command, status)()
