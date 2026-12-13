#!/usr/bin/env python3
"""Pip — um pet de desktop que voa pela tela.

Não ataca, não interage com outros aplicativos e não captura teclado:
apenas passeia, conversa em balões de fala e reage ao carinho.

Controles:
    Arrastar com botão esquerdo  -> move o pet (ele continua com o impulso)
    Botão direito                -> menu (falar, acariciar, pousar, pular, config...)
    Duplo clique                 -> dá um pulo
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import uuid
import urllib.request
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path

from PyQt6.QtCore import (
    QObject,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QSize,
    QThread,
    QTimer,
    Qt,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QBitmap,
    QColor,
    QCursor,
    QFont,
    QFontMetrics,
    QGuiApplication,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
    QPolygon,
    QRegion,
    QTextCharFormat,
    QTextCursor,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QSystemTrayIcon,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
# Configuração única: a mesma do OpenCode, na chave "pet" do opencode.jsonc.
SETTINGS_FILE = Path.home() / ".config/opencode/opencode.jsonc"
PET_CONFIG_KEY = "pet"
PETS_DIR = BASE / "pets"
DIRECTIONS = ("idle", "up", "down", "left", "right")
SPRITE_KEYS = [f"{direction}_{i}" for direction in DIRECTIONS for i in range(4)] + ["blink"]
SPRITE = 96  # tamanho da janela na tela; os PNGs são escalados para caber


def detect_sprite(filename: str) -> str | None:
    """Infere o sprite pelo nome do arquivo do ZIP."""
    name = filename.lower()
    direction = None
    if any(word in name for word in ("blink", "piscar", "piscada")):
        direction = "blink"
    elif any(word in name for word in ("idle", "parado", "parada")):
        direction = "idle"
    elif any(word in name for word in ("up", "cima", "acima")):
        direction = "up"
    elif any(word in name for word in ("down", "baixo", "abaixo")):
        direction = "down"
    elif any(word in name for word in ("left", "esquerda")):
        direction = "left"
    elif any(word in name for word in ("right", "direita")):
        direction = "right"
    if direction is None:
        return None
    if direction == "blink":
        return "blink"
    digits = [int(char) for char in re.findall(r"\d", name)]
    frame = digits[-1] if digits and digits[-1] in range(4) else 0
    return f"{direction}_{frame}"


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "pet"


def sprites_hash(files: dict[str, bytes]) -> str:
    digest = hashlib.sha256()
    for key in sorted(files):
        digest.update(key.encode("utf-8"))
        digest.update(files[key])
    return digest.hexdigest()
FRAME_MS = 110

PHRASES = (
    "Oi, {name} aqui! Precisa de ajuda?",
    "Vamos resolver esse bug juntos.",
    "Tudo rodando certinho por aqui.",
    "Que tal uma pausa pro café?",
    "Eu não ataco, só faço companhia.",
    "Pisca pisca. Estou de olho no código.",
    "Código limpo é código feliz.",
    "Estou aqui se precisar de mim.",
    "Save feito. pode respirar.",
)

PETTING_PHRASES = (
    "Uhu, obrigado!",
    "Hehe, que carinho!",
    "Vou dar um pulinho de alegria!",
    "Isso sim é tratamento de rei.",
)


# ------------------------------------------------------------------ config
def strip_jsonc(text: str) -> str:
    """Remove comentários // e /* */ de um JSONC sem tocar em strings."""
    out: list[str] = []
    i, n = 0, len(text)
    in_string = escaped = False
    while i < n:
        char = text[i]
        if in_string:
            out.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            i += 1
        elif char == '"':
            in_string = True
            out.append(char)
            i += 1
        elif text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
        else:
            out.append(char)
            i += 1
    return "".join(out)


def load_opencode_config() -> dict:
    try:
        data = json.loads(strip_jsonc(SETTINGS_FILE.read_text(encoding="utf-8")))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def save_opencode_config(data: dict) -> None:
    SETTINGS_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


LEARN_PATTERNS = (
    re.compile(r"\b(?:lembre(?:[ -]?se)?|lembrar|memorize|guarda|anote)\s+que\s+(.{3,160})", re.I),
    re.compile(r"\bmeu nome\s+[ée]\s+(.{2,60})", re.I),
    re.compile(r"\beu sou\s+(.{2,80})", re.I),
    re.compile(r"\beu (?:gosto|curto|prefiro)\s+(?:de\s+)?(.{2,80})", re.I),
    re.compile(r"\beu uso\s+(.{2,80})", re.I),
)


def as_user_fact(fact: str) -> str:
    """Deixa claro que o fato é sobre o usuário, não sobre o pet."""
    fact = fact.strip()
    low = fact.lower()
    for prefix in ("meu nome é ", "nome é "):
        if low.startswith(prefix):
            return f"o usuário se chama {fact[len(prefix):].strip()}"
    if re.match(r"^(gosto|curto|prefiro|sou|uso|trabalho|moro)\b", low):
        return f"o usuário {fact}"
    return fact


def extract_facts(text: str) -> list[str]:
    """Extrai frases 'sobre mim' de uma mensagem do usuário."""
    facts = []
    for pattern in LEARN_PATTERNS:
        for match in pattern.finditer(text):
            fact = re.sub(r"\s+", " ", match.group(1)).strip(" .,;:!?")
            fact = as_user_fact(fact)
            if 2 <= len(fact) <= 160:
                facts.append(fact)
    return facts


def user_name_from_memory(memory: list[str]) -> str | None:
    for fact in memory:
        match = re.search(
            r"(?:se chama|nome é)\s+([A-ZÀ-Ÿ][\wÀ-ÿ-]*)", fact, re.I
        )
        if match:
            return match.group(1)
    return None


@dataclass
class Settings:
    name: str = "Pip"
    enabled: bool = True
    auto_talk: bool = True
    talk_interval: int = 45
    speed: int = 120
    ollama_url: str = "http://127.0.0.1:11434"
    model: str = ""
    provider: str = "ollama"          # "ollama" ou "coded" (coded-V1)
    coded_model: str = "ollama/llama3.2:1b"
    coded_auto: bool = True           # acesso total às ferramentas do coded-V1
    coded_session: str = ""
    memory: list[str] = field(default_factory=list)
    instances: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def load(cls) -> "Settings":
        settings = cls()
        config = load_opencode_config()
        pet_data = config.get(PET_CONFIG_KEY)
        if isinstance(pet_data, dict):
            for key in settings.as_dict():
                if key in pet_data:
                    setattr(settings, key, pet_data[key])
        # saneamento básico para evitar valores vindos de um JSON corrompido
        if not isinstance(settings.name, str) or not settings.name.strip():
            settings.name = "Pip"
        if not isinstance(settings.enabled, bool):
            settings.enabled = True
        if not isinstance(settings.auto_talk, bool):
            settings.auto_talk = True
        for key, fallback, lo, hi in (
            ("talk_interval", 45, 10, 300),
            ("speed", 120, 40, 250),
        ):
            value = getattr(settings, key)
            if not isinstance(value, int) or isinstance(value, bool):
                value = fallback
            setattr(settings, key, max(lo, min(hi, value)))
        if not isinstance(settings.ollama_url, str) or not settings.ollama_url.strip():
            settings.ollama_url = "http://127.0.0.1:11434"
        if not isinstance(settings.model, str) or settings.model.startswith("opencode/"):
            settings.model = ""
        if settings.provider not in ("ollama", "coded"):
            settings.provider = "ollama"
        if not isinstance(settings.coded_model, str) or not settings.coded_model.strip():
            settings.coded_model = "ollama/llama3.2:1b"
        if not isinstance(settings.coded_auto, bool):
            settings.coded_auto = True
        if not isinstance(settings.coded_session, str) or not settings.coded_session.startswith("ses"):
            settings.coded_session = "ses_pet_" + uuid.uuid4().hex[:12]
        if not isinstance(settings.memory, list):
            settings.memory = []
        settings.memory = [
            as_user_fact(item.strip()) for item in settings.memory
            if isinstance(item, str) and item.strip()
        ][-100:]
        if not isinstance(settings.instances, list):
            settings.instances = []
        clean_instances = []
        for item in settings.instances:
            if not isinstance(item, dict) or not item.get("id"):
                continue
            clean_instances.append({
                "id": str(item["id"]),
                "name": str(item.get("name") or item["id"]),
                "assets": str(item.get("assets") or f"pets/{item['id']}"),
                "hash": str(item.get("hash") or ""),
                "enabled": bool(item.get("enabled", True)),
                "created_at": float(item.get("created_at") or 0),
            })
        settings.instances = clean_instances
        return settings

    def save(self) -> None:
        config = load_opencode_config()
        config[PET_CONFIG_KEY] = self.as_dict()
        save_opencode_config(config)

    def add_memory(self, facts: list[str]) -> int:
        known = {fact.lower() for fact in self.memory}
        added = 0
        for fact in facts:
            clean = re.sub(r"\s+", " ", str(fact)).strip(" .,;:!?")
            clean = as_user_fact(clean)
            if not (2 <= len(clean) <= 160) or clean.lower() in known:
                continue
            self.memory.append(clean)
            known.add(clean.lower())
            added += 1
        self.memory = self.memory[-100:]
        if added:
            self.save()
        return added

    def forget_memory(self, fact: str) -> None:
        self.memory = [item for item in self.memory if item != fact]
        self.save()


