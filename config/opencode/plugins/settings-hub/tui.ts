import { Plugin } from "@opencode/plugin/tui"
import { execFile } from "node:child_process"
import { promises as fs } from "node:fs"
import os from "node:os"
import path from "node:path"

const HOME = os.homedir()
const CONFIG = path.join(HOME, ".config", "opencode")
const CLI_JSON = path.join(CONFIG, "cli.json")
const OPENCODE_JSONC = path.join(CONFIG, "opencode.jsonc")
const THEMES_DIR = path.join(CONFIG, "themes")
const SKILLS_DIR = path.join(CONFIG, "skills")
const AUTOSTART = path.join(HOME, ".config", "autostart", "opencode-autostart.desktop")
const OPENCODE_BIN = path.join(HOME, ".opencode", "bin", "opencode")
const THEME_NAME = "settings-hub-bg"
const THEME_FILE = path.join(THEMES_DIR, THEME_NAME + ".json")
const APPEARANCE_FILE = path.join(CONFIG, "coded-appearance.json")
const DONATE_EMAIL = "gabriel04112013gg@gmail.com"
const DONATE_URL =
  "https://mail.google.com/mail/?view=cm&fs=1&to=" + DONATE_EMAIL +
  "&su=" + encodeURIComponent("Apoio ao CODE — PIX") +
  "&body=" + encodeURIComponent("Ola Gabriel!\n\nQuero apoiar o CODE via PIX.\nPor enquanto somente PIX.\n")

async function exists(file: string): Promise<boolean> {
  return fs.access(file).then(() => true).catch(() => false)
}

async function readObject(file: string, fallback: any = {}): Promise<any> {
  try {
    return JSON.parse(await fs.readFile(file, "utf8"))
  } catch {
    return fallback
  }
}

async function writeObject(file: string, value: any): Promise<void> {
  await fs.mkdir(path.dirname(file), { recursive: true })
  await fs.writeFile(file, JSON.stringify(value, null, 2) + "\n", "utf8")
}

function toast(ctx: any, message: string, variant: "success" | "error" | "info" = "success") {
  ctx.ui.toast.show({ title: "Configurações", message, variant, duration: 4000 })
}

const DEFAULT_APPEARANCE = {
  mode: "color",
  color: "#0d1117",
  image: "",
  opacity: 100,
}

async function readAppearance(): Promise<any> {
  return { ...DEFAULT_APPEARANCE, ...(await readObject(APPEARANCE_FILE, {})) }
}

async function writeAppearance(value: any): Promise<void> {
  await writeObject(APPEARANCE_FILE, value)
}

function applyAppearance(): Promise<void> {
  return runBin("coded-appearance", ["apply"])
}

function runBin(name: string, args: string[] = []): Promise<string> {
  const bin = path.join(HOME, ".local", "bin", name)
  return new Promise((resolve) => {
    execFile(bin, args, { timeout: 10000 }, (error, stdout, stderr) => {
      resolve(String(stdout || stderr || (error ? error.message : "")))
    })
  })
}

async function securityEnabled(): Promise<boolean> {
  const data = await readObject(path.join(CONFIG, "coded-security.json"), {})
  return data.enabled === true
}

async function validToken(input: string | undefined): Promise<boolean> {
  if (!input) return false
  try {
    const expected = (await fs.readFile(path.join(CONFIG, ".coded-token"), "utf8")).trim()
    return input.trim() === expected
  } catch {
    return false
  }
}

