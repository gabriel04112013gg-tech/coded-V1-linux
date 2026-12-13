# CODE (coded-V1)

**CODE** é um MOD do [OpenCode](https://opencode.ai): o mesmo agente de código, com identidade própria, agentes, comandos, plugins, tema, pets, trava de propriedade e preservação automática.

- **Desenvolvedor:** Gabriel
- **Template/base:** OpenCode
- **Versão atual:** ver `VERSION`

## Instalação

Pré-requisito: OpenCode instalado (o CODE reaplica o rebrand sobre o binário).

```bash
# 1. OpenCode (oficial)
curl -fsSL https://opencode.ai/v2/install | bash

# 2. CODE
./install.sh
```

O `install.sh` faz backup de tudo que substitui em `~/.config/coded-v1-backups/<timestamp>/`, gera o token de alteração (modo `600`) e guarda uma cópia local do pacote em `~/.local/share/coded/release/`.

## Atualização do OpenCode sem perder o CODE

É automática. A cada vez que você roda `coded`:

1. `coded` chama `coded-preserve` antes de abrir o TUI.
2. Se a versão do binário mudou **ou** o rebrand está ausente, ele:
   - faz backup do binário novo (`opencode.pristine-<timestamp>`);
   - reaplica o rebrand coded-V1 e valida com `--help`;
   - restaura **todos** os arquivos do CODE a partir de `~/.local/share/coded/release/`;
   - registra a versão processada em `~/.local/share/coded/.opencode-version`.
3. Se nada mudou, não faz nada.

Na prática:

```bash
curl -fsSL https://opencode.ai/v2/install | bash   # você atualiza o OpenCode
coded                                             # o CODE se reaplica sozinho
```

Verificação manual:

```bash
coded-preserve --check     # 0 = OK; 10 = atualização pendente; 11 = rebrand ausente
coded-preserve --force     # reaplica mesmo sem mudança de versão
tail -f ~/.local/share/coded/preserve.log
```

O comando `/update` continua disponível para atualizar a versão do CODE e reaplicar o rebrand sob confirmação explícita.

## O que está incluído

| Item | Conteúdo |
|---|---|
| `bin/` | wrapper `coded`, `coded-preserve`, `coded-update`, `coded-unlock`, pets, voz, anti-hack, exportador, capturas |
| `share/coded/` | `rebrand.py`, testes |
| `share/icons/`, `share/applications/`, `share/systemd/` | ícones, atalhos e units do usuário |
| `config/opencode/` | agents, commands, plugins (`coded-guard`, `settings-hub`, `title-brand`, `shared-memory`, `modes-menu`), skills, tema, `opencode.jsonc` |
| `pet/PetDesktop/` | mascote Pip e os pets Mint/Rose/Amber/Sky |
| `docs/` | documentação de referência |

## O que NÃO está incluído (segurança)

- Binário do OpenCode (~263 MB) — baixado pelo script oficial.
- `.coded-token`, `.coded-auth`, `.coded-dev-license.json`, `CODE-TOKEN.txt`.
- `coded-pay.env`, `payments.db*`, `coded-pay-user.json`, `service.json`.
- `memory/`, transcrições de sessão, `pentest/`, `hydra.restore`.
- `node_modules/`, repos vendored (`elevenlabs-python`, `animation-skills`), `__pycache__`.
- O pacote Windows separado (`coded-windows/`) também não entra aqui.

O `scripts/package.sh` refaz esta pasta a partir da instalação local, com os mesmos filtros, sem modificar os originais.

## Segurança

- `coded-guard` exige `coded-unlock <token>` para alterar arquivos do CODE fora do `/update`.
- Permissões padrão do OpenCode: `shell`/`edit` em `ask`.
- Anti-hack é opcional e usa credenciais locais, nunca versionadas.
- **CODED Pay foi removido**: sem servidor de pagamentos, webhook, banco de dados, licença paga ou checkout. Apoio apenas por PIX via Gmail.

## Apoio

Se quiser apoiar o projeto, use a chave PIX (Gmail):

```text
gabriel04112013gg@gmail.com
```

Créditos: Gabriel (desenvolvedor) · OpenCode (template).
