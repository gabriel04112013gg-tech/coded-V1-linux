#!/usr/bin/env bash
# coded-V1 — instalador do pacote completo.
# Uso: ./install.sh [--yes]
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_HOME="${HOME}"
YES=0
APPS="ask"
for arg in "$@"; do
  case "$arg" in
    -y|--yes) YES=1 ;;
    --with-apps) APPS="yes" ;;
    --no-apps) APPS="no" ;;
    *) echo "Argumento desconhecido: $arg" >&2; exit 2 ;;
  esac
done

STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP_DIR="${TARGET_HOME}/.config/coded-v1-backups/${STAMP}"
BIN="${TARGET_HOME}/.opencode/bin/opencode"

# ID da sala de programação multiplayer: preserva o atual ou gera um novo.
ROOM_ID="$(grep -o '"room_id"[[:space:]]*:[[:space:]]*"[^"]*"' \
  "${TARGET_HOME}/.config/opencode/opencode.jsonc" 2>/dev/null \
  | head -1 | sed 's/.*"\([^"]*\)"$/\1/' || true)"
[ -n "$ROOM_ID" ] || ROOM_ID="$(python3 -c 'import uuid; print(uuid.uuid4())')"

log() { printf '%s\n' "$*"; }

confirm() {
  local msg="$1" ans
  if [ "$YES" -eq 1 ]; then return 0; fi
  read -r -p "$msg [s/N] " ans || return 1
  case "$ans" in
    s|S|sim|SIM|yes|YES) return 0 ;;
    *) return 1 ;;
  esac
}

confirm_yes() {
  local msg="$1" ans
  if [ "$YES" -eq 1 ]; then return 0; fi
  read -r -p "$msg [S/n] " ans || return 0
  case "$ans" in
    n|N|nao|NAO|no|NO) return 1 ;;
    *) return 0 ;;
  esac
}

is_text_file() {
  case "$(basename "$1")" in
    coded|coded-app|coded-update|coded-unlock|coded-id|coded-appearance|coded-discreet|coded-antihack) return 0 ;;
  esac
  case "$1" in
    *.md|*.txt|*.json|*.jsonc|*.ts|*.sh|*.py|*.desktop|*.svg) return 0 ;;
    *) return 1 ;;
  esac
}

backup_if_exists() {
  local dest="$1" rel target
  if [ -e "$dest" ]; then
    rel="${dest#${TARGET_HOME}/}"
    target="${BACKUP_DIR}/${rel}"
    mkdir -p "$(dirname "$target")"
    cp -a "$dest" "$target"
  fi
}

install_file() {
  local src="$1" dest="$2"
  mkdir -p "$(dirname "$dest")"
  backup_if_exists "$dest"
  if is_text_file "$src"; then
    sed -e "s|__HOME__|${TARGET_HOME}|g" -e "s|__ROOM_ID__|${ROOM_ID}|g" "$src" > "$dest"
  else
    cp -f "$src" "$dest"
  fi
  chmod --reference="$src" "$dest" 2>/dev/null || true
}

install_exec() {
  install_file "$1" "$2"
  chmod +x "$2"
}

install_tree() {
  local src="$1" dst="$2" item rel dest
  while IFS= read -r -d '' item; do
    rel="${item#${src}/}"
    dest="${dst}/${rel}"
    install_file "$item" "$dest"
  done < <(find "$src" -type f -print0)
}

log "coded-V1 — instalação em ${TARGET_HOME}"
log "Backup de arquivos substituídos: ${BACKUP_DIR}"
if ! confirm "Instalar/substituir os arquivos do coded-V1?"; then
  log "Cancelado. Nenhum arquivo foi alterado."
  exit 1
fi

# 1. Garante o binário do OpenCode (o rebrand é aplicado sobre ele).
if [ ! -x "$BIN" ]; then
  log ""
  log "Binário do OpenCode não encontrado em ${BIN}."
  if confirm "Baixar e instalar o OpenCode pelo script oficial (curl ... | bash)?"; then
    curl -fsSL https://opencode.ai/v2/install | bash
  else
    log "Instale o OpenCode primeiro: curl -fsSL https://opencode.ai/v2/install | bash"
    log "Depois rode este instalador novamente."
    exit 1
  fi
