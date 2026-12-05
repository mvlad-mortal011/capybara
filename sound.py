from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Optional

import pygame

log = logging.getLogger("capybara.sound")

BASE = Path(__file__).resolve().parent
SOUND_DIR = BASE / "assets" / "sounds"

SOUND_FILES: Dict[str, str] = {
    "click": "click.wav",
    "eat": "eat.wav",
    "buy": "buy.wav",
    "win": "win.wav",
    "lose": "click.wav",
    "sleep": "click.wav",
    "wake": "click.wav",
    "level": "win.wav",
    "daily": "buy.wav",
}


class SoundManager:
    def __init__(self, sound_dir: Optional[Path] = None):
        self.sound_dir = Path(sound_dir) if sound_dir else SOUND_DIR
        self.enabled: bool = True
        self.volume: float = 0.8
        self._sounds: Dict[str, Optional["pygame.mixer.Sound"]] = {}
        self._mixer_ok: bool = False
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self._mixer_ok = pygame.mixer.get_init() is not None
        except Exception as exc:
            log.warning("pygame.mixer недоступний, гра без звуку: %s", exc)
            self._mixer_ok = False
        self._load()

    def _load(self) -> None:
        for name, filename in SOUND_FILES.items():
            path = self.sound_dir / filename
            sound: Optional["pygame.mixer.Sound"] = None
            try:
                if self._mixer_ok and path.exists():
                    sound = pygame.mixer.Sound(str(path))
                elif not path.exists():
                    log.warning("Звук %s не знайдено: %s", name, path)
            except Exception as exc:
                log.warning("Не вдалося завантажити звук %s: %s", name, exc)
                sound = None
            self._sounds[name] = sound

    def play(self, name: str) -> None:
        if not self.enabled or not self._mixer_ok:
            return
        sound = self._sounds.get(name)
        if sound is None:
            return
        try:
            sound.set_volume(self.volume)
            sound.play()
        except Exception as exc:
            log.warning("Не вдалося програти звук %s: %s", name, exc)

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = bool(enabled)

    def set_volume(self, volume: float) -> None:
        try:
            self.volume = max(0.0, min(1.0, float(volume)))
        except (TypeError, ValueError):
            self.volume = 0.8
