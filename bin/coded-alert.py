#!/usr/bin/env python3
"""Tela preta de alerta do CODE: aviso de vírus com opções Ignorar/Excluir."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

REPORT = Path(os.environ.get("HOME", str(Path.home()))) / ".config/opencode/coded-virus-report.json"


class AlertWindow(QWidget):
    def __init__(self, data: dict):
        super().__init__()
        self.data = data
        self.items = data.get("items", [])
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setStyleSheet("background-color: #000000; color: #ffffff;")
        self.showFullScreen()

        layout = QVBoxLayout(self)
        title = QLabel("POSSÍVEL VÍRUS ENCONTRADO")
        title.setFont(QFont("Sans", 30, QFont.Weight.Bold))
        title.setStyleSheet("color: #ff3b30; padding: 24px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("O CODE encontrou arquivos suspeitos. Escolha o que fazer:")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #cccccc;")
        layout.addWidget(subtitle)

        self.listing = QListWidget()
        self.listing.setStyleSheet(
            "QListWidget { background: #0b0b0b; color: #ff8a80; font-size: 15px; padding: 12px; }"
        )
        for item in self.items:
            self.listing.addItem(f"{item.get('name', '?')}  —  {item.get('path', '')}")
        layout.addWidget(self.listing)

        buttons = QHBoxLayout()
        ignore = QPushButton("Ignorar")
        ignore.setStyleSheet("background: #333333; color: white; padding: 12px;")
        ignore.clicked.connect(self.close)
        buttons.addWidget(ignore)

        remove = QPushButton("Excluir")
        remove.setStyleSheet("background: #b00020; color: white; padding: 12px;")
        remove.clicked.connect(self.remove_files)
        buttons.addWidget(remove)
        layout.addLayout(buttons)

    def remove_files(self) -> None:
        if self.data.get("test"):
            QMessageBox.information(self, "Teste", "Modo teste: nenhum arquivo foi excluído.")
            self.close()
            return
        reply = QMessageBox.question(
            self,
            "Confirmar exclusão",
            "Excluir permanentemente os arquivos listados?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        for item in self.items:
            path = Path(str(item.get("path", "")))
            try:
                if path.is_file():
                    path.unlink()
            except OSError:
                pass
        self.close()


def main() -> None:
    report = REPORT
    if len(sys.argv) > 1:
        report = Path(sys.argv[1])
    data = json.loads(report.read_text(encoding="utf-8")) if report.exists() else {"items": []}
    subprocess.Popen([str(Path(__file__).with_name("coded-alarm.py"))])
    app = QApplication(sys.argv)
    window = AlertWindow(data)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