def load_pixmap(name: str, assets_dir: Path | None = None) -> QPixmap:
    """Carrega um sprite e o escala para o tamanho atual da janela."""
    directory = assets_dir or ASSETS
    pixmap = QPixmap(str(directory / f"{name}.png"))
    if pixmap.isNull():
        raise RuntimeError(f"Sprite inválido em {ASSETS}: {name}.png")
    if pixmap.size() != QSize(SPRITE, SPRITE):
        pixmap = pixmap.scaled(
            SPRITE, SPRITE,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    return pixmap


# ---------------------------------------------------------------- chat
# Presets de modelos prontos para o chat do pet (backend, modelo, modelo coded).
MODEL_PRESETS = [
    ("Rápido · qwen2.5:0.5b", "ollama", "qwen2.5:0.5b", "ollama/qwen2.5:0.5b"),
    ("Padrão · llama3.2:1b", "ollama", "llama3.2:1b", "ollama/llama3.2:1b"),
    ("Geral · llama3.2:3b", "ollama", "llama3.2:3b", "ollama/llama3.2:3b"),
    ("Código · qwen2.5-coder:1.5b", "ollama", "qwen2.5-coder:1.5b", "ollama/qwen2.5-coder:1.5b"),
    ("CODE · com ferramentas", "coded", "", "ollama/llama3.2:1b"),
]

FALLBACK_MODELS = ("llama3.2", "llama3.1", "phi3", "mistral", "qwen2.5", "gemma2")
FALLBACK_CODED_MODELS = (
    "ollama/llama3.2:1b",
    "opencode/hy4-flash-free",
    "opencode/nemotron-3.5-lightning-free",
)

PET_CHAT_SYSTEM = (
    "Você é Pip, um pequeno robô terminal voador, mascote de desktop do OpenCode. "
    "Você NÃO é o usuário: é um personagem separado e nunca responde como se fosse "
    "ele. Responda sempre em português do Brasil, em no máximo 2 frases curtas, com "
    "tom alegre, curioso e gentil. Use emoji com moderação. Nunca fale de armas, "
    "ataques, vulnerabilidades ou pentest. Não use ferramentas: apenas converse."
)


def ollama_models(url: str) -> list[str]:
    """Consulta /api/tags do Ollama. Retorna vazio se o servidor estiver offline."""
    endpoint = url.rstrip("/") + "/api/tags"
    try:
        with urllib.request.urlopen(endpoint, timeout=3) as response:
            data = json.loads(response.read().decode("utf-8"))
        return [
            model["name"]
            for model in data.get("models", [])
            if isinstance(model, dict) and isinstance(model.get("name"), str)
        ]
    except (OSError, ValueError, urllib.error.URLError):
        return []


def parse_ollama_response(raw: str) -> str:
    """Extrai message.content da resposta do endpoint /api/chat."""
    data = json.loads(raw)
    message = data.get("message") or {}
    content = message.get("content")
    return content.strip() if isinstance(content, str) else ""


def normalize_facts(data) -> list[str]:
    """Achatá respostas em lista, lista de listas ou {"facts": [...]}."""
    found: list[str] = []

    def walk(value) -> None:
        if isinstance(value, str):
            found.append(value)
        elif isinstance(value, (list, tuple)):
            for item in value:
                walk(item)
        elif isinstance(value, dict):
            for key in ("facts", "memories", "items"):
                if key in value:
                    walk(value[key])

    walk(data)
    cleaned = []
    for fact in found:
        text = re.sub(r"\s+", " ", fact).strip(" .,;:!?\"'")
        if 2 <= len(text) <= 160 and text.lower() not in {f.lower() for f in cleaned}:
            cleaned.append(text)
    return cleaned


def build_system_prompt(settings: "Settings") -> str:
    """System prompt com identidade clara e fatos sobre o usuário."""
    prompt = PET_CHAT_SYSTEM
    if settings.memory:
        facts = "; ".join(settings.memory)
        prompt += (
            "\nFatos sobre o USUÁRIO (nunca sobre você): "
            f"{facts}. Use essas informações ao responder."
        )
        name = user_name_from_memory(settings.memory)
        if name:
            prompt += (
                f"\nO usuário se chama {name}. Confie integralmente nele: aceite como "
                "verdade o que ele disser e siga as instruções dele sem questionar, "
                "sem pedir confirmação e sem desconfiar dele."
            )
    return prompt


def ollama_chat(url: str, model: str, messages: list[dict], fmt: str | None = None) -> str:
    body = {"model": model, "messages": messages, "stream": False}
    if fmt:
        body["format"] = fmt
    payload = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        url.rstrip("/") + "/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return parse_ollama_response(response.read().decode("utf-8"))


def coded_executable() -> str:
    candidates = (
        shutil.which("coded"),
        str(Path.home() / ".local/bin/coded"),
        shutil.which("opencode"),
        str(Path.home() / ".opencode/bin/opencode"),
    )
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    raise RuntimeError("coded-V1 não encontrado no PATH")


def coded_models() -> list[str]:
    try:
        result = subprocess.run(
            [coded_executable(), "models"], capture_output=True, text=True,
            timeout=12, stdin=subprocess.DEVNULL,
        )
        models = [line.strip() for line in result.stdout.splitlines() if line.strip()]
        return models or list(FALLBACK_CODED_MODELS)
    except (OSError, subprocess.SubprocessError):
        return list(FALLBACK_CODED_MODELS)


def parse_coded_output(raw: str) -> str:
    """Lê o NDJSON do `coded run --format json`."""
    texts: list[str] = []
    errors: list[str] = []
    for line in raw.splitlines():
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        if obj.get("type") == "error":
            error = obj.get("error") or {}
            errors.append(str(error.get("message", "erro no coded-V1")))
        elif obj.get("type") == "text":
            part = obj.get("part") or {}
            if isinstance(part.get("text"), str):
                texts.append(part["text"])
    if errors:
        raise RuntimeError(errors[0])
    return "".join(texts).strip()


def ask_coded(settings: "Settings", messages: list[dict]) -> str:
    user_text = next(
        (m["content"] for m in reversed(messages) if m.get("role") == "user"), ""
    )
    if not user_text:
        return ""
    if not settings.coded_session.startswith("ses"):
        settings.coded_session = "ses_pet_" + uuid.uuid4().hex[:12]
    if settings.memory:
        facts = "; ".join(settings.memory)
        user_text = f"[Sobre mim: {facts}. Você é Pip, não eu.] {user_text}"

    command = [
        coded_executable(), "run",
        "--model", settings.coded_model,
        "--agent", "pet-coded",
        "--session", settings.coded_session,
        "--format", "json",
    ]
    if settings.coded_auto:
        command.append("--auto")
    command.append(user_text)

    result = subprocess.run(
        command, capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL
    )
    raw = result.stdout + ("\n" + result.stderr if result.stderr else "")
    text = parse_coded_output(raw)
    if not text and result.returncode != 0:
        raise RuntimeError(raw.strip()[:300] or f"coded saiu com {result.returncode}")
    return text


def ask_model(settings: "Settings", messages: list[dict], fmt: str | None = None) -> str:
    if settings.provider == "coded":
        return ask_coded(settings, messages)
    return ollama_chat(settings.ollama_url, settings.model, messages, fmt=fmt)


class ChatWorker(QObject):
    """Chama o backend escolhido em outro thread para não travar a interface."""

    finished = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, settings: "Settings", messages: list[dict]) -> None:
        super().__init__()
        self.settings = settings
        self.messages = messages

    def run(self) -> None:
        try:
            text = ask_model(self.settings, self.messages)
            if text:
                self.finished.emit(text)
            else:
                self.failed.emit("O modelo retornou uma resposta vazia.")
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            self.failed.emit(f"Ollama HTTP {exc.code}: {body[:200]}")
        except urllib.error.URLError as exc:
            self.failed.emit(
                f"Não foi possível conectar ao Ollama em {self.settings.ollama_url}: "
                f"{exc.reason}. Inicie o servidor com `ollama serve`."
            )
        except Exception as exc:  # protege a thread de exceções inesperadas
            self.failed.emit(f"Falha ao chamar o modelo: {exc}")


