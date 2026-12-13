#!/usr/bin/env python3
"""Alarme sonoro do CODE (usa pygame, já disponível no sistema)."""
from __future__ import annotations

import array
import math
import time

import pygame


def beep(frequency: int = 880, duration: float = 0.22, volume: float = 0.35) -> None:
    rate = 22050
    frames = int(rate * duration)
    samples = array.array("h", (
        int(32767 * volume * math.sin(2 * math.pi * frequency * i / rate))
        for i in range(frames)
    ))
    pygame.mixer.init(frequency=rate)
    sound = pygame.mixer.Sound(buffer=samples)
    for _ in range(4):
        sound.play()
        time.sleep(duration + 0.12)


if __name__ == "__main__":
    beep()
