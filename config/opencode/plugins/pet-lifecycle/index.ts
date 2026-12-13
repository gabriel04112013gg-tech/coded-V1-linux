import { Plugin } from "@opencode/plugin"
import { spawn } from "node:child_process"
import { existsSync, readFileSync, rmSync, writeFileSync } from "node:fs"

/**
 * Inicia o pet de desktop (Pip) junto com o OpenCode e o encerra quando o
 * processo do OpenCode termina. O watchdog em run.sh cobre o caso de morte
 * abrupta, quando os handlers de exit do Node não têm chance de rodar.
 */

const PET_DIR = "__HOME__/Projetos/PetDesktop"
const PID_FILE = "/tmp/opencode/pet_opencode.pid"
const SERVER_PID_FILE = "/tmp/opencode/opencode_server.pid"

function alive(pid: number): boolean {
  try {
    process.kill(pid, 0)
    return true
  } catch {
    return false
  }
}

export default Plugin.define({
  id: "pet-lifecycle",
  async setup() {
    // Usado pelo /pet-on para amarrar o novo pet a este servidor.
    writeFileSync(SERVER_PID_FILE, String(process.pid))

    // Em reload, substitui o watchdog anterior para não deixar pet órfão.
    try {
      if (existsSync(PID_FILE)) {
        const previous = Number(readFileSync(PID_FILE, "utf8").trim())
        if (Number.isInteger(previous) && alive(previous)) {
          try { process.kill(previous, "SIGTERM") } catch { /* já saiu */ }
        }
      }
    } catch {
      // arquivo de PID inválido: seguimos e recriamos
    }

    const child = spawn(`${PET_DIR}/run.sh`, [], {
      env: { ...process.env, PET_WATCH_PID: String(process.pid) },
      stdio: "ignore",
      detached: true,
    })
    child.unref()

    if (child.pid) writeFileSync(PID_FILE, String(child.pid))

    const stop = () => {
      if (child.pid && alive(child.pid)) {
        try { process.kill(child.pid, "SIGTERM") } catch { /* já saiu */ }
      }
      rmSync(PID_FILE, { force: true })
    }

    process.once("exit", stop)
    process.once("SIGINT", () => { stop(); process.exit(0) })
    process.once("SIGTERM", () => { stop(); process.exit(0) })
  },
})
