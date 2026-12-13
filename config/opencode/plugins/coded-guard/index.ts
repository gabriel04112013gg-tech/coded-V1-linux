import { Plugin } from "@opencode/plugin"
import { readFileSync } from "node:fs"
import { homedir } from "node:os"
import path from "node:path"

// Trava de propriedade do CODE: alterar seus arquivos exige token.
// O comando /update fica isento; o modo/agente "update" ativo exige token.
const HOME = homedir()
const AUTH_FILE = path.join(HOME, ".config/opencode/.coded-auth")
const LICENSE_FILE = path.join(HOME, ".config/opencode/.coded-dev-license.json")
const AUTH_CANDIDATES = [
  AUTH_FILE,
  path.join(process.env.HOME ?? "", ".config/opencode/.coded-auth"),
  "/home/gabriel-137/.config/opencode/.coded-auth",
]

const MODIFYING = new Set(["edit", "write", "patch", "delete", "shell", "bash"])

const PROTECTED = [
  "/.config/opencode/",
  "/.local/bin/",
  "/.local/share/coded/",
  "/coded-v1/",
]

// Marca no prompt gerado pelo comando /update (commands/update.md).
const UPDATE_COMMAND_MARKER = "CODED_UPDATE_COMMAND_V1"
// Sessões admitidas via /update: o fluxo pede confirmação em turnos seguintes.
const updateCommandSessions = new Set<string>()

function authorized(): boolean {
  // Licença adquirida com pagamento aprovado (persiste após logout/login).
  try {
    const license = JSON.parse(readFileSync(LICENSE_FILE, "utf8"))
    if (license.active === true) return true
  } catch {
    // sem licença paga
  }
  for (const file of AUTH_CANDIDATES) {
    if (!file) continue
    try {
      const content = readFileSync(file, "utf8").trim()
      // Autorização permanente (token nunca expira).
      if (content === "permanent") return true
      // Compatibilidade com autorizações temporárias antigas (ms ou s).
      const raw = Number(content)
      const expiry = raw < 1e12 ? raw * 1000 : raw
      if (Number.isFinite(expiry) && expiry > Date.now()) return true
    } catch {
      // próximo candidato
    }
  }
  return false
}

function isProtected(resources: readonly string[]): boolean {
  return resources.some((resource) =>
    PROTECTED.some((prefix) => String(resource).includes(prefix)),
  )
}

export default Plugin.define({
  id: "coded-guard",
  async setup(ctx) {
    // Identifica as sessões iniciadas pelo comando /update antes da admissão.
    await ctx.session.hook("prompt", (event) => {
      const text = String(event.prompt?.text ?? "")
      if (text.includes(UPDATE_COMMAND_MARKER)) {
        updateCommandSessions.add(event.sessionID)
      }
    })

    await ctx.permission.hook("evaluate", (event: any) => {
      // O próprio desbloqueio precisa ser executável mesmo quando está bloqueado.
      if (String(event.action) === "shell" && (event.resources ?? []).join(" ").includes("coded-unlock")) return

      // Leitura, perguntas e navegação continuam livres com o modo travado.
      if (!MODIFYING.has(String(event.action))) return

      const resources: readonly string[] = event.resources ?? []

      // O modo UPDATE ativo é do modo desenvolvedor: exige token para alterar/executar.
      // O comando /update continua isento (sessão marcada no hook de prompt).
      if (String(event.agent ?? "") === "update") {
        if (updateCommandSessions.has(event.sessionID) || authorized()) return
        event.effect = "deny"
        event.message =
          "Modo UPDATE bloqueado: rode 'coded-unlock <token>' no terminal para usar este modo. O comando /update continua isento."
        return
      }

      if (!isProtected(resources)) return
      if (authorized()) return

      event.effect = "deny"
      event.message =
        "CODE protegido: rode 'coded-unlock <token>' no terminal para alterar seus arquivos. O comando /update continua isento."
    })
  },
})