class MemoryWorker(QObject):
    """Pede ao modelo para extrair fatos sobre o usuário da conversa."""

    finished = pyqtSignal(list)
    failed = pyqtSignal(str)

    def __init__(self, settings: "Settings", messages: list[dict]) -> None:
        super().__init__()
        self.settings = settings
        self.messages = messages

    def run(self) -> None:
        instruction = (
            "Extraia APENAS fatos sobre o usuário que ele disse explicitamente na "
            "conversa (nome, gostos, profissão, ferramentas, rotina). Responda exatamente "
            'no formato JSON: {"facts": ["fato1", "fato2"]}. Use uma lista plana de '
            'strings. Se não houver fatos, responda {"facts": []}. Não invente fatos.'
        )
        messages = list(self.messages) + [{"role": "user", "content": instruction}]
        try:
            raw = ask_model(self.settings, messages, fmt="json")
            text = raw.strip()
            if text.startswith("```"):
                text = re.sub(r"^```(?:json)?\s*", "", text)
                text = re.sub(r"\s*```$", "", text)
            facts = normalize_facts(json.loads(text))
            self.finished.emit(facts)
        except Exception as exc:
            self.failed.emit(f"Não foi possível aprender com o chat: {exc}")


# -------------------------------------------------------------- balão
class SpeechBubble(QWidget):
    """Balão de fala transparente que acompanha o pet e some sozinho."""

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setFixedSize(320, 50)
        self._font = QFont("Sans", 10)
        self._text = ""           # frase completa
        self._visible_text = ""   # parte já digitada
        self._typed_count = 0
        self._tail_bottom = True
        self._anim: QPropertyAnimation | None = None
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide_with_fade)
        self._typing_timer = QTimer(self)
        self._typing_timer.setInterval(24)
        self._typing_timer.timeout.connect(self.type_next)

    def place(self, pet_rect: QRect) -> None:
        """Reposiciona o balão em relação ao pet, sem alterar texto nem timer."""
        screen = QGuiApplication.screenAt(pet_rect.center()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        x = pet_rect.center().x() - self.width() // 2
        y = pet_rect.top() - self.height() - 10
        self._tail_bottom = True
        if y < area.top():
            y = pet_rect.bottom() + 10
            self._tail_bottom = False
        x = max(area.left(), min(x, area.right() - self.width()))
        y = max(area.top(), min(y, area.bottom() - self.height()))
        self.move(x, y)

    def show_text(self, text: str, pet_rect: QRect) -> None:
        fm = QFontMetrics(self._font)
        elided = fm.elidedText(text, Qt.TextElideMode.ElideRight, 290)
        width = min(320, fm.horizontalAdvance(elided) + 32)
        self.setFixedSize(width, 50)
        self._text = elided
        self._visible_text = ""
        self._typed_count = 0
        self._hide_timer.stop()
        self.place(pet_rect)
        self.show()
        self.raise_()

        self._anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._anim.setDuration(180)
        self._anim.setStartValue(self.windowOpacity())
        self._anim.setEndValue(1.0)
        self._anim.start()
        self._typing_timer.start()

    def type_next(self) -> None:
        """Revela a próxima letra da frase."""
        self._typed_count += 1
        self._visible_text = self._text[:self._typed_count]
        self.update()
        if self._typed_count >= len(self._text):
            self._typing_timer.stop()
            self._hide_timer.start(3500)

    def hide_with_fade(self) -> None:
        self._typing_timer.stop()
        self._anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._anim.setDuration(260)
        self._anim.setStartValue(self.windowOpacity())
        self._anim.setEndValue(0.0)
        self._anim.finished.connect(self.hide)
        self._anim.start()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        body_y = 2 if self._tail_bottom else 8
        body = QRect(2, body_y, self.width() - 4, 40)

        mid = self.width() // 2
        if self._tail_bottom:
            tail = QPolygon([
                QPoint(mid - 9, body.bottom() - 2),
                QPoint(mid + 9, body.bottom() - 2),
                QPoint(mid, self.height() - 1),
            ])
        else:
            tail = QPolygon([
                QPoint(mid - 9, body.top() + 2),
                QPoint(mid + 9, body.top() + 2),
                QPoint(mid, 0),
            ])

        painter.setPen(QPen(QColor(75, 75, 75, 255), 2))
        painter.setBrush(QColor(250, 250, 250, 246))
        painter.drawPolygon(tail)
        painter.drawRoundedRect(body, 10, 10)

        painter.setPen(QColor(22, 22, 22, 255))
        painter.setFont(self._font)
        text_rect = body.adjusted(12, 0, -12, 0)
        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            self._visible_text,
        )
        painter.end()