function shade(hex: string, amount: number): string {
  if (!/^#([0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/i.test(hex)) return "#1e1e1e"
  let h = hex.slice(1)
  if (h.length === 3) h = h.split("").map((c) => c + c).join("")
  if (h.length === 8) h = h.slice(0, 6)
  const mix = (v: number) =>
    Math.max(0, Math.min(255, Math.round(amount < 0 ? v * (1 + amount) : v + (255 - v) * amount)))
  const parts = [0, 2, 4].map((i) => mix(parseInt(h.slice(i, i + 2), 16)))
  return "#" + parts.map((v) => v.toString(16).padStart(2, "0")).join("")
}

function luminance(hex: string): number {
  if (!hex.startsWith("#")) return 0
  let h = hex.slice(1)
  if (h.length === 3) h = h.split("").map((c) => c + c).join("")
  if (h.length !== 6) return 0
  const r = parseInt(h.slice(0, 2), 16)
  const g = parseInt(h.slice(2, 4), 16)
  const b = parseInt(h.slice(4, 6), 16)
  return (0.299 * r + 0.587 * g + 0.114 * b) / 255
}

async function setBackground(ctx: any, color: string) {
  const template = JSON.parse(await fs.readFile(new URL("./theme-base.json", import.meta.url), "utf8"))
  const isTransparent = color === "transparent"
  const base = isTransparent ? "#0a0a0a" : color

  template.base.background.base = color
  template.base.background.raised.base = shade(base, 0.08)
  template.base.background.raised.high = shade(base, 0.16)
  template.base.background.raised.max = shade(base, 0.24)
  template.base.border.base = shade(base, 0.3)

  const light = luminance(base) > 0.55
  template.base.text.base = light ? "#111111" : "$hue.neutral.100"
  template.base.text.muted = light ? "#444444" : "$hue.neutral.300"
  template.base.syntax.punctuation = template.base.text.base
  template.base.markdown.text = template.base.text.base
  template.base.markdown.codeBlock = template.base.text.base

  await writeObject(THEME_FILE, template)
  const cli = await readObject(CLI_JSON, { $schema: "https://opencode.ai/v2/cli.json" })
  cli.theme = { ...(cli.theme ?? {}), name: THEME_NAME, mode: light ? "light" : "dark" }
  await writeObject(CLI_JSON, cli)
  toast(ctx, `Cor de fundo ${isTransparent ? "transparente" : color} aplicada. Se não mudar, rode /reload.`)
}

async function backgroundMenu(ctx: any) {
  const current = await readAppearance()
  const choice = await ctx.ui.dialog.select({
    title: "Fundo do CODE",
    options: [
      { title: "Cor personalizada (hex)", value: "color", description: `atual: ${current.color}` },
      { title: "Imagem de fundo", value: "image", description: current.image || "caminho da imagem" },
      { title: "Opacidade da imagem", value: "opacity", description: `${current.opacity}%` },
      { title: "Transparente (usa o terminal)", value: "transparent" },
      { title: "Ver configuração atual", value: "status" },
    ],
  })
  if (!choice) return

  if (choice === "image") {
    const image = await ctx.ui.dialog.prompt({ title: "Imagem de fundo", placeholder: "/caminho/imagem.png" })
    if (!image) return
    await writeAppearance({ ...current, mode: "image", image: image.trim() })
    await setBackground(ctx, "transparent")
    await applyAppearance()
    toast(ctx, `Imagem definida: ${image.trim()}. Opacidade ${current.opacity}%.`)
    return
  }

  if (choice === "opacity") {
    const value = await ctx.ui.dialog.prompt({ title: "Opacidade da imagem (0-100)", placeholder: String(current.opacity) })
    if (!value) return
    const opacity = Math.max(0, Math.min(100, Number(value) || 100))
    await writeAppearance({ ...current, opacity })
    await applyAppearance()
    toast(ctx, `Opacidade da imagem: ${opacity}%.`)
    return
  }

  if (choice === "status") {
    const a = await readAppearance()
    toast(ctx, `Modo ${a.mode} | cor ${a.color} | imagem ${a.image || "-"} | opacidade ${a.opacity}%`, "info")
    return
  }

  if (choice === "transparent") {
    await writeAppearance({ ...current, mode: "transparent" })
    await setBackground(ctx, "transparent")
    await applyAppearance()
    toast(ctx, "Fundo transparente aplicado.")
    return
  }

  const color = await ctx.ui.dialog.prompt({ title: "Cor de fundo (hex)", placeholder: current.color })
  if (!color) return
  const clean = color.trim()
  await writeAppearance({ ...current, mode: "color", color: clean })
  await setBackground(ctx, clean)
  await applyAppearance()
  toast(ctx, `Cor de fundo ${clean} aplicada.`)
}

async function terminalLauncher(): Promise<{ exec: string; terminal: boolean }> {
  const gnome = "/usr/bin/gnome-terminal"
  if (await exists(gnome)) return { exec: `${gnome} -- ${OPENCODE_BIN}`, terminal: false }
  const generic = "/usr/bin/x-terminal-emulator"
  if (await exists(generic)) return { exec: `${generic} -e ${OPENCODE_BIN}`, terminal: false }
  return { exec: OPENCODE_BIN, terminal: true }
}

async function toggleAutostart(ctx: any) {
  if (await exists(AUTOSTART)) {
    await fs.unlink(AUTOSTART)
    toast(ctx, "Abertura automática ao ligar o PC: DESATIVADA")
    return
  }
  const launcher = await terminalLauncher()
  await fs.mkdir(path.dirname(AUTOSTART), { recursive: true })
  const desktop = [
    "[Desktop Entry]",
    "Type=Application",
    "Name=OpenCode",
    "Comment=Abre o OpenCode ao iniciar a sessão gráfica",
    `Exec=${launcher.exec}`,
    `Terminal=${launcher.terminal ? "true" : "false"}`,
    "X-GNOME-Autostart-enabled=true",
    "NoDisplay=false",
    "",
  ].join("\n")
  await fs.writeFile(AUTOSTART, desktop, { mode: 0o644 })
  toast(ctx, "Abertura automática ao ligar o PC: ATIVADA")
}

async function addSkillDirectory(ctx: any) {
  let dir = await ctx.ui.dialog.prompt({ title: "Pasta de skills", placeholder: "~/projetos/minhas-skills" })
  if (!dir) return
  dir = dir.trim()
  if (dir.startsWith("~/")) dir = path.join(HOME, dir.slice(2))
  else if (dir.startsWith("$HOME/")) dir = path.join(HOME, dir.slice(6))
  if (!(await exists(dir))) {
    toast(ctx, `Pasta não encontrada: ${dir}`, "error")
    return
  }
  const raw = await fs.readFile(OPENCODE_JSONC, "utf8").catch(() => '{\n  "$schema": "https://opencode.ai/config.json"\n}\n')
  let obj: any
  try {
    obj = JSON.parse(raw)
  } catch {
    // JSONC com comentários: inserção textual no objeto raiz.
    const trimmed = raw.trimEnd()
    const addition = `${trimmed.endsWith(",") ? "" : ","}\n  "skills": ["${dir.replace(/"/g, '\\"')}"]`
    await fs.writeFile(OPENCODE_JSONC, trimmed.replace(/\}\s*$/, `${addition}\n}\n`), "utf8")
    toast(ctx, "Diretório de skills adicionado")
    return
  }
  const skills = Array.isArray(obj.skills) ? obj.skills : []
  if (!skills.includes(dir)) skills.push(dir)
  obj.skills = skills
  await writeObject(OPENCODE_JSONC, obj)
  toast(ctx, "Diretório de skills adicionado")
}

