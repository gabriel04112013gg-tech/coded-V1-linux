import { Plugin } from "@opencode/plugin"
import { mkdir, readFile, writeFile, appendFile, readdir, open, stat } from "node:fs/promises"
import path from "node:path"

/**
 * Memória compartilhada entre TODAS as sessões e IAs do OpenCode.
 *
 * - MEMORY.md  -> fatos duráveis (preferências, decisões, contexto).
 * - INDEX.md   -> índice de uma linha por sessão já gravada.
 * - sessions/  -> transcrição completa de cada sessão (usuário + assistente).
 *
 * O hook `context` injeta o conteúdo de MEMORY.md + as linhas recentes de
 * INDEX.md no system prompt de CADA chamada de modelo, inclusive subagents
 * (vozes do Conselho). Assim todas as IAs "lembram" do passado.
 *
 * O evento `session.idle` grava automaticamente a transcrição da sessão ao
 * terminar. Ferramentas `memory_*` permitem recuperar sessões inteiras.
 */

const ROOT = "__HOME__/.config/opencode/memory"
const FACTS = path.join(ROOT, "MEMORY.md")
const INDEX = path.join(ROOT, "INDEX.md")
const SESSIONS = path.join(ROOT, "sessions")

const FACTS_HEADER = `# Memória compartilhada — OpenCode

Este arquivo é injetado automaticamente no contexto de TODAS as sessões e de TODAS as IAs
(inclusive subagents e as vozes do Conselho). Registre aqui apenas informação estável e útil
no longo prazo: preferências do usuário, decisões tomadas, contexto de projetos e conclusões.

Nunca registre segredos, credenciais ou dados sensíveis.

Formato recomendado para cada entrada:

## YYYY-MM-DD — tema curto
- Fato ou decisão em uma frase.

---
`

const INDEX_HEADER = `# Índice de sessões
Uma linha por sessão: data | titulo | agente | sessionID | resumo (determinístico)
Use memory_read / memory_search para abrir a transcrição completa.
---
`

async function ensureFiles() {
  await mkdir(SESSIONS, { recursive: true })
  try {
    await readFile(FACTS)
  } catch {
    await writeFile(FACTS, FACTS_HEADER)
  }
  let index: string
  try {
    index = await readFile(INDEX, "utf8")
  } catch {
    index = INDEX_HEADER
  }
  // Remove duplicatas de uma configuração anterior (duas instâncias/eventos).
  const seen = new Set<string>()
  const clean = index.split("\n").filter((line) => {
    if (!/^\d{4}-\d{2}-\d{2} \|/.test(line)) return true
    const sid = line.split(" | ")[3]
    if (!sid || seen.has(sid)) return false
    seen.add(sid)
    return true
  })
  await writeFile(INDEX, clean.join("\n"))
}

async function readIfExists(file: string): Promise<string> {
  try {
    return await readFile(file, "utf8")
  } catch {
    return ""
  }
}

function clip(text: string, max: number): string {
  const clean = text.replace(/\s+/g, " ").trim()
  return clean.length > max ? clean.slice(0, max) + "…" : clean
}

type Msg = {
  type?: string
  text?: string
  content?: Array<{ type?: string; text?: string }>
}

function extract(messages: readonly Msg[]) {
  const user: string[] = []
  const assistant: string[] = []
  for (const m of messages) {
    if (m.type === "user" && typeof m.text === "string" && m.text.trim()) {
      user.push(m.text.trim())
    }
    if (m.type === "assistant" && Array.isArray(m.content)) {
      const text = m.content
        .filter((p) => p && p.type === "text" && typeof p.text === "string")
        .map((p) => p.text!.trim())
        .filter(Boolean)
        .join("\n\n")
      if (text) assistant.push(text)
    }
  }
  return { user, assistant }
}

function transcript(messages: readonly Msg[]): string {
  const { user, assistant } = extract(messages)
  const lines: string[] = []
  const n = Math.max(user.length, assistant.length)
  for (let i = 0; i < n; i++) {
    if (user[i]) lines.push(`## Usuário\n\n${user[i]}\n`)
    if (assistant[i]) lines.push(`## Assistente\n\n${assistant[i]}\n`)
  }
  return lines.join("\n")
}

function digestLine(meta: any, messages: readonly Msg[]): string {
  const { user, assistant } = extract(messages)
  const date = new Date().toISOString().slice(0, 10)
  const title = clip(String(meta?.title ?? "sem título"), 60)
  const agent = clip(String(meta?.agent ?? "?"), 40)
  const sid = String(meta?.id ?? "")
  const first = user[0] ? clip(user[0], 180) : "(sem texto do usuário)"
  const last = assistant.length ? clip(assistant[assistant.length - 1], 260) : "(sem resposta)"
  return `${date} | ${title} | ${agent} | ${sid} | usuário: ${first} | resposta: ${last}`
}