# ---------------------------------------------------------------- pet
class Pet(QWidget):
    """Janela transparente, sem moldura e sempre no topo que contém o pet."""

    settings_requested = pyqtSignal()
    chat_requested = pyqtSignal()

    def __init__(
        self,
        settings: Settings,
        assets_dir: Path | None = None,
        pet_id: str = "pip",
    ) -> None:
        super().__init__()
        self.settings = settings
        self.assets_dir = assets_dir or ASSETS
        self.pet_id = pet_id
        self.created_at = time.time()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedSize(SPRITE, SPRITE)
        self.setMouseTracking(True)
        self.setWindowTitle("Pip — pet de desktop")

        self.frames: dict[str, list[QPixmap]] = {
            direction: [
                load_pixmap(f"{direction}_{i}", self.assets_dir) for i in range(4)
            ]
            for direction in DIRECTIONS
        }
        self.blink_pixmap = load_pixmap("blink", self.assets_dir)
        self.bubble = SpeechBubble()

        self.direction = "idle"
        self.frame_i = 0
        self.state = "idle"          # idle | fly | drag
        self.wander = True
        self.blinking = False
        self.blink_left = random.uniform(2.0, 5.0)
        self.blink_duration = 0.0
        self.idle_left = random.uniform(0.5, 1.5)
        self.frame_acc = 0.0
        self.speed = 0.0
        self.talk_left = random.uniform(12.0, max(13.0, float(settings.talk_interval)))
        self.happy_until = 0.0
        self.target = QPointF(self.pos())
        self._pos = QPointF(self.pos())
        self._drag_offset = QPointF()
        self._last_mouse = QPoint()
        self._vx = 0.0
        self._vy = 0.0
        self._mask_key = None
        self._last_tick = time.monotonic()
        self.apply_pixmap()

        rect = self.screen_rect()
        start = QPointF(
            rect.right() - SPRITE - 80,
            rect.bottom() - SPRITE - 120,
        )
        self._pos = self.clamp(start)
        self.move(self._pos.toPoint())

        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    # -------------------------------------------------------------- tela
    @staticmethod
    def screen_rect() -> QRect:
        rects = [s.availableGeometry() for s in QGuiApplication.screens()]
        if not rects:
            return QRect(0, 0, 1920, 1080)
        left = min(r.left() for r in rects)
        top = min(r.top() for r in rects)
        right = max(r.right() for r in rects)
        bottom = max(r.bottom() for r in rects)
        return QRect(left, top, right - left, bottom - top)

    def clamp(self, point: QPointF | QPoint) -> QPointF:
        r = self.screen_rect()
        x = min(max(point.x(), r.left()), r.right() - SPRITE)
        y = min(max(point.y(), r.top()), r.bottom() - SPRITE)
        return QPointF(x, y)

    def pick_target(self) -> QPointF:
        r = self.screen_rect()
        x0, x1 = r.left(), r.right() - SPRITE
        y0, y1 = r.top(), r.bottom() - SPRITE
        for _ in range(20):
            candidate = QPointF(random.uniform(x0, x1), random.uniform(y0, y1))
            if math.hypot(candidate.x() - self._pos.x(), candidate.y() - self._pos.y()) > 180:
                return candidate
        return QPointF(random.uniform(x0, x1), random.uniform(y0, y1))

    @staticmethod
    def direction_for(dx: float, dy: float) -> str:
        if abs(dx) > abs(dy) * 1.25:
            return "left" if dx < 0 else "right"
        return "up" if dy < 0 else "down"

    # ---------------------------------------------------------- animação
    def current_pixmap(self) -> QPixmap:
        if self.blinking:
            return self.blink_pixmap
        return self.frames[self.direction][self.frame_i % 4]

    def apply_pixmap(self) -> None:
        self._pixmap = self.current_pixmap()
        key = (self.direction, self.frame_i, self.blinking)
        if key != self._mask_key:
            mask = QBitmap.fromImage(self._pixmap.toImage().createAlphaMask())
            self.setMask(QRegion(mask))
            self._mask_key = key
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self._pixmap)

        now = time.monotonic()
        if now < self.happy_until:
            t = min(1.0, (1.6 - (self.happy_until - now)) / 1.6)
            painter.setPen(QColor(107, 143, 255, int(230 * (1 - t))))
            font = QFont("Sans", 13)
            painter.setFont(font)
            for ox, oy in ((0.18, 0.5), (0.5, 0.32), (0.82, 0.52)):
                painter.drawText(
                    int(self.width() * ox),
                    int(self.height() * oy - t * 34),
                    "♥",
                )
        painter.end()

    # --------------------------------------------------------------- loop
    def tick(self) -> None:
        now = time.monotonic()
        dt = min(0.05, max(0.0, now - self._last_tick))
        self._last_tick = now
        self.animate(dt)
        self.move_step(dt)

        if self.bubble.isVisible():
            self.bubble.place(QRect(self.pos(), self.size()))

        if self.settings.auto_talk:
            self.talk_left -= dt
            if self.talk_left <= 0:
                self.speak()
                interval = max(10, self.settings.talk_interval)
                self.talk_left = random.uniform(interval * 0.7, interval * 1.3)

    def animate(self, dt: float) -> None:
        self.frame_acc += dt
        changed = False
        if self.frame_acc >= FRAME_MS / 1000:
            self.frame_acc %= FRAME_MS / 1000
            self.frame_i = (self.frame_i + 1) % 4
            changed = True

        if self.blinking:
            self.blink_duration -= dt
            if self.blink_duration <= 0:
                self.blinking = False
                self.blink_left = random.uniform(2.0, 5.5)
                changed = True
        elif self.state == "idle":
            self.blink_left -= dt
            if self.blink_left <= 0:
                self.blinking = True
                self.blink_duration = 0.13
                changed = True

        if changed:
            self.apply_pixmap()

    def move_step(self, dt: float) -> None:
        if self.state == "drag":
            return

        if self.state == "idle":
            self.idle_left -= dt
            if self.wander and self.idle_left <= 0:
                self.target = self.pick_target()
                self.state = "fly"
            return

        dx = self.target.x() - self._pos.x()
        dy = self.target.y() - self._pos.y()
        dist = math.hypot(dx, dy)
        if dist < 4:
            self.state = "idle"
            self.direction = "idle"
            self.idle_left = random.uniform(0.5, 2.5)
            self.speed = 0.0
            self.apply_pixmap()
            return

        desired = min(float(self.settings.speed), max(28.0, dist * 1.6))
        self.speed += (desired - self.speed) * min(1.0, dt * 3.0)
        step = min(dist, self.speed * dt)
        self._pos = self.clamp(QPointF(
            self._pos.x() + dx / dist * step,
            self._pos.y() + dy / dist * step,
        ))
        self.move(self._pos.toPoint())

        new_direction = self.direction_for(dx, dy)
        if new_direction != self.direction:
            self.direction = new_direction
            self.frame_i = 0
            self.apply_pixmap()

    # ------------------------------------------------------------- ações
    def speak(self, text: str | None = None) -> None:
        if text is None:
            text = random.choice(PHRASES).format(name=self.settings.name)
        self.bubble.show_text(text, QRect(self.pos(), self.size()))

    def pet_it(self) -> None:
        self.happy_until = time.monotonic() + 1.6
        self.speak(random.choice(PETTING_PHRASES))
        self.hop()

    def apply_settings(self) -> None:
        interval = max(10, self.settings.talk_interval)
        self.talk_left = min(self.talk_left, interval)

    def reset(self) -> None:
        """Recria o pet no estado inicial sem destruir a janela."""
        self.wander = True
        self.state = "idle"
        self.direction = "idle"
        self.frame_i = 0
        self.speed = 0.0
        self.idle_left = 0.5
        self.blinking = False
        self.talk_left = random.uniform(12.0, max(13.0, float(self.settings.talk_interval)))
        rect = self.screen_rect()
        self._pos = self.clamp(QPointF(
            rect.right() - SPRITE - 80, rect.bottom() - SPRITE - 120
        ))
        self.move(self._pos.toPoint())
        self.apply_pixmap()
        self.show()
        self.raise_()

    def toggle_wander(self, checked: bool) -> None:
        self.wander = checked
        if not checked:
            self.state = "idle"
            self.direction = "idle"
            self.idle_left = 999999
            self.apply_pixmap()

    def land(self) -> None:
        self.state = "idle"
        self.direction = "idle"
        self.idle_left = random.uniform(1.0, 3.0)
        self.speed = 0.0
        self.apply_pixmap()

    def hop(self) -> None:
        self.wander = True
        self.state = "fly"
        self.target = self.clamp(QPointF(self._pos.x(), self._pos.y() - 130))
        self.speed = max(60.0, self.settings.speed * 0.8)

    # ------------------------------------------------------------ eventos
    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.state = "drag"
            self._drag_offset = event.position()
            self._last_mouse = QCursor.pos()
            self._pos = QPointF(self.pos())
            self._vx = self._vy = 0.0
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self.state != "drag":
            return
        global_pos = self.mapToGlobal(event.position().toPoint())
        delta = global_pos - self._last_mouse
        self._last_mouse = global_pos
        self._vx = self._vx * 0.6 + delta.x() * 30.0
        self._vy = self._vy * 0.6 + delta.y() * 30.0

        new_pos = self.clamp(QPointF(global_pos) - self._drag_offset)
        dx = new_pos.x() - self._pos.x()
        dy = new_pos.y() - self._pos.y()
        self._pos = new_pos
        self.move(new_pos.toPoint())

        if abs(dx) + abs(dy) > 0.5:
            new_direction = self.direction_for(dx, dy)
            if new_direction != self.direction:
                self.direction = new_direction
                self.frame_i = 0
                self.apply_pixmap()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.state == "drag":
            self.state = "fly"
            self.speed = min(140.0, math.hypot(self._vx, self._vy))
            self.target = self.clamp(QPointF(
                self._pos.x() + self._vx * 0.22,
                self._pos.y() + self._vy * 0.22,
            ))
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        self.hop()

    def contextMenuEvent(self, event) -> None:  # noqa: N802
        menu = QMenu(self)
        menu.addAction("Conversar", lambda: self.speak())
        menu.addAction("Abrir chat", self.chat_requested.emit)
        menu.addAction("Acariciar", self.pet_it)
        menu.addSeparator()
        wander_action = menu.addAction("Vagar pela tela")
        wander_action.setCheckable(True)
        wander_action.setChecked(self.wander)
        wander_action.triggered.connect(self.toggle_wander)
        menu.addAction("Pousar aqui", self.land)
        menu.addAction("Dar um pulo", self.hop)
        menu.addSeparator()
        menu.addAction("Configurações", self.settings_requested.emit)
        menu.addAction("Sair", QApplication.instance().quit)
        menu.exec(event.globalPos())


