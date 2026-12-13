#!/usr/bin/env python3
"""Cria personagens extras do CODE a partir dos sprites do Pip e os registra no config."""
from __future__ import annotations

import json
import os
from pathlib import Path

from PIL import Image

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
CONFIG = Path(os.environ.get("HOME", str(Path.home()))) / ".config/opencode/opencode.jsonc"

# (id, nome exibido, cor de tintura)
PRESETS = [
    ("pip-mint", "Mint", "#34d399"),
    ("pip-rose", "Rose", "#fb7185"),
    ("pip-amber", "Amber", "#fbbf24"),
    ("pip-sky", "Sky", "#38bdf8"),
]


def tint(source: Path, target: Path, color: str) -> None:
    image = Image.open(source).convert("RGBA")
    rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    layer = Image.new("RGBA", image.size, rgb + (255,))
    blended = Image.blend(image, layer, 0.38)
    blended.putalpha(image.getchannel("A"))
    blended.save(target)


def make_sprites() -> None:
    for pet_id, _name, color in PRESETS:
        folder = BASE / "pets" / pet_id
        folder.mkdir(parents=True, exist_ok=True)
        for sprite in sorted(ASSETS.glob("*.png")):
            tint(sprite, folder / sprite.name, color)


def register() -> None:
    if not CONFIG.exists():
        return
    text = CONFIG.read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if not line.lstrip().startswith("//")]
    data = json.loads("\n".join(lines))
    pet = data.setdefault("pet", {})
    instances = pet.setdefault("instances", [])
    existing = {item.get("id") for item in instances if isinstance(item, dict)}
    for pet_id, name, _color in PRESETS:
        if pet_id in existing:
            continue
        instances.append({
            "id": pet_id,
            "name": name,
            "assets": f"pets/{pet_id}",
            "hash": "",
            "enabled": False,
            "created_at": 0.0,
        })
    CONFIG.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    make_sprites()
    register()
    print("Pets extras prontos:", ", ".join(name for _, name, _ in PRESETS))
