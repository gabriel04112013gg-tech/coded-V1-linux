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

## Modos e arquitetura

Veja [MODOS.md](MODOS.md) — o que é nativo do OpenCode, o que adicionamos, a lista de agents/commands desta edição e como funciona o `coded-unlock`.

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