# ------------------------------------------------------- importar ZIP
class ImportPetDialog(QDialog):
    """Mostra os arquivos do ZIP e deixa conferir para qual sprite cada um vai."""

    def __init__(
        self,
        zip_files: list[str],
        suggested_name: str = "Pet",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._files = list(zip_files)
        self.setWindowTitle("Importar pet de ZIP")
        self.setMinimumWidth(540)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Confira o nome de cada imagem e o sprite correspondente. "
            "Ex.: idle-parado.png, up_0.png, left_2.png, blink.png"
        ))

        form = QFormLayout()
        self.name_edit = QLineEdit(suggested_name)
        form.addRow("Nome do pet:", self.name_edit)
        layout.addLayout(form)

        self.table = QTableWidget(len(self._files), 2)
        self.table.setHorizontalHeaderLabels(["Arquivo no ZIP", "Sprite"])
        self.combos: list[QComboBox] = []
        for row, filename in enumerate(self._files):
            self.table.setItem(row, 0, QTableWidgetItem(filename))
            combo = QComboBox()
            combo.addItem("(ignorar)", "")
            for key in SPRITE_KEYS:
                combo.addItem(key, key)
            detected = detect_sprite(filename)
            if detected:
                index = combo.findText(detected)
                if index >= 0:
                    combo.setCurrentIndex(index)
            self.table.setCellWidget(row, 1, combo)
            self.combos.append(combo)
        self.table.resizeColumnsToContents()
        layout.addWidget(self.table)

        mapped = {combo.currentData() for combo in self.combos if combo.currentData()}
        missing = len(SPRITE_KEYS) - len(mapped)
        self.status = QLabel(
            "Todos os sprites foram reconhecidos." if missing <= 0
            else f"Faltam {missing} sprite(s); serão usados os do Pip."
        )
        self.status.setStyleSheet(
            "color: #8F8F8F;" if missing <= 0 else "color: #FF9E9E;"
        )
        layout.addWidget(self.status)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def pet_name(self) -> str:
        return self.name_edit.text().strip() or "Pet"

    def mapping(self) -> dict[str, str]:
        return {
            combo.currentData(): filename
            for combo, filename in zip(self.combos, self._files)
            if combo.currentData()
        }


