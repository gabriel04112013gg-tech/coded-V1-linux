<p align="center">
  <img src="docs/code-banner.png" alt="CODE v0.1.2" width="900">
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License"></a>
  <img src="https://img.shields.io/badge/branch-main-blue.svg" alt="branch">
  <img src="https://img.shields.io/github/commit-activity/t/gabriel04112013gg-tech/coded-V1-linux?color=7c3aed" alt="commits">
  <img src="https://img.shields.io/github/stars/gabriel04112013gg-tech/coded-V1-linux?style=social" alt="stars">
  <img src="https://img.shields.io/github/forks/gabriel04112013gg-tech/coded-V1-linux?style=social" alt="forks">
  <img src="https://img.shields.io/badge/version-0.1.2-00e5ff" alt="version">
</p>

# CODE (coded-V1)

**CODE** é um MOD do [OpenCode](https://opencode.ai): o mesmo agente de código, com identidade própria, agentes, comandos, plugins, tema, pets, trava de propriedade e preservação automática.

| | |
|---|---|
| **Desenvolvedor** | Gabriel |
| **Template/base** | OpenCode |
| **Versão** | `0.1.2` |
| **Plataformas** | Linux desktop · [Termux](https://github.com/gabriel04112013gg-tech/coded-V1-termux) · [Windows](https://github.com/gabriel04112013gg-tech/coded-V1-windows) · [MacBook](https://github.com/gabriel04112013gg-tech/coded-V1-mac) |

![Repositório no GitHub](docs/github-home.png)

## Interface do CODE

Captura real do TUI executando `~/.local/bin/coded` — logo rebrandado, sessão ativa, prompt e agente padrão:

![Interface do CODE](docs/coded-interface-tui.png)

## Modos e arquitetura

O **OpenCode** é o motor; o **CODE** é a camada de identidade, modos, trava e preservação adicionada sobre ele. Detalhes em [MODOS.md](MODOS.md).

### O que vem no OpenCode (nativo)

| Recurso | Função |
|---|---|
| **build** | Agente padrão, acesso total para desenvolver |
| **plan** | Somente leitura — analisa sem editar |
| **general** | Subagente para buscas e tarefas múltiplas |
| **CLI/TUI/Desktop/Web** | Interfaces; `Tab` troca de agente |
| **Providers / MCP / skills / themes** | Modelos, ferramentas e personalização |
| **Permissões e sessões** | `ask`/`allow`, worktrees, Code Mode, subagents |

### O que adicionamos no CODE

| Camada | O que é |
|---|---|
| **Rebrand** | `OpenCode → Coded-V1` no bytecode e logo base64 |
| **Wrapper `coded`** | Saudação, preservação e execução do binário |
| **`coded-preserve`** | Reaplica o CODE após cada atualização do OpenCode |
| **`coded-update`** | Rebrand/versão com backup e verificação |
| **`coded-unlock`** | Trava de propriedade com token local |
| **`coded-id` / `coded-data`** | Sala multiplayer e export/import com filtro anti-segredos |
| **`coded-guard`** | Protege arquivos do CODE; `/update` é isento |
| **Agents, commands, plugins, tema e pets** | Camada de modos e identidade do CODE |
| **Removido** | CODED Pay, webhook, banco, licença paga e checkout |

### Modos nesta edição

- **Agents (26):** `automacao`, `autopilot`, `code`, `code-auditor`, `conselho`, `conselho-beam`, `conselho-big-pickle`, `conselho-deepseek`, `conselho-flint`, `conselho-hy4`, `conselho-iceman`, `conselho-mimo`, `conselho-nemotron-lightning`, `conselho-nemotron-vl`, `conselho-seaglass`, `conselho-tidepool`, `infra-pentester`, `llm-redteam`, `pensativo`, `pentester`, `pet-coded`, `recon`, `report-writer`, `update`, `voz`, `web-hunter`
- **Commands (15):** `/audit`, `/automacao`, `/code`, `/conselho`, `/hunt`, `/pensativo`, `/pet-off`, `/pet-on`, `/recon`, `/report`, `/room`, `/scope`, `/update`, `/validate`, `/voz`
- **Plugins:** `coded-guard`, `pet-lifecycle`, `settings-hub`, `shared-memory`, `title-brand`
- **Padrão:** `pentester`

### `coded-unlock` — trava de autoria

- O `install.sh` gera o token (modo `600`) e o guarda **só na máquina** — nunca entra no repositório.
- `coded-unlock <token>` libera alterações; `coded-unlock lock` revoga.
- `/update` é **isento**; o agente `update` ativo exige token.
- É trava de **dono/desenvolvedor local**, não verificação online: quem tem o token local desbloqueia.
- Apoio é apenas por PIX (Gmail).


## Instalação

```bash
curl -fsSL https://opencode.ai/v2/install | bash   # OpenCode oficial
./install.sh                                       # CODE
```

O `install.sh` faz backup em `~/.config/coded-v1-backups/<timestamp>/`, gera o token de alteração (modo `600`) e guarda uma cópia do pacote em `~/.local/share/coded/release/`.

## Preservação automática

A cada execução de `coded`, o `coded-preserve` compara a versão do binário com a registrada. Se houve atualização ou o rebrand desapareceu, ele faz backup do binário novo, reaplica o rebrand e restaura **todos** os arquivos do CODE a partir do pacote local.

```bash
curl -fsSL https://opencode.ai/v2/install | bash   # você atualiza o OpenCode
coded                                             # o CODE se reaplica sozinho

coded-preserve --check     # 0 = OK · 10 = atualização pendente · 11 = rebrand ausente
coded-preserve --force     # reaplicar manualmente
tail -f ~/.local/share/coded/preserve.log
```

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `bin/` | `coded`, `coded-preserve`, `coded-update`, `coded-unlock`, pets, voz, anti-hack, exportador, capturas |
| `share/coded/` | `rebrand.py`, testes |
| `share/{icons,applications,systemd}/` | ícones, atalhos e units do usuário |
| `config/opencode/` | agents, commands, plugins (`coded-guard`, `settings-hub`, `title-brand`, `shared-memory`, `modes-menu`), skills, tema |
| `pet/PetDesktop/` | mascote Pip e os pets Mint/Rose/Amber/Sky |
| `docs/` | banner, captura e documentação |
| `scripts/package.sh` | refaz a pasta a partir da instalação local, com filtros anti-segredos |

## Segurança

- `coded-guard` exige `coded-unlock <token>` para alterar arquivos do CODE fora do `/update`.
- Permissões padrão do OpenCode: `shell`/`edit` em `ask`.
- Anti-hack é opcional e usa credenciais locais, nunca versionadas.
- **Sem CODED Pay**: nenhum servidor de pagamentos, webhook, banco de dados, licença paga ou checkout.

## O que não está incluído

Binário do OpenCode, `.coded-token`, `.coded-auth`, `.coded-dev-license.json`, `CODE-TOKEN.txt`, `coded-pay.env`, `payments.db*`, `service.json`, `memory/`, transcrições, `hydra.restore`, `node_modules/`, repos vendored e `__pycache__`.

## Apoio

Chave PIX (Gmail): **gabriel04112013gg@gmail.com**

Créditos: Gabriel (desenvolvedor) · OpenCode (template).