export default Plugin.define({
  id: "shared-memory",
  async setup(ctx) {
    await ensureFiles()

    // 1) Memória disponível para TODAS as IAs em toda chamada de modelo.
    await ctx.session.hook("context", async (event) => {
      try {
        const facts = await readIfExists(FACTS)
        const index = await readIfExists(INDEX)
        const recent = index.split("\n").filter((l) => /^\d{4}-\d{2}-\d{2} \|/.test(l)).slice(-12)
        const blocks: string[] = []
        if (facts.trim()) blocks.push(`MEMÓRIA DURÁVEL:\n${facts.trim()}`)
        if (recent.length) blocks.push(`SESSÕES ANTERIORES (recentes):\n${recent.join("\n")}`)
        if (!blocks.length) return
        const text = `<shared-memory>\n${blocks.join("\n\n")}\n</shared-memory>\nUse memory_read/memory_search para recuperar a transcrição completa de qualquer sessão listada.`
        event.system.push({ type: "text", text: text.slice(0, 12000) })
      } catch (error) {
        console.error("[shared-memory] falha ao injetar memória:", error)
      }
    })

    // 2) Gravação automática ao fim da sessão.
    const saved = new Set<string>()
    const controller = new AbortController()
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({
          types: ["session.idle"],
          signal: controller.signal,
        })) {
          const e = event as any
          const sessionID = e?.data?.sessionID
          if (!sessionID || saved.has(sessionID)) continue
          saved.add(sessionID)
          try {
            const meta: any = await ctx.session.get({ sessionID })
            // Vozes do Conselho e outros subagents não poluem o índice;
            // a resposta do moderador já sintetiza o que importa.
            if (meta?.parentID) continue

            const messages = (await ctx.session.context({ sessionID })) as unknown as Msg[]
            const { user, assistant } = extract(messages)
            if (!user.length && !assistant.length) continue

            const indexText = await readIfExists(INDEX)
            if (indexText.includes(sessionID)) continue

            // Nome determinístico + criação exclusiva: apenas uma instância grava.
            const file = path.join(SESSIONS, `${sessionID}.md`)
            const body = [
              `# ${meta?.title ?? "Sessão"}`,
              "",
              `- Sessão: ${sessionID}`,
              `- Agente: ${meta?.agent ?? "?"}`,
              `- Data: ${new Date().toISOString()}`,
              "",
              transcript(messages),
              "",
            ].join("\n")
            let handle
            try {
              handle = await open(file, "wx")
            } catch (error: any) {
              if (error?.code === "EEXIST") continue
              throw error
            }
            await handle.writeFile(body)
            await handle.close()
            await appendFile(INDEX, digestLine(meta, messages) + "\n")
          } catch (error) {
            saved.delete(sessionID)
            console.error("[shared-memory] falha ao gravar sessão:", error)
          }
        }
      } catch (error) {
        if (!controller.signal.aborted) console.error("[shared-memory] event stream:", error)
      }
    })()

    // 3) Ferramentas para recuperar e escrever memória.
    await ctx.tool.transform((editor) => {
      editor.add({
        name: "memory_read",
        description:
          "Lê a transcrição completa de uma sessão anterior. Use o sessionID do índice de memória, um nome de arquivo parcial ou 'latest' para a mais recente.",
        input: {
          type: "object",
          properties: { session: { type: "string", description: "sessionID, parte do nome do arquivo ou 'latest'" } },
          required: ["session"],
          additionalProperties: false,
        },
        options: { codemode: true },
        execute: async (input) => {
          const q = String((input as { session: string }).session || "latest").trim()
          let files = (await readdir(SESSIONS)).filter((f) => f.endsWith(".md"))
          if (q === "latest" || q === "última" || q === "ultima") {
            const withTime = await Promise.all(
              files.map(async (file) => ({ file, mtime: (await stat(path.join(SESSIONS, file))).mtimeMs })),
            )
            withTime.sort((a, b) => a.mtime - b.mtime)
            files = withTime.map((x) => x.file)
          } else {
            files = files.filter((f) => f.includes(q))
          }
          const found = files[files.length - 1]
          if (!found) return { content: `Nenhuma transcrição encontrada para "${q}".` }
          return { content: await readFile(path.join(SESSIONS, found), "utf8") }
        },
      })

      editor.add({
        name: "memory_search",
        description:
          "Busca um termo (texto simples, case-insensitive) em MEMORY.md, INDEX.md e em todas as transcrições de sessões anteriores.",
        input: {
          type: "object",
          properties: { query: { type: "string" } },
          required: ["query"],
          additionalProperties: false,
        },
        options: { codemode: true },
        execute: async (input) => {
          const term = String((input as { query: string }).query || "").toLowerCase()
          if (!term) return { content: "Informe um termo de busca." }
          const files = [FACTS, INDEX, ...(await readdir(SESSIONS)).filter((f) => f.endsWith(".md")).map((f) => path.join(SESSIONS, f))]
          const hits: string[] = []
          for (const file of files) {
            const text = await readIfExists(file)
            const lines = text.split("\n")
            const matched = lines
              .map((line, i) => ({ line, i }))
              .filter(({ line }) => line.toLowerCase().includes(term))
              .slice(0, 12)
            for (const { line, i } of matched) {
              hits.push(`${path.basename(file)}:${i + 1}: ${clip(line, 400)}`)
              if (hits.length >= 60) break
            }
            if (hits.length >= 60) break
          }
          return { content: hits.length ? hits.join("\n") : `Nenhum resultado para "${term}".` }
        },
      })

      editor.add({
        name: "memory_remember",
        description:
          "Grava um fato durável em MEMORY.md para que TODAS as sessões e IAs futuras o leiam. Use quando o usuário expressar preferência, decidir algo ou quando uma conclusão importante deva sobreviver à sessão.",
        input: {
          type: "object",
          properties: {
            topic: { type: "string", description: "Tema curto" },
            fact: { type: "string", description: "Fato/decisão em uma ou poucas frases" },
          },
          required: ["topic", "fact"],
          additionalProperties: false,
        },
        options: { codemode: true },
        execute: async (input) => {
          const { topic, fact } = input as { topic: string; fact: string }
          const date = new Date().toISOString().slice(0, 10)
          await appendFile(FACTS, `\n## ${date} — ${clip(String(topic), 80)}\n- ${clip(String(fact), 1500)}\n`)
          return { content: `Memória registrada: ${topic}` }
        },
      })
    })

    return () => {
      controller.abort()
    }
  },
})
