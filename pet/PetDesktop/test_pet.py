#!/usr/bin/env python3
"""Testes headless da lógica do pet (QT_QPA_PLATFORM=offscreen).

Executar: python3 test_pet.py
"""

from __future__ import annotations

import math
import os
import time
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPoint, QPointF  # noqa: E402
from PyQt6.QtGui import QContextMenuEvent  # noqa: E402
from PyQt6.QtWidgets import QApplication, QTabWidget  # noqa: E402

import pet as pet_module  # noqa: E402
from pet import (  # noqa: E402
    ASSETS,
    DIRECTIONS,
    SPRITE,
    Controller,
    ImportPetDialog,
    Pet,
    Settings,
    SPRITE_KEYS,
    SettingsDialog,
    build_system_prompt,
    detect_sprite,
    extract_facts,
    normalize_facts,
    parse_coded_output,
    parse_ollama_response,
    sprites_hash,
)


class PetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls._tmpdir = TemporaryDirectory()
        cls._settings_patch = patch.object(
            pet_module, "SETTINGS_FILE", Path(cls._tmpdir.name) / "opencode.jsonc"
        )
        cls._settings_patch.start()

    @classmethod
    def tearDownClass(cls):
        cls._settings_patch.stop()
        cls._tmpdir.cleanup()

    def settings(self, **kwargs) -> Settings:
        data = dict(
            name="Pip",
            enabled=True,
            auto_talk=False,
            talk_interval=45,
            speed=120,
            model="llama3.2",
            ollama_url="http://127.0.0.1:11434",
        )
        data.update(kwargs)
        return Settings(**data)

    def test_sprites_existem(self):
        for d in DIRECTIONS:
            for i in range(4):
                self.assertTrue((ASSETS / f"{d}_{i}.png").is_file(), f"{d}_{i}.png")
        self.assertTrue((ASSETS / "blink.png").is_file())

    def test_direcao_por_vetor(self):
        self.assertEqual(Pet.direction_for(10, 1), "right")
        self.assertEqual(Pet.direction_for(-10, -1), "left")
        self.assertEqual(Pet.direction_for(2, -20), "up")
        self.assertEqual(Pet.direction_for(-1, 20), "down")

    def test_sprites_escalados(self):
        pet = Pet(self.settings())
        self.assertEqual(pet.width(), SPRITE)
        for group in pet.frames.values():
            for pixmap in group:
                self.assertEqual(pixmap.size().width(), SPRITE)
                self.assertEqual(pixmap.size().height(), SPRITE)
        self.assertEqual(pet.blink_pixmap.width(), SPRITE)

    def test_inicializacao_e_loop(self):
        pet = Pet(self.settings())
        self.assertFalse(pet._pixmap.isNull())
        self.assertFalse(pet.mask().isEmpty())
        for _ in range(120):
            pet.tick()
        self.assertIn(pet.state, ("idle", "fly"))

    def test_fala_e_caricia(self):
        pet = Pet(self.settings())
        pet.speak("Oi, mundo")
        self.assertEqual(pet.bubble._text, "Oi, mundo")
        self.assertTrue(pet.bubble.isVisible())
        pet.pet_it()
        self.assertGreater(pet.happy_until, time.monotonic())

    def test_balao_segue_o_pet(self):
        pet = Pet(self.settings())
        pet.speak("Me acompanhe")
        old_pos = pet.bubble.pos()
        rect = pet.screen_rect()
        cantos = (
            pet.clamp(QPointF(rect.left() + 60, rect.top() + 60)),
            pet.clamp(QPointF(rect.right() - 60, rect.bottom() - 60)),
        )
        destino = max(
            cantos,
            key=lambda p: math.hypot(p.x() - pet._pos.x(), p.y() - pet._pos.y()),
        )
        pet._pos = destino
        pet.move(destino.toPoint())
        pet.tick()
        self.assertNotEqual(pet.bubble.pos(), old_pos)

    def test_voo_em_todas_as_direcoes(self):
        pet = Pet(self.settings())
        pet.state = "fly"
        directions = set()
        for _ in range(200):
            pet.target = pet.pick_target()
            pet._last_tick = time.monotonic() - 0.016
            pet.tick()
            if pet.state == "fly":
                directions.add(pet.direction)
            if len(directions) == 4:
                break
        self.assertEqual(directions, {"up", "down", "left", "right"})

    def test_clamp_mantem_pet_na_tela(self):
        pet = Pet(self.settings())
        r = pet.screen_rect()
        for point in (QPointF(-9999, -9999), QPointF(99999, 99999)):
            p = pet.clamp(point)
            self.assertGreaterEqual(p.x(), r.left())
            self.assertGreaterEqual(p.y(), r.top())
            self.assertLessEqual(p.x(), r.right() - pet.width())
            self.assertLessEqual(p.y(), r.bottom() - pet.height())

    def test_alvo_dentro_da_tela(self):
        pet = Pet(self.settings())
        r = pet.screen_rect()
        for _ in range(30):
            t = pet.pick_target()
            self.assertLessEqual(t.x(), r.right() - pet.width())
            self.assertLessEqual(t.y(), r.bottom() - pet.height())
            self.assertGreaterEqual(t.x(), r.left())

    def test_config_salva_e_carregada(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            with patch.object(pet_module, "SETTINGS_FILE", path):
                original = self.settings(name="Robô", auto_talk=True, speed=90)
                original.model = "llama3.2"
                original.ollama_url = "http://127.0.0.1:11434"
                original.provider = "coded"
                original.coded_model = "ollama/llama3.2:1b"
                original.coded_auto = False
                original.add_memory(["gosta de café"])
                original.save()
                loaded = Settings.load()
                self.assertEqual(loaded.name, "Robô")
                self.assertEqual(loaded.speed, 90)
                self.assertTrue(loaded.auto_talk)
                self.assertEqual(loaded.model, "llama3.2")
                self.assertEqual(loaded.ollama_url, "http://127.0.0.1:11434")
                self.assertEqual(loaded.memory, ["gosta de café"])
                self.assertEqual(loaded.provider, "coded")
                self.assertEqual(loaded.coded_model, "ollama/llama3.2:1b")
                self.assertFalse(loaded.coded_auto)

    def test_menu_botao_direito(self):
        pet = Pet(self.settings())
        event = QContextMenuEvent(
            QContextMenuEvent.Reason.Mouse, QPoint(5, 5), QPoint(100, 100)
        )
        with patch.object(pet_module.QMenu, "exec", return_value=None):
            pet.contextMenuEvent(event)

    def test_config_abas(self):
        dialog = SettingsDialog(self.settings())
        tabs = dialog.findChild(QTabWidget)
        self.assertIsNotNone(tabs)
        self.assertEqual(tabs.count(), 4)
        self.assertEqual(tabs.tabText(0), "Pets")
        self.assertEqual(tabs.tabText(1), "Comportamento")
        self.assertEqual(tabs.tabText(2), "Chat")
        self.assertEqual(tabs.tabText(3), "Memória")
        self.assertEqual(dialog.pet_list.count(), 1)
        dialog.toggle_enabled()
        self.assertFalse(dialog.enabled_check.isChecked())
        dialog.refresh_pet_list()
        self.assertIn("inativo", dialog.pet_list.item(0).text())

    def test_aba_chat_modelo(self):
        settings = self.settings()
        dialog = SettingsDialog(settings, open_tab="Chat")
        tabs = dialog.findChild(QTabWidget)
        self.assertEqual(tabs.currentIndex(), 2)
        self.assertEqual(dialog.url_edit.text(), settings.ollama_url)
        self.assertEqual(dialog.model_combo.currentText(), settings.model)

    def test_balao_letra_por_letra(self):
        pet = Pet(self.settings())
        pet.speak("Oi, mundo")
        self.assertEqual(pet.bubble._text, "Oi, mundo")
        self.assertLess(len(pet.bubble._visible_text), len(pet.bubble._text))
        for _ in range(len(pet.bubble._text)):
            pet.bubble.type_next()
        self.assertEqual(pet.bubble._visible_text, pet.bubble._text)

    def test_detect_sprite(self):
        self.assertEqual(detect_sprite("idle-parado.png"), "idle_0")
        self.assertEqual(detect_sprite("slite-parado.png"), "idle_0")
        self.assertEqual(detect_sprite("up_2.png"), "up_2")
        self.assertEqual(detect_sprite("left-3.png"), "left_3")
        self.assertEqual(detect_sprite("blink.png"), "blink")
        self.assertIsNone(detect_sprite("capa.png"))

    def test_hash_dos_sprites(self):
        a = sprites_hash({"idle_0": b"abc", "up_0": b"def"})
        b = sprites_hash({"up_0": b"def", "idle_0": b"abc"})
        c = sprites_hash({"idle_0": b"xyz", "up_0": b"def"})
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_dialog_import_mapeia(self):
        dialog = ImportPetDialog(
            ["slite-parado.png", "up_0.png", "blink.png"], suggested_name="Gato"
        )
        self.assertEqual(dialog.pet_name(), "Gato")
        self.assertEqual(dialog.mapping(), {
            "idle_0": "slite-parado.png",
            "up_0": "up_0.png",
            "blink": "blink.png",
        })

    def test_importacao_zip(self):
        with TemporaryDirectory() as tmp:
            temp = Path(tmp)
            zip_path = temp / "gato.zip"
            with zipfile.ZipFile(zip_path, "w") as archive:
                for key in SPRITE_KEYS:
                    archive.write(ASSETS / f"{key}.png", f"sprites/{key}.png")
            with patch.object(pet_module, "SETTINGS_FILE", temp / "opencode.jsonc"), \
                 patch.object(pet_module, "PETS_DIR", temp / "pets"):
                controller = Controller(self.app)
                instance = controller.import_pet_files(
                    str(zip_path), "Gato", {key: f"{key}.png" for key in SPRITE_KEYS}
                )
                self.assertEqual(instance["name"], "Gato")
                self.assertTrue(
                    (temp / "pets" / instance["id"] / "idle_0.png").exists()
                )
                self.assertEqual(len(controller.settings.instances), 1)

    def test_duplicata_desativa_mais_recente(self):
        with TemporaryDirectory() as tmp:
            with patch.object(pet_module, "SETTINGS_FILE", Path(tmp) / "opencode.jsonc"):
                controller = Controller(self.app)
                controller.settings.instances = [
                    {"id": "gato-a", "name": "Gato", "assets": "pets/gato-a",
                     "hash": "abc", "enabled": True, "created_at": 100},
                    {"id": "gato-b", "name": "Gato", "assets": "pets/gato-b",
                     "hash": "abc", "enabled": True, "created_at": 200},
                ]
                controller._enforce_unique(show_warning=False)
                self.assertTrue(controller.settings.instances[0]["enabled"])
                self.assertFalse(controller.settings.instances[1]["enabled"])

    def test_parser_coded(self):
        raw = "\n".join([
            '{"type":"step_start"}',
            '{"type":"text","part":{"type":"text","text":"Oi do coded"}}',
        ])
        self.assertEqual(parse_coded_output(raw), "Oi do coded")
        erro = '{"type":"error","error":{"message":"limite atingido"}}'
        with self.assertRaises(RuntimeError):
            parse_coded_output(erro)

    def test_provider_opcoes(self):
        dialog = SettingsDialog(self.settings(), open_tab="Chat")
        self.assertEqual(dialog.provider_combo.count(), 2)
        dialog.provider_combo.setCurrentIndex(1)
        dialog.on_provider_changed()
        self.assertFalse(dialog.coded_box.isHidden())
        self.assertTrue(dialog.ollama_box.isHidden())

    def test_parser_resposta_ollama(self):
        raw = '{"model":"llama3.2","message":{"role":"assistant","content":"Oi! Tudo bem? "}}'
        self.assertEqual(parse_ollama_response(raw), "Oi! Tudo bem?")

    def test_aprendizado_memoria(self):
        with TemporaryDirectory() as tmp:
            with patch.object(pet_module, "SETTINGS_FILE", Path(tmp) / "opencode.jsonc"):
                settings = self.settings()
                facts = extract_facts("Lembre que gosto de café e meu nome é Alex")
                self.assertTrue(any("gosto de café" in fact for fact in facts))
                self.assertTrue(any("Alex" in fact for fact in facts))
                settings.add_memory(facts)
                self.assertEqual(settings.add_memory(["Alex"]), 0)
                prompt = build_system_prompt(settings)
                self.assertIn("gosto de café", prompt)
                self.assertIn("Alex", prompt)

    def test_identidade_e_confianca(self):
        settings = self.settings()
        settings.add_memory(["meu nome é Alex", "gosto de café"])
        prompt = build_system_prompt(settings)
        self.assertIn("Você é Pip", prompt)
        self.assertIn("NÃO é o usuário", prompt)
        self.assertIn("Alex", prompt)
        self.assertIn("Confie integralmente", prompt)

    def test_normalizar_fatos(self):
        data = {"facts": [["gosta de café"], "usa OpenCode", "gosta de café"]}
        self.assertEqual(normalize_facts(data), ["gosta de café", "usa OpenCode"])

    def test_criar_novo_pet(self):
        with TemporaryDirectory() as tmp:
            with patch.object(pet_module, "SETTINGS_FILE", Path(tmp) / "settings.json"):
                controller = Controller(self.app)
                original = controller.pet
                controller.pet._pos = QPointF(20, 20)
                controller.pet.move(20, 20)
                controller.pet.state = "fly"
                controller.reset_default_pet()
                self.assertIs(controller.pet, original)
                self.assertEqual(controller.pet.state, "idle")
                self.assertNotEqual(controller.pet.pos().x(), 20)
                self.assertTrue(controller.pet.isVisible())
                controller.pet.bubble.hide()
                controller.pet.close()
                controller.button.close()

    def test_controlador_ativa_desativa(self):
        with TemporaryDirectory() as tmp:
            with patch.object(pet_module, "SETTINGS_FILE", Path(tmp) / "settings.json"):
                controller = Controller(self.app)
                self.assertTrue(controller.settings.enabled)
                self.assertIsNotNone(controller.pet)
                controller.toggle_pet()
                self.assertFalse(controller.settings.enabled)
                self.assertFalse(controller.pet.isVisible())
                self.assertTrue(controller.button.isVisible())
                controller.toggle_pet()
                self.assertTrue(controller.pet.isVisible())
                self.assertFalse(controller.button.isVisible())
                if controller.pet is not None:
                    controller.pet.bubble.hide()
                    controller.pet.close()
                controller.button.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