fi

if [ ! -x "$BIN" ]; then
  log "ERRO: o binário ainda não está em ${BIN}." >&2
  exit 1
fi

# 2. Aplica o rebrand (substituições de mesmo tamanho no bytecode do Bun).
if python3 "${REPO_ROOT}/share/coded/rebrand.py" --check "$BIN" >/dev/null 2>&1; then
  log "Rebrand já presente no binário."
else
  backup_if_exists "$BIN"
  if [ -f "${BACKUP_DIR}/.opencode/bin/opencode" ]; then
    log "Binário original preservado em ${BACKUP_DIR}/.opencode/bin/opencode"
  fi
  python3 "${REPO_ROOT}/share/coded/rebrand.py" "$BIN"
fi

# 3. Wrappers, scripts e arquivos de desktop.
install_exec "${REPO_ROOT}/bin/coded" "${TARGET_HOME}/.local/bin/coded"
install_exec "${REPO_ROOT}/bin/coded-preserve" "${TARGET_HOME}/.local/bin/coded-preserve"
install_exec "${REPO_ROOT}/bin/coded-app" "${TARGET_HOME}/.local/bin/coded-app"
install_exec "${REPO_ROOT}/bin/coded-update" "${TARGET_HOME}/.local/bin/coded-update"
install_exec "${REPO_ROOT}/bin/coded-unlock" "${TARGET_HOME}/.local/bin/coded-unlock"
install_exec "${REPO_ROOT}/bin/coded-id" "${TARGET_HOME}/.local/bin/coded-id"
install_exec "${REPO_ROOT}/bin/coded-appearance" "${TARGET_HOME}/.local/bin/coded-appearance"
install_exec "${REPO_ROOT}/bin/coded-discreet" "${TARGET_HOME}/.local/bin/coded-discreet"
install_exec "${REPO_ROOT}/bin/coded-antihack" "${TARGET_HOME}/.local/bin/coded-antihack"
install_exec "${REPO_ROOT}/bin/coded-alarm.py" "${TARGET_HOME}/.local/bin/coded-alarm.py"
install_exec "${REPO_ROOT}/bin/coded-alert.py" "${TARGET_HOME}/.local/bin/coded-alert.py"
install_exec "${REPO_ROOT}/share/coded/rebrand.py" "${TARGET_HOME}/.local/share/coded/rebrand.py"
install_file "${REPO_ROOT}/VERSION" "${TARGET_HOME}/.local/share/coded/VERSION"

# Token de propriedade do CODE (nunca vai para o repositório).
TOKEN_FILE="${TARGET_HOME}/.config/opencode/.coded-token"
if [ ! -f "$TOKEN_FILE" ]; then
  mkdir -p "$(dirname "$TOKEN_FILE")"
  ( umask 077; python3 -c 'import secrets; print(secrets.token_hex(16))' > "$TOKEN_FILE" )
  chmod 600 "$TOKEN_FILE"
  log "Token do CODE gerado em $TOKEN_FILE."
fi

# Cópia só do dono na área de trabalho (fora do repositório).
DESKTOP_DIR="${TARGET_HOME}/Área de trabalho"
[ -d "$DESKTOP_DIR" ] || DESKTOP_DIR="${TARGET_HOME}/Desktop"
if [ -d "$DESKTOP_DIR" ]; then
  (
    umask 077
    {
      printf 'CODE — TOKEN DE ALTERAÇÃO (SÓ SEU)\n==================================\n\n'
      printf 'Token: %s\n\n' "$(cat "$TOKEN_FILE")"
      printf 'Use: coded-unlock %s\n\n' "$(cat "$TOKEN_FILE")"
      printf 'Bloquear: coded-unlock lock\n\n'
      printf 'Cópia do sistema: %s (600)\n\n' "$TOKEN_FILE"
      printf 'NÃO coloque este arquivo no GitHub e não compartilhe.\n'
      printf 'O /update não precisa de token.\n'
    } > "${DESKTOP_DIR}/CODE-TOKEN.txt"
  )
  chmod 600 "${DESKTOP_DIR}/CODE-TOKEN.txt"
  log "Token também salvo na área de trabalho: ${DESKTOP_DIR}/CODE-TOKEN.txt"