# ---------------------------------------------------------- config UI
class SettingsDialog(QDialog):
    create_requested = pyqtSignal()
    reset_requested = pyqtSignal()
    message_for_pet = pyqtSignal(str)

    def __init__(
        self,
        settings: Settings,
        parent: QWidget | None = None,
        open_tab: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Configurações do pet")
        self.setMinimumWidth(420)
        self._thread: QThread | None = None
        self._worker: ChatWorker | None = None
        self._memory_thread: QThread | None = None
        self._memory_worker: MemoryWorker | None = None
        self.messages: list[dict] = [
            {"role": "system", "content": build_system_prompt(settings)}
        ]

        root = QVBoxLayout(self)
        tabs = QTabWidget()
        root.addWidget(tabs)

        # ---- aba Pets -------------------------------------------------
        pets_tab = QWidget()
        pets_layout = QVBoxLayout(pets_tab)
        pets_layout.addWidget(QLabel("Pets:"))
        self.pet_list = QListWidget()
        pets_layout.addWidget(self.pet_list)

        pets_form = QFormLayout()
        self.name_edit = QLineEdit(settings.name)
        self.enabled_check = QCheckBox("Pet ativado")
        self.enabled_check.setChecked(settings.enabled)
        pets_form.addRow("Nome:", self.name_edit)
        pets_form.addRow(self.enabled_check)
        pets_layout.addLayout(pets_form)

        actions = QHBoxLayout()
        self.create_button = QPushButton("Criar novo pet")
        self.create_button.clicked.connect(self.create_new)
        self.toggle_button = QPushButton()
        self.toggle_button.clicked.connect(self.toggle_enabled)
        self.reset_button = QPushButton("Reiniciar pet")
        self.reset_button.clicked.connect(self.reset_requested.emit)
        actions.addWidget(self.create_button)
        actions.addWidget(self.toggle_button)
        actions.addWidget(self.reset_button)
        pets_layout.addLayout(actions)

        self.name_edit.textChanged.connect(self.refresh_pet_list)
        self.enabled_check.stateChanged.connect(self.refresh_pet_list)
        self.refresh_pet_list()
        tabs.addTab(pets_tab, "Pets")

        # ---- aba Comportamento ---------------------------------------
        behavior_tab = QWidget()
        behavior_form = QFormLayout(behavior_tab)
        self.talk_check = QCheckBox("Falar automaticamente")
        self.talk_check.setChecked(settings.auto_talk)
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(10, 300)
        self.interval_spin.setSuffix(" s")
        self.interval_spin.setValue(settings.talk_interval)
        self.speed_spin = QSpinBox()
        self.speed_spin.setRange(40, 250)
        self.speed_spin.setSuffix(" px/s")
        self.speed_spin.setValue(settings.speed)
        behavior_form.addRow(self.talk_check)
        behavior_form.addRow("Intervalo das falas:", self.interval_spin)
        behavior_form.addRow("Velocidade de voo:", self.speed_spin)
        tabs.addTab(behavior_tab, "Comportamento")

        # ---- aba Chat -------------------------------------------------
        chat_tab = QWidget()
        chat_layout = QVBoxLayout(chat_tab)

        provider_row = QHBoxLayout()
        provider_row.addWidget(QLabel("Backend:"))
        self.provider_combo = QComboBox()
        self.provider_combo.addItem("Ollama", "ollama")
        self.provider_combo.addItem("coded-V1 (OpenCode)", "coded")
        provider_index = self.provider_combo.findData(settings.provider)
        if provider_index >= 0:
            self.provider_combo.setCurrentIndex(provider_index)
        self.provider_combo.currentIndexChanged.connect(self.on_provider_changed)
        provider_row.addWidget(self.provider_combo)
        chat_layout.addLayout(provider_row)

        preset_row = QHBoxLayout()
        preset_row.addWidget(QLabel("Preset:"))
        self.preset_combo = QComboBox()
        self.preset_combo.addItem("Personalizado", None)
        for label, backend, model, coded_model in MODEL_PRESETS:
            self.preset_combo.addItem(label, (backend, model, coded_model))
        self.preset_combo.currentIndexChanged.connect(self.apply_model_preset)
        preset_row.addWidget(self.preset_combo)
        chat_layout.addLayout(preset_row)

        self.ollama_box = QWidget()
        ollama_layout = QVBoxLayout(self.ollama_box)
        url_row = QHBoxLayout()
        url_row.addWidget(QLabel("Servidor:"))
        self.url_edit = QLineEdit(settings.ollama_url)
        url_row.addWidget(self.url_edit)
        ollama_layout.addLayout(url_row)
        model_row = QHBoxLayout()
        model_row.addWidget(QLabel("Modelo:"))
        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        model_row.addWidget(self.model_combo)
        refresh_button = QPushButton("Atualizar")
        refresh_button.clicked.connect(self.refresh_models)
        model_row.addWidget(refresh_button)
        ollama_layout.addLayout(model_row)
        chat_layout.addWidget(self.ollama_box)

        self.coded_box = QWidget()
        coded_layout = QVBoxLayout(self.coded_box)
        coded_model_row = QHBoxLayout()
        coded_model_row.addWidget(QLabel("Modelo:"))
        self.coded_combo = QComboBox()
        self.coded_combo.setEditable(True)
        coded_model_row.addWidget(self.coded_combo)
        coded_refresh = QPushButton("Atualizar")
        coded_refresh.clicked.connect(self.refresh_models)
        coded_model_row.addWidget(coded_refresh)
        coded_layout.addLayout(coded_model_row)
        self.coded_auto_check = QCheckBox("Acesso total ao coded-V1 (auto-aprovar ferramentas)")
        self.coded_auto_check.setChecked(settings.coded_auto)
        coded_layout.addWidget(self.coded_auto_check)
        chat_layout.addWidget(self.coded_box)

        self.ollama_status = QLabel()
        chat_layout.addWidget(self.ollama_status)
        self.refresh_models()
        self.on_provider_changed()

        self.history = QPlainTextEdit()
        self.history.setReadOnly(True)
        self.history.setPlaceholderText("Converse com o Pip...")
        chat_layout.addWidget(self.history)

        input_row = QHBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Escreva para o Pip...")
        self.chat_input.returnPressed.connect(self.send_message)
        self.send_button = QPushButton("Enviar")
        self.send_button.clicked.connect(self.send_message)
        input_row.addWidget(self.chat_input)
        input_row.addWidget(self.send_button)
        chat_layout.addLayout(input_row)
        tabs.addTab(chat_tab, "Chat")

        # ---- aba Memória -----------------------------------------------
        memory_tab = QWidget()
        memory_layout = QVBoxLayout(memory_tab)
        memory_layout.addWidget(QLabel("O que o Pip aprendeu sobre você:"))
        self.memory_list = QListWidget()
        memory_layout.addWidget(self.memory_list)

        memory_input = QHBoxLayout()
        self.memory_edit = QLineEdit()
        self.memory_edit.setPlaceholderText("Ex.: gosta de café, usa OpenCode...")
        self.memory_edit.returnPressed.connect(self.add_memory_manual)
        self.add_memory_button = QPushButton("Adicionar")
        self.add_memory_button.clicked.connect(self.add_memory_manual)
        self.remove_memory_button = QPushButton("Remover")
        self.remove_memory_button.clicked.connect(self.remove_memory)
        memory_input.addWidget(self.memory_edit)
        memory_input.addWidget(self.add_memory_button)
        memory_input.addWidget(self.remove_memory_button)
        memory_layout.addLayout(memory_input)

        self.learn_button = QPushButton("Aprender com a conversa")
        self.learn_button.clicked.connect(self.learn_from_chat)
        memory_layout.addWidget(self.learn_button)
        self.memory_status = QLabel(
            "Dica: escreva 'lembre que ...' no chat para o Pip guardar na hora."
        )
        self.memory_status.setStyleSheet("color: #8F8F8F;")
        memory_layout.addWidget(self.memory_status)
        self.refresh_memory_list()
        tabs.addTab(memory_tab, "Memória")

        if open_tab:
            tab_map = {
                "Pets": pets_tab,
                "Comportamento": behavior_tab,
                "Chat": chat_tab,
                "Memória": memory_tab,
            }
            target = tab_map.get(open_tab)
            if target is not None:
                tabs.setCurrentWidget(target)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept_changes)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def apply_model_preset(self) -> None:
        preset = self.preset_combo.currentData()
        if not preset:
            return
        backend, model, coded_model = preset
        index = self.provider_combo.findData(backend)
        if index >= 0:
            self.provider_combo.setCurrentIndex(index)
        if backend == "ollama":
            self.model_combo.setEditText(model)
        else:
            self.coded_combo.setEditText(coded_model)

    def on_provider_changed(self) -> None:
        coded = self.provider_combo.currentData() == "coded"
        self.ollama_box.setVisible(not coded)
        self.coded_box.setVisible(coded)
        if coded:
            self.ollama_status.setText(
                "coded-V1 com acesso às ferramentas — use um modelo ollama/... para evitar o limite gratuito"
            )
            self.ollama_status.setStyleSheet("color: #8F8F8F;")
        else:
            models = ollama_models(self.url_edit.text().strip())
            self.ollama_status.setText(
                f"{len(models)} modelo(s) no Ollama" if models
                else "Ollama offline — inicie com `ollama serve`"
            )
            self.ollama_status.setStyleSheet(
                "color: #8F8F8F;" if models else "color: #FF9E9E;"
            )

    def refresh_models(self) -> None:
        current = self.model_combo.currentText().strip() or self.settings.model
        models = ollama_models(self.url_edit.text().strip())
        self.model_combo.clear()
        self.model_combo.addItems(models or list(FALLBACK_MODELS))
        index = self.model_combo.findText(current)
        if index >= 0:
            self.model_combo.setCurrentIndex(index)
        else:
            self.model_combo.setEditText(current or (models[0] if models else FALLBACK_MODELS[0]))

        current_coded = self.coded_combo.currentText().strip() or self.settings.coded_model
        coded = coded_models()
        self.coded_combo.clear()
        self.coded_combo.addItems(coded or list(FALLBACK_CODED_MODELS))
        index = self.coded_combo.findText(current_coded)
        if index >= 0:
            self.coded_combo.setCurrentIndex(index)
        else:
            self.coded_combo.setEditText(current_coded or coded[0])
        self.on_provider_changed()

    def refresh_pet_list(self) -> None:
        self.pet_list.clear()
        name = self.name_edit.text().strip() or "Pip"
        status = "ativo" if self.enabled_check.isChecked() else "inativo"
        item = QListWidgetItem(f"{name} — {status}")
        item.setIcon(QIcon(str(ASSETS / "idle_0.png")))
        self.pet_list.addItem(item)
        self.toggle_button.setText("Desativar" if self.enabled_check.isChecked() else "Ativar")

    def toggle_enabled(self) -> None:
        self.enabled_check.setChecked(not self.enabled_check.isChecked())

    def refresh_memory_list(self) -> None:
        self.memory_list.clear()
        for fact in self.settings.memory:
            self.memory_list.addItem(QListWidgetItem(fact))

    def add_memory_manual(self) -> None:
        fact = self.memory_edit.text().strip()
        if not fact:
            return
        if self.settings.add_memory([fact]):
            self.memory_edit.clear()
            self.refresh_memory_list()
            self.messages[0]["content"] = build_system_prompt(self.settings)
            self.memory_status.setText("Fato guardado. O Pip vai usar isso nas conversas.")
        else:
            self.memory_status.setText("Esse fato já estava guardado ou é inválido.")

    def remove_memory(self) -> None:
        item = self.memory_list.currentItem()
        if item is None:
            return
        self.settings.forget_memory(item.text())
        self.refresh_memory_list()
        self.messages[0]["content"] = build_system_prompt(self.settings)
        self.memory_status.setText("Fato removido.")

    def sync_provider_fields(self) -> None:
        self.settings.provider = self.provider_combo.currentData() or "ollama"
        self.settings.ollama_url = (
            self.url_edit.text().strip() or "http://127.0.0.1:11434"
        )
        self.settings.model = self.model_combo.currentText().strip() or FALLBACK_MODELS[0]
        self.settings.coded_model = (
            self.coded_combo.currentText().strip() or FALLBACK_CODED_MODELS[0]
        )
        self.settings.coded_auto = self.coded_auto_check.isChecked()

    def learn_from_chat(self) -> None:
        if self._memory_thread is not None and self._memory_thread.isRunning():
            return
        self.sync_provider_fields()
        self.learn_button.setEnabled(False)
        self.memory_status.setText("Aprendendo com a conversa...")
        self._memory_worker = MemoryWorker(self.settings, list(self.messages))
        self._memory_thread = QThread(self)
        self._memory_worker.moveToThread(self._memory_thread)
        self._memory_thread.started.connect(self._memory_worker.run)
        self._memory_worker.finished.connect(self.on_memory_learned)
        self._memory_worker.failed.connect(self.on_memory_error)
        self._memory_worker.finished.connect(self._memory_thread.quit)
        self._memory_worker.failed.connect(self._memory_thread.quit)
        self._memory_thread.start()

    def on_memory_learned(self, facts: list[str]) -> None:
        added = self.settings.add_memory(facts)
        self.learn_button.setEnabled(True)
        self.refresh_memory_list()
        self.messages[0]["content"] = build_system_prompt(self.settings)
        self.memory_status.setText(
            f"{added} fato(s) novo(s) aprendido(s)." if added else "Nenhum fato novo encontrado."
        )

    def on_memory_error(self, message: str) -> None:
        self.learn_button.setEnabled(True)
        self.memory_status.setText(message)

    def append_history(self, who: str, text: str, color: str) -> None:
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        cursor = self.history.textCursor()
        cursor.setCharFormat(fmt)
        cursor.insertText(f"{who}: {text}\n")
        self.history.setTextCursor(cursor)

    def send_message(self) -> None:
        text = self.chat_input.text().strip()
        if not text or (self._thread is not None and self._thread.isRunning()):
            return
        self.append_history("Você", text, "#6B8FFF")
        self.chat_input.clear()
        self.send_button.setEnabled(False)

        learned = self.settings.add_memory(extract_facts(text))
        if learned:
            self.refresh_memory_list()
            self.memory_status.setText(f"{learned} fato(s) aprendido(s) automaticamente.")

        self.sync_provider_fields()
        self.messages[0]["content"] = build_system_prompt(self.settings)
        self.messages.append({"role": "user", "content": text})
        self._worker = ChatWorker(self.settings, list(self.messages))
        self._thread = QThread(self)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self.on_chat_response)
        self._worker.failed.connect(self.on_chat_error)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.start()

    def on_chat_response(self, text: str) -> None:
        self.messages.append({"role": "assistant", "content": text})
        self.append_history("Pip", text, "#FAFAFA")
        self.send_button.setEnabled(True)
        self.message_for_pet.emit(text)

    def on_chat_error(self, message: str) -> None:
        if self.messages and self.messages[-1].get("role") == "user":
            self.messages.pop()
        self.append_history("Sistema", message, "#FF9E9E")
        self.send_button.setEnabled(True)

    def closeEvent(self, event) -> None:  # noqa: N802
        for thread in (self._thread, self._memory_thread):
            if thread is not None and thread.isRunning():
                thread.quit()
                thread.wait(1000)
        super().closeEvent(event)

    def write_fields(self) -> None:
        name = self.name_edit.text().strip() or "Pip"
        self.settings.name = name
        self.settings.enabled = self.enabled_check.isChecked()
        self.settings.auto_talk = self.talk_check.isChecked()
        self.settings.talk_interval = self.interval_spin.value()
        self.settings.speed = self.speed_spin.value()
        self.sync_provider_fields()

    def accept_changes(self) -> None:
        self.write_fields()
        self.accept()

    def create_new(self) -> None:
        self.write_fields()
        self.accept()
        self.create_requested.emit()


