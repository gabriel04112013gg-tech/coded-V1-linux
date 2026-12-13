---
name: opencode-mastery
description: Como usar o próprio OpenCode com eficiência — ferramentas nativas, Code Mode, subagents, skills, sessões, worktrees, automações, MCP e arquivos de configuração. Use ao trabalhar dentro do OpenCode ou configurá-lo.
---

# OpenCode Mastery

Referência prática sobre o próprio ambiente OpenCode desta máquina.

## Estrutura de configuração

```
~/.config/opencode/
├── skills/<nome>/SKILL.md      # skills globais
├── agents/                     # subagents customizados
├── commands/                   # comandos customizados
├── plugins/                    # plugins
└── pentest/INSTRUCTIONS.md     # regras globais de pentest desta máquina
```

Skills também podem ser locais ao projeto em `.opencode/skills/`. Use **globais** para algo que vale em toda sessão; **locais** para conhecimento específico do repositório.

## Ferramentas nativas

| Ferramenta | Uso |
|---|---|
| `read` | ler arquivo/diretório (texto, imagem, PDF) com números de linha |
| `write` | criar/substituir arquivo por completo (cria diretórios pais) |
| `edit` | substituir trecho exato; `oldString` única ou `replaceAll` |
| `glob` | buscar arquivos por padrão (`**/*.ts`) |
| `grep` | buscar conteúdo com regex/literal |
| `shell` | executar comandos bash (timeout; vira background se exceder) |
| `webfetch` | ler URL HTTP(S) como text/markdown/html |
| `websearch` | buscar na web (informação atual) |
| `question` | fazer perguntas ao usuário com opções |
| `subagent` | delegar tarefa a agente especializado (roda em background) |
| `skill` | carregar instruções de uma skill |

Prefira sempre a ferramenta dedicated over `shell` (ex.: `grep` em vez de `grep` via bash).

## Code Mode (`execute`)

Algumas ferramentas **só** funcionam dentro de JavaScript no `execute`:

- `search()` — descobre ferramentas disponíveis no catálogo; retorna `path` completo (ex.: `tools.opencode.list_mcp_resources`).
- `tools.opencode.*` — sessões, worktrees, modelos, MCP resources/events.
- `tools.automation.*` — criar/listar/deletar automações (cron, intervalo, data, eventos MCP).
- `fetch` — requisições HTTP dentro do runtime.

Regras: escreva JS puro (sem fence), `await` em chamadas que importam, use `Promise.allSettled` para paralelismo, nunca chame ferramentas de fora do catálogo.

### Automações

Use quando o usuário pedir "lembre-me", "repita", "toda segunda", "daqui a 20 minutos":

```js
await tools.automation.create({
  name: "check build",
  trigger: { type: "every", every: "1 hour" },
  action: { type: "prompt", prompt: "Verifique o build e reporte." }
})
```

`trigger` suporta `at`, `every`, `cron` (com `tz`) e `event` (MCP). `action` suporta `prompt`, `code` e `shell`.

### Worktrees e sessões

- `worktree_create({ name })` / `worktree_list()` / `worktree_remove({ directory, force? })`.
- `session.move({ directory })` muda o working directory — não rode ferramentas dependentes do destino na mesma chamada.
- `force: true` em `worktree_remove` **só** após confirmação do usuário.

### MCP

- `list_mcp_resources({ server? })` — documentos expostos por servidores MCP.
- `list_mcp_events({ server })` — eventos que podem virar trigger de automação.

## Subagents

Use `subagent` para paralelizar investigação independente. Agentes disponíveis nesta máquina incluem: `explore`, `general`, `code-auditor`, `web-hunter`, `infra-pentester`, `llm-redteam`, `recon`, `report-writer`, `conselho-*` (vozes de different models).

Subagents rodam em background e reportam quando ficam idle. Dê contexto completo no `prompt` — sessões filhas começam "fresh".

## Skills

- Carregue com `skill({ id })` quando a tarefa combinar com a descrição.
- Usuário pode invocar skill diretamente; o conteúdo aparece como `<skill_content>` e não precisa ser recarregado.
- `SKILL.md` = frontmatter (`name`, `description`) + markdown de instruções.
- Escreva descrições com **quando ativar** — é isso que dispara o carregamento automático.

## Boas práticas neste ambiente

- Responder em **pt-BR**, direto e objetivo (regra global).
- Em testes de segurança: gate de autorização, escopo explícito, janela de tempo, modo `ask` para comandos de ataque — nunca auto-aprovação.
- Evidência real: comando executado + saída + impacto verificado. Nunca inventar achado.
- Ações destrutivas exigem confirmação explícita.
- Não usar `/tmp` genérico; usar `/tmp/opencode` (pré-criado e aprovado).
- Preferir paralelismo em chamadas independentes.
- `generate_image` / `generate_video` **somente** quando o usuário pedir explicitamente.