async function createExampleSkill(ctx: any) {
  let name = await ctx.ui.dialog.prompt({ title: "Nome da nova skill", placeholder: "minha-skill" })
  if (!name) return
  name = name.trim().toLowerCase().replace(/[^a-z0-9-]/g, "-").replace(/-+/g, "-")
  if (!name) return
  const dir = path.join(SKILLS_DIR, name)
  const file = path.join(dir, "SKILL.md")
  if (await exists(file)) {
    toast(ctx, `Skill "${name}" já existe`, "error")
    return
  }
  await fs.mkdir(dir, { recursive: true })
  await fs.writeFile(
    file,
    `---\nname: ${name}\ndescription: Descreva quando esta skill deve ser usada.\n---\n\n# ${name}\n\nInstruções da skill.\n`,
    "utf8",
  )
  toast(ctx, `Skill criada em ${file}`)
}

async function skillsMenu(ctx: any) {
  const choice = await ctx.ui.dialog.select({
    title: "Skills",
    options: [
      { title: "Abrir seletor de skills", value: "select", description: "Escolher uma skill na sessão atual" },
      { title: "Adicionar diretório de skills", value: "add", description: "Registrar uma pasta em opencode.jsonc" },
      { title: "Criar skill de exemplo", value: "create", description: "Gerar um SKILL.md inicial" },
    ],
  })
  if (!choice) return
  if (choice === "select") return ctx.keymap.dispatch("prompt.skills")
  if (choice === "add") return addSkillDirectory(ctx)
  if (choice === "create") return createExampleSkill(ctx)
}

