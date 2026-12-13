# Modos do CODE — edição Linux desktop

> Como ler: o **OpenCode** é o motor; o **CODE** é a camada de identidade, modos, trava e preservação adicionada sobre ele.

## O que vem no OpenCode (nativo)

| Recurso | Função |
|---|---|
| **build** | Agente padrão do OpenCode, acesso total para desenvolver |
| **plan** | Somente leitura — analisa sem editar |
| **general** | Subagente para buscas e tarefas múltiplas |
| **CLI/TUI/Desktop/Web** | Interfaces; `Tab` troca de agente |
| **Providers / MCP / skills / commands / themes** | Modelos, ferramentas externas e personalização |
| **Permissões e sessões** | `ask`/`allow`, worktrees, Code Mode, subagents |

## O que adicionamos no CODE

| Camada | O que é |
|---|---|
| **Rebrand** | `OpenCode → Coded-V1` no bytecode (ASCII + UTF-16LE) e logo base64 |
| **Wrapper `coded`** | Saúda/despede, dispara a preservação e executa o binário |
| **`coded-preserve`** | Detecta troca de versão do OpenCode, reaplica o rebrand e restaura tudo |
| **`coded-update`** | Reaplica rebrand/versão com backup e verificação |
| **`coded-unlock`** | Trava de propriedade — libera alterações mediante token |
| **`coded-id`** | ID da sala de programação multiplayer |
| **`coded-data`** | Exporta/importa dados do usuário com filtro anti-segredos |
| **`coded-guard`** | Bloqueia edição de arquivos protegidos sem token, exceto `/update` |
| **Tema `coded-purple`** | Identidade visual do TUI |
| **Pets e capturas** | Mascote e fotos reais via `coded-pensativo-shot` |
| **Removido** | CODED Pay, webhook, banco de dados, licença paga e checkout |

## Modos / agents nesta edição (26)

| Modo | Função |
|---|---|
| `code` | Programação colaborativa: explora, apresenta 2–3 abordagens, escreve plano e edita após confirmação |
| `update` | Reaplica rebrand e versão; isento via `/update`, exige token se ativado como agente |
| `pensativo` | Raciocínio em três passagens, barra de progresso e capturas reais |
| `automacao` | Agendamentos e tarefas locais repetitivas |
| `voz` | Microfone, Whisper e síntese de voz |
| `room` | Sala de programação multiplayer |
| `pentester` | Agente padrão — pentest com escopo e metodologia |
| `recon` / `web-hunter` / `infra-pentester` / `llm-redteam` / `code-auditor` / `report-writer` / `scope` | Especialistas de segurança e relatório |
| `conselho-*` | Vozes independentes do Conselho de IAs |
| `autopilot` | Modo autônomo do OpenCode |
| `pet-coded` | Mascote (quando presente) |

**Agents presentes:** `automacao`, `autopilot`, `code`, `code-auditor`, `conselho`, `conselho-beam`, `conselho-big-pickle`, `conselho-deepseek`, `conselho-flint`, `conselho-hy4`, `conselho-iceman`, `conselho-mimo`, `conselho-nemotron-lightning`, `conselho-nemotron-vl`, `conselho-seaglass`, `conselho-tidepool`, `infra-pentester`, `llm-redteam`, `pensativo`, `pentester`, `pet-coded`, `recon`, `report-writer`, `update`, `voz`, `web-hunter`

## Commands nesta edição (15)

`/audit`, `/automacao`, `/code`, `/conselho`, `/hunt`, `/pensativo`, `/pet-off`, `/pet-on`, `/recon`, `/report`, `/room`, `/scope`, `/update`, `/validate`, `/voz`

## Plugins nesta edição

`coded-guard`, `pet-lifecycle`, `settings-hub`, `shared-memory`, `title-brand`

## `coded-unlock` — trava de autoria

- O `install.sh` gera um token (`secrets.token_hex(16)`, modo `600`) e o guarda **só na máquina** — ele nunca entra neste repositório.
- `coded-unlock <token>` grava `.coded-auth` = `permanent`; `coded-unlock lock` revoga.
- O comando `/update` é **isento** pela marca `CODED_UPDATE_COMMAND_V1`; o **agente `update` ativo** exige token.
- É uma trava de **dono/desenvolvedor local**, não uma verificação online de identidade: quem tem acesso ao arquivo do token consegue desbloquear.
- Nesta edição, a licença paga não é necessária — o apoio é apenas por PIX (Gmail).

## Diferenças entre as edições

| Edição | Perfil |
|---|---|
| Linux desktop | Completa: pets, voz, ícones, systemd e anti-hack opcional |
| Termux | Somente terminal; sem pets, voz, X11, systemd e gráficos |
| Windows | Instalador PowerShell; binário `coded.exe` fora do repositório |
| macOS | Instalador Homebrew; sem systemd, GNOME e xdotool |

Repositório: https://github.com/gabriel04112013gg-tech/coded-V1-linux