fi
install_tree "${REPO_ROOT}/share/icons" "${TARGET_HOME}/.local/share/icons"

# 4. Configuração, agentes, comandos, plugins e skills do OpenCode.
install_tree "${REPO_ROOT}/config" "${TARGET_HOME}/.config"

# 5. Mascote Pip e seu atalho no menu de aplicativos.
install_tree "${REPO_ROOT}/pet/PetDesktop" "${TARGET_HOME}/Projetos/PetDesktop"
python3 "${TARGET_HOME}/Projetos/PetDesktop/make_presets.py" >/dev/null 2>&1 || true

# 5b. Atalhos na tela de aplicativos (CODE, modo discreto e pets).
case "$APPS" in
  yes) want_apps=1 ;;
  no) want_apps=0 ;;
  *)
    log ""
    if confirm_yes "Criar os apps na tela de aplicativos (CODE, CODE Discreto e pets)?"; then
      want_apps=1
    else
      want_apps=0
    fi
    ;;
esac
if [ "$want_apps" -eq 1 ]; then
  install_file "${REPO_ROOT}/share/applications/coded-v1-final.desktop" \
    "${TARGET_HOME}/.local/share/applications/coded-v1-final.desktop"
  install_file "${REPO_ROOT}/share/applications/coded-discreet.desktop" \
    "${TARGET_HOME}/.local/share/applications/coded-discreet.desktop"
  install_file "${REPO_ROOT}/pet/PetDesktop/pip-pet.desktop" \
    "${TARGET_HOME}/.local/share/applications/pip-pet.desktop"
else
  log "Atalhos de aplicativos não foram criados."
fi

# 6. Documentação de referência do mascote.
install_tree "${REPO_ROOT}/docs" "${TARGET_HOME}/.local/share/doc/coded-v1"

# 7. Cópia local do pacote e registro da versão do binário.
#    É isso que permite reaplicar TODO o CODE após qualquer atualização
#    futura do OpenCode (coded-preserve detecta a troca de versão).
RELEASE_LOCAL="${TARGET_HOME}/.local/share/coded/release"
mkdir -p "$RELEASE_LOCAL"
cp -a "${REPO_ROOT}/." "${RELEASE_LOCAL}/"
find "$RELEASE_LOCAL" \( -name '.git' -o -name '.env' -o -name '.env.*' \
  -o -name '*.db' -o -name '*.db-*' -o -name '.coded-token' -o -name '.coded-auth' \
  -o -name '.coded-dev-license.json' -o -name 'CODE-TOKEN.txt' -o -name '*.pristine-*' \
  -o -name '*.bak-*' -o -name '__pycache__' -o -name '*.pyc' -o -name 'node_modules' \
  \) -exec rm -rf {} + 2>/dev/null || true
"$BIN" --version 2>&1 | head -1 > "${TARGET_HOME}/.local/share/coded/.opencode-version"
log "Pacote local para preservação: ${RELEASE_LOCAL}"
log "Versão registrada do OpenCode: $(cat "${TARGET_HOME}/.local/share/coded/.opencode-version")"

log ""
log "==> Verificação"
"$BIN" --version || true
"${TARGET_HOME}/.local/bin/coded" --version || true
"${TARGET_HOME}/.local/bin/coded-id" || true
"${TARGET_HOME}/.local/bin/coded-antihack" status || true
python3 "${TARGET_HOME}/.local/share/coded/rebrand.py" --check "$BIN" || true

case ":${PATH}:" in
  *":${TARGET_HOME}/.local/bin:"*) ;;
  *) log ""; log "AVISO: ${TARGET_HOME}/.local/bin não está no PATH. Adicione ao ~/.bashrc:" ;;
esac
log '  export PATH="$HOME/.local/bin:$PATH"'

log "Se o pet não aparecer: python3 -m pip install -r ${TARGET_HOME}/Projetos/PetDesktop/requirements.txt"
log "Reinicie o OpenCode/TUI para aplicar as configurações e o rebrand."
log "Concluído."