async function devicesMenu(ctx: any) {
  const choice = await ctx.ui.dialog.select({
    title: "Conectar dispositivos",
    options: [
      { title: "Parear dispositivo", value: "server.pair", description: "Fluxo nativo de pareamento" },
      { title: "Servidores MCP", value: "mcp.list", description: "Conectar ferramentas externas" },
      { title: "Providers e integrações", value: "provider.connect", description: "Conectar contas de providers" },
    ],
  })
  if (choice) ctx.keymap.dispatch(choice)
}

async function antihackMenu(ctx: any) {
  const enabled = await securityEnabled()
  const choice = await ctx.ui.dialog.select({
    title: "Segurança anti-hack",
    options: [
      { title: enabled ? "Desativar" : "Ativar", value: enabled ? "disable" : "enable", description: "ClamAV + alerta em tela cheia" },
      { title: "Escanear agora", value: "scan", description: "varredura real com ClamAV" },
      { title: "Ver status", value: "status" },
      { title: "Instalar ClamAV", value: "setup", description: "mostra os comandos com sudo" },
      { title: "Fechar", value: "close" },
    ],
  })
  if (!choice || choice === "close") return
  if (choice === "scan") {
    const out = await runBin("coded-antihack", ["scan"])
    toast(ctx, out.slice(0, 240) || "Varredura concluída.", "info")
    return
  }
  if (choice === "status") {
    const out = await runBin("coded-antihack", ["status"])
    toast(ctx, out.slice(0, 300), "info")
    return
  }
  if (choice === "setup") {
    const out = await runBin("coded-antihack", ["setup"])
    await ctx.ui.dialog.alert({ title: "Instalar ClamAV", message: out })
    return
  }
  const out = await runBin("coded-antihack", [choice])
  toast(ctx, out.slice(0, 240) || `Anti-hack ${choice}.`)
}

async function developerMenu(ctx: any) {
  const token = await ctx.ui.dialog.prompt({ title: "Modo desenvolvedor — token", placeholder: "token" })
  if (!(await validToken(token))) {
    toast(ctx, "Token inválido. Modo desenvolvedor não liberado.", "error")
    return
  }
  const choice = await ctx.ui.dialog.select({
    title: "Modo desenvolvedor",
    options: [
      { title: "Teste de tela com vírus", value: "virus", description: "overlay + alarme com dados simulados" },
      { title: "Testar alarme", value: "alarm" },
      { title: "Escanear agora (ClamAV)", value: "scan" },
      { title: "Testar fundo do CODE", value: "bg" },
      { title: "Testar modo discreto", value: "discreet" },
      { title: "Ver status anti-hack", value: "status" },
      { title: "Instruções do ClamAV", value: "setup" },
      { title: "Fechar", value: "close" },
    ],
  })
  if (!choice || choice === "close") return
  if (choice === "virus") {
    await runBin("coded-antihack", ["test"])
    toast(ctx, "Teste de tela com vírus disparado.", "info")
    return
  }
  if (choice === "alarm") {
    await runBin("python3", [path.join(HOME, ".local", "bin", "coded-alarm.py")])
    toast(ctx, "Alarme tocado.", "info")
    return
  }
  if (choice === "bg") return backgroundMenu(ctx)
  if (choice === "discreet") {
    await runBin("coded-discreet", ["toggle"])
    toast(ctx, "Modo discreto alternado.", "info")
    return
  }
  const out = await runBin("coded-antihack", [choice])
  toast(ctx, out.slice(0, 280) || "Teste executado.", "info")
}

