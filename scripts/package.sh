#!/usr/bin/env bash
# Reempacota o CODE instalado nesta máquina para a pasta GitHub.
# NÃO modifica os arquivos instalados — apenas copia para a pasta release.
# Segredos, estado pessoal e dependências de terceiros são excluídos.
set -euo pipefail

HOME_DIR="${HOME:-/home/gabriel-137}"
SRC_REPO="${HOME_DIR}/Área de trabalho/etc./coded-v1"
INSTALLED="${HOME_DIR}/.local"
CONFIG="${HOME_DIR}/.config/opencode"
OUT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Padrões que NUNCA entram no pacote público.
EXCLUDES=(
  -name '.git' -o -name '.env' -o -name '.env.*'
  -o -name '*.db' -o -name '*.db-*' -o -name '*.sqlite*'
  -o -name '.coded-token' -o -name '.coded-auth'
  -o -name '.coded-dev-license.json' -o -name 'CODE-TOKEN.txt'
  -o -name '*.log' -o -name '*.bak' -o -name '*.bak-*' -o -name '*.pristine-*'
  -o -name '__pycache__' -o -name '*.pyc'
  -o -name 'memory' -o -name 'pentest'
  -o -name 'elevenlabs-python' -o -name 'animation-skills'
  -o -name 'coded-pay*' -o -name 'coded_pay*' -o -name 'test_coded_pay.py'
  -o -name 'coded-virus-report.json'
  -o -name 'coded-security.json' -o -name 'service.json'
  -o -name 'cli.json' -o -name 'coded-appearance.json'
  -o -name 'hydra.restore' -o -name '*.restore'
  -o -name 'coded-pay-user.json' -o -name 'coded-pay.env'
)

copy_tree() {
  local src="$1" dst="$2"
  [ -e "$src" ] || return 0
  mkdir -p "$dst"
  find "$src" -mindepth 1 \( "${EXCLUDES[@]}" \) -prune -o -print0 \
    | while IFS= read -r -d '' item; do
        rel="${item#${src}/}"
        if [ -d "$item" ]; then
          mkdir -p "${dst}/${rel}"
        else
          mkdir -p "${dst}/$(dirname "$rel")"
          cp -a "$item" "${dst}/${rel}"
        fi
      done
}

# Só os executáveis do CODE (não ffmpeg/node/etc. da ~/.local/bin).
copy_code_bin() {
  local src="$1" dst="$2" item base
  [ -d "$src" ] || return 0
  mkdir -p "$dst"
  for item in "$src"/*; do
    [ -f "$item" ] || continue
    base="$(basename "$item")"
    case "$base" in
      coded*|code-voice) cp -a "$item" "${dst}/${base}" ;;
    esac
  done
}

echo "[package] fonte canônica: $SRC_REPO"
copy_tree "$SRC_REPO" "$OUT"

echo "[package] sincronizando executáveis do CODE"
copy_code_bin "${INSTALLED}/bin" "${OUT}/bin"

echo "[package] sincronizando agents/commands do instalado"
copy_tree "${CONFIG}/agents" "${OUT}/config/opencode/agents"
copy_tree "${CONFIG}/commands" "${OUT}/config/opencode/commands"
copy_tree "${CONFIG}/plugins/coded-guard" "${OUT}/config/opencode/plugins/coded-guard"
copy_tree "${CONFIG}/themes" "${OUT}/config/opencode/themes"

echo "[package] share/coded e ícones"
copy_tree "${INSTALLED}/share/coded/rebrand.py" "${OUT}/share/coded/rebrand.py" 2>/dev/null || \
  cp -a "${INSTALLED}/share/coded/rebrand.py" "${OUT}/share/coded/rebrand.py"
copy_tree "${INSTALLED}/share/coded/tests" "${OUT}/share/coded/tests"
copy_tree "${INSTALLED}/share/icons" "${OUT}/share/icons"

echo "[package] applications (somente CODE e pet)"
mkdir -p "${OUT}/share/applications"
for item in "${INSTALLED}"/share/applications/*; do
  [ -f "$item" ] || continue
  base="$(basename "$item")"
  case "$base" in coded*|pip-pet.desktop) cp -a "$item" "${OUT}/share/applications/${base}" ;; esac
done

copy_tree "${HOME_DIR}/Projetos/PetDesktop" "${OUT}/pet/PetDesktop"
copy_tree "${HOME_DIR}/.local/share/doc/coded-v1" "${OUT}/docs"

echo "[package] opencode.jsonc do instalado, com identificadores trocados por placeholders"
if [ -f "${CONFIG}/opencode.jsonc" ]; then
  sed -e "s|${HOME_DIR}|__HOME__|g" \
      -e 's/"room_id"[[:space:]]*:[[:space:]]*"[^"]*"/"room_id": "__ROOM_ID__"/g' \
      "${CONFIG}/opencode.jsonc" > "${OUT}/config/opencode/opencode.jsonc"
fi

echo "[package] systemd units e autostart do CODE"
mkdir -p "${OUT}/share/systemd"
for unit in "${HOME_DIR}"/.config/systemd/user/coded-*.service; do
  [ -f "$unit" ] && cp -a "$unit" "${OUT}/share/systemd/$(basename "$unit")"
done
if [ -f "${HOME_DIR}/.config/autostart/opencode-autostart.desktop" ]; then
  cp -a "${HOME_DIR}/.config/autostart/opencode-autostart.desktop" \
    "${OUT}/share/applications/opencode-autostart.desktop"
fi

echo "[package] VERSION instalado"
cat "${INSTALLED}/share/coded/VERSION" > "${OUT}/VERSION"

echo "[package] limpeza final de segredos"
find "$OUT" \( \
  -name '.env' -o -name '.env.*' -o -name '*.db' -o -name '*.db-*' -o -name '*.sqlite*' \
  -o -name '.coded-token' -o -name '.coded-auth' \
  -o -name '.coded-dev-license.json' -o -name 'CODE-TOKEN.txt' \
  -o -name '*.pristine-*' -o -name '*.bak-*' -o -name '*.log' \
  -o -name 'memory' -o -name 'pentest' \
  \) -print -exec rm -rf {} + 2>/dev/null || true

echo "[package] concluído em $OUT"