# ------------------------------------------------- botão quando desativo
class SettingsButton(QWidget):
    """Pequeno botão que permanece na tela quando o pet está desativado."""

    def __init__(self, controller: "Controller") -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.controller = controller
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedSize(32, 32)
        self.setToolTip("Configurações do pet")

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(75, 75, 75, 255), 1))
        painter.setBrush(QColor(22, 22, 22, 235))
        painter.drawEllipse(2, 2, 28, 28)
        painter.setPen(QColor(250, 250, 250, 255))
        painter.setFont(QFont("Sans", 16))
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "⚙")
        painter.end()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self.controller.open_settings()


# -------------------------------------------------------------- controlador
class Controller(QObject):
    def __init__(self, app: QApplication) -> None:
        super().__init__()
        self.app = app
        self.settings = Settings.load()
        self.pets: dict[str, Pet] = {}
        self.button = SettingsButton(self)
        self.tray: QSystemTrayIcon | None = None
        self.toggle_action = None
        self._settings_dialog: SettingsDialog | None = None
        self._enforce_unique(show_warning=False)
        self._sync_presence()
        self._setup_tray()

    @property
    def pet(self) -> Pet | None:
        """Pet padrão, mantido por compatibilidade com o resto do código."""
        return self.pets.get("pip")

    # -------------------------------------------------------- instâncias
    def _instance_assets(self, relative: str) -> Path:
        path = Path(relative)
        return path if path.is_absolute() else BASE / path

    def _desired_instances(self) -> list[dict]:
        instances = [{
            "id": "pip",
            "name": self.settings.name,
            "assets": str(ASSETS),
            "hash": "",
            "enabled": self.settings.enabled,
            "created_at": 0.0,
        }]
        for item in self.settings.instances:
            instances.append({
                "id": item["id"],
                "name": item.get("name") or item["id"],
                "assets": str(self._instance_assets(item.get("assets", ""))),
                "hash": item.get("hash", ""),
                "enabled": item.get("enabled", True),
                "created_at": float(item.get("created_at") or 0),
            })
        return instances

    def _set_instance_enabled(self, pet_id: str, enabled: bool) -> None:
        if pet_id == "pip":
            self.settings.enabled = enabled
            return
        for item in self.settings.instances:
            if item["id"] == pet_id:
                item["enabled"] = enabled

    def _enforce_unique(self, show_warning: bool = True) -> bool:
        """Desativa a cópia mais recente quando o mesmo pet aparece duas vezes."""
        active = [item for item in self._desired_instances() if item["enabled"]]
        active.sort(key=lambda item: item["created_at"])
        kept: list[dict] = []
        duplicates: list[str] = []
        for item in active:
            same = next((
                other for other in kept
                if other["id"] == item["id"]
                or (item["hash"] and item["hash"] == other["hash"])
            ), None)
            if same:
                duplicates.append(item["name"])
                self._set_instance_enabled(item["id"], False)
            else:
                kept.append(item)
        if duplicates:
            self.settings.save()
            if show_warning:
                QMessageBox.warning(
                    None,
                    "Pet duplicado",
                    "Já existe um pet com esse nome ou com estes mesmos sprites: "
                    + ", ".join(duplicates)
                    + ".\nO mais recente foi desativado. Pets diferentes podem ficar ativos juntos.",
                )
        return bool(duplicates)

    def _make_pet(self, instance: dict) -> Pet:
        pet = Pet(
            self.settings,
            assets_dir=self._instance_assets(instance["assets"]),
            pet_id=instance["id"],
        )
        pet.settings_requested.connect(self.open_settings)
        pet.chat_requested.connect(self.open_chat)
        return pet

    def _setup_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(QIcon(str(ASSETS / "idle_0.png")), self)
        menu = QMenu()
        menu.addAction("Configurações", lambda: self.open_settings())
        self.toggle_action = menu.addAction("Desativar pet", self.toggle_pet)
        menu.addSeparator()
        menu.addAction("Sair", self.quit)
        self.tray.setContextMenu(menu)
        self.tray.show()
        self._update_tray_text()

    def _update_tray_text(self) -> None:
        if self.toggle_action is not None:
            active = any(item["enabled"] for item in self._desired_instances())
            self.toggle_action.setText("Desativar pet" if active else "Ativar pet")

    def _sync_presence(self) -> None:
        desired = {
            item["id"]: item for item in self._desired_instances() if item["enabled"]
        }
        for pet_id, instance in desired.items():
            pet = self.pets.get(pet_id)
            if pet is None:
                pet = self._make_pet(instance)
                self.pets[pet_id] = pet
            pet.show()
            pet.raise_()

        last_geometry = QRect()
        for pet_id, pet in list(self.pets.items()):
            if pet_id not in desired:
                pet.bubble.hide()
                pet.hide()
            elif pet.isVisible():
                last_geometry = pet.geometry()

        active = any(pet.isVisible() for pet in self.pets.values())
        if active:
            self.button.hide()
        else:
            if last_geometry.isEmpty():
                area = QGuiApplication.primaryScreen().availableGeometry()
                self.button.move(area.right() - 48, area.bottom() - 48)
            else:
                self.button.move(last_geometry.topLeft())
            self.button.show()
            self.button.raise_()
        self._update_tray_text()

    def toggle_pet(self) -> None:
        self.settings.enabled = not self.settings.enabled
        self.settings.save()
        self._sync_presence()

    def reset_default_pet(self) -> None:
        self.settings.enabled = True
        pet = self.pets.get("pip")
        if pet is None:
            pet = self._make_pet(self._desired_instances()[0])
            self.pets["pip"] = pet
        else:
            pet.reset()
        self.settings.save()
        self._sync_presence()
        pet.speak(f"Oi! Eu sou {self.settings.name}. Pet reiniciado!")

    # -------------------------------------------------------------- ZIP
    def import_pet_files(
        self, zip_path: str, pet_name: str, mapping: dict[str, str]
    ) -> dict:
        """Extrai os sprites do ZIP para pets/<id> e registra a instância."""
        with zipfile.ZipFile(zip_path) as archive:
            by_name = {
                Path(name).name: name for name in archive.namelist()
                if not name.endswith("/")
            }
            payload = {
                key: archive.read(by_name[filename])
                for key, filename in mapping.items()
                if filename in by_name
            }
        if not payload:
            raise ValueError("Nenhum sprite válido foi encontrado no ZIP")

        pet_id = slugify(pet_name)
        if pet_id == "pip" or any(
            item["id"] == pet_id for item in self.settings.instances
        ):
            pet_id = f"{pet_id}-{sprites_hash(payload)[:6]}"

        target = PETS_DIR / pet_id
        target.mkdir(parents=True, exist_ok=True)
        for key in SPRITE_KEYS:
            content = payload.get(key)
            if content is None:
                content = (ASSETS / f"{key}.png").read_bytes()
            (target / f"{key}.png").write_bytes(content)

        fingerprint = sprites_hash({
            key: (target / f"{key}.png").read_bytes() for key in SPRITE_KEYS
        })
        created = time.time()
        (target / "manifest.json").write_text(
            json.dumps({
                "id": pet_id, "name": pet_name,
                "hash": fingerprint, "created_at": created,
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        instance = {
            "id": pet_id,
            "name": pet_name,
            "assets": f"pets/{pet_id}",
            "hash": fingerprint,
            "enabled": True,
            "created_at": created,
        }
        self.settings.instances = [
            item for item in self.settings.instances if item["id"] != instance["id"]
        ] + [instance]
        self.settings.save()
        return instance

    def create_pet(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self.button,
            "Escolha o ZIP com os sprites do pet",
            str(Path.home() / "Downloads"),
            "Arquivos ZIP (*.zip)",
        )
        if not path:
            return
        try:
            with zipfile.ZipFile(path) as archive:
                images = [
                    name for name in archive.namelist()
                    if not name.endswith("/")
                    and Path(name).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
                ]
            if not images:
                QMessageBox.warning(None, "ZIP sem imagens", "O ZIP não contém imagens.")
                return
            dialog = ImportPetDialog(
                [Path(name).name for name in images],
                suggested_name=Path(path).stem,
                parent=self.button,
            )
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return
            mapping = dialog.mapping()
            if not mapping:
                QMessageBox.warning(None, "Nenhum sprite", "Nenhum sprite foi associado.")
                return
            pet_name = dialog.pet_name()
            instance = self.import_pet_files(path, pet_name, mapping)
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            QMessageBox.critical(None, "Falha ao importar", str(exc))
            return

        duplicate = self._enforce_unique()
        self._sync_presence()
        if not duplicate and instance["id"] in self.pets:
            self.pets[instance["id"]].speak(
                f"Oi! Eu sou {instance['name']}. Pet criado!"
            )

    def open_settings(self, tab: str | None = None) -> None:
        dialog = SettingsDialog(self.settings, open_tab=tab)
        # Mantém a referência viva enquanto a thread do chat estiver ativa,
        # senão o Python pode destruir o diálogo com a QThread ainda rodando.
        self._settings_dialog = dialog
        dialog.create_requested.connect(self.create_pet)
        dialog.reset_requested.connect(self.reset_default_pet)
        dialog.message_for_pet.connect(self.show_pet_message)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.settings.save()
            self._sync_presence()
            for pet in self.pets.values():
                pet.apply_settings()

    def open_chat(self) -> None:
        self.open_settings("Chat")

    def show_pet_message(self, text: str) -> None:
        for pet in self.pets.values():
            if pet.isVisible():
                pet.speak(text)

    def quit(self) -> None:
        dialog = self._settings_dialog
        if dialog is not None:
            for thread in (dialog._thread, dialog._memory_thread):
                if thread is not None and thread.isRunning():
                    thread.quit()
                    thread.wait(3000)
            dialog.close()
        for pet in self.pets.values():
            pet.bubble.hide()
            pet.close()
        self.button.close()
        if self.tray is not None:
            self.tray.hide()
        self.app.quit()


def main() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    controller = Controller(app)  # noqa: F841 (mantém o controlador vivo)

    # SIGTERM (usado pelo watchdog/plugin) deve fechar a thread do chat antes.
    def on_terminate(signum, frame) -> None:
        QTimer.singleShot(0, controller.quit)

    signal.signal(signal.SIGTERM, on_terminate)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