export default Plugin.define({
  id: "settings-hub.cli",
  setup(context) {
    context.keymap.layer(() => ({
      mode: "global",
      priority: 100,
      commands: [
        {
          id: "coded.skip",
          title: "SKIP — interromper e pedir para acelerar",
          group: "CODE",
          bind: "ctrl+g",
          palette: true,
          slash: { name: "skip" },
          suggested: true,
          run: async () => {
            try {
              const route: any = context.ui.router.current()
              const sessionID = route?.sessionID ?? route?.data?.sessionID
              if (!sessionID) {
                toast(context, "Nenhuma sessão ativa para interromper.", "error")
                return
              }
              await context.client.session.interrupt({ sessionID, resume: true })
              await context.client.session.prompt({
                sessionID,
                text: "Vá mais rápido com o que está fazendo: resuma e siga direto ao ponto.",
              })
              toast(context, "Interrompido — pedido para acelerar enviado.", "info")
            } catch (error) {
              toast(context, "Não foi possível interromper: " + String(error), "error")
            }
          },
        },
        {
          id: "settings-hub.open",
          title: "Abrir aba de configurações",
          group: "Configurações",
          bind: "ctrl+tab",
          palette: true,
          suggested: true,
          run: async () => {
            try {
              const autostart = await exists(AUTOSTART)
              const bgActive = (await readObject(CLI_JSON)).theme?.name === THEME_NAME
              const choice = await context.ui.dialog.select({
                title: "Aba de Configurações — Ctrl+Tab",
                options: [
                  { title: "Fundo do CODE (cor/imagem/opacidade)", value: "bg", description: bgActive ? "Tema customizado ativo" : "Tema padrão" },
                  { title: "Modo discreto (aparece com o mouse)", value: "discreet", description: "Janela do CODE na borda, opaca só no hover" },
                  { title: "Segurança anti-hack", value: "antihack", description: await securityEnabled() ? "ATIVADA — ClamAV em segundo plano" : "DESATIVADA — ative para usar ClamAV" },
                  { title: "Modo desenvolvedor (token)", value: "dev", description: "testes de tela, alarme e fundo" },
                  { title: "Doar / Apoiar (PIX)", value: "donate", description: "abre o Gmail — somente PIX" },
                  {
                    title: `Abrir ao ligar o PC — ${autostart ? "ATIVO" : "DESATIVADO"}`,
                    value: "autostart",
                    description: "Alterna inicialização automática na sessão gráfica",
                  },
                  { title: "Adicionar skills", value: "skills", description: "Selecionar, registrar pasta ou criar skill" },
                  { title: "Conectar dispositivos", value: "devices", description: "Pareamento, MCP e providers" },
                  { title: "Trocar tema", value: "theme", description: "Temas embutidos do OpenCode" },
                  { title: "Configurações nativas", value: "native", description: "Dialog de settings do OpenCode" },
                  { title: "Fechar", value: "close" },
                ],
              })
              if (!choice || choice === "close") return
              if (choice === "bg") return backgroundMenu(context)
              if (choice === "discreet") {
                await new Promise<void>((resolve) => {
                  execFile(path.join(HOME, ".local", "bin", "coded-discreet"), ["toggle"], { timeout: 5000 }, () => resolve())
                })
                toast(context, "Modo discreto alternado.", "info")
                return
              }
              if (choice === "antihack") return antihackMenu(context)
              if (choice === "dev") return developerMenu(context)
              if (choice === "donate") {
                const ok = await context.ui.dialog.confirm({
                  title: "Doar ao CODE",
                  message: "Por enquanto somente PIX...\n\nO Gmail será aberto para " + DONATE_EMAIL + ".",
                  label: { confirm: "Abrir Gmail", cancel: "Cancelar" },
                })
                if (!ok) return
                await new Promise<void>((resolve) => {
                  execFile("xdg-open", [DONATE_URL], { timeout: 6000 }, () => resolve())
                })
                toast(context, "Gmail aberto para apoio via PIX.")
                return
              }
              if (choice === "autostart") return toggleAutostart(context)
              if (choice === "skills") return skillsMenu(context)
              if (choice === "devices") return devicesMenu(context)
              if (choice === "theme") return context.keymap.dispatch("theme.switch")
              if (choice === "native") return context.keymap.dispatch("opencode.settings")
            } catch (error) {
              toast(context, `Falha: ${error instanceof Error ? error.message : String(error)}`, "error")
            }
          },
        },
      ],
      bindings: ["settings-hub.open"],
    }))
  },
})
