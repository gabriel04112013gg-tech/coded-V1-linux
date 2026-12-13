import { Plugin } from "@opencode/plugin/tui"

// Substitui o prefixo fixo "OC | " do OpenCode por "CODE | <assunto da sessão>".
// O título nativo deve ser desligado em cli.json: "terminal": { "title": false }.
const PREFIX = "CODE"
let last = ""

function setTitle(subject?: unknown) {
  const clean = String(subject ?? "")
    .replace(/[\u0000-\u001f\u007f]/g, " ")
    .trim()
    .slice(0, 100)
  const title = clean ? `${PREFIX} | ${clean}` : PREFIX
  if (title === last) return
  last = title
  const out = (globalThis as any)?.process?.stdout
  out?.write?.(`\u001b]0;${title}\u0007`)
}

export default Plugin.define({
  id: "title-brand.tui",
  setup(ctx) {
    setTitle()
    const timer = setInterval(() => {
      try {
        const route: any = ctx.ui.router.current()
        const sessionID = route?.sessionID ?? route?.data?.sessionID ?? route?.data?.id
        let subject: unknown = ""
        if (sessionID) {
          const session: any = ctx.data.session.get(sessionID)
          subject = session?.title ?? ""
        }
        setTitle(subject)
      } catch {
        setTitle()
      }
    }, 1500)
    return () => clearInterval(timer)
  },
})
