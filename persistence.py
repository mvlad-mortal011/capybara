from __future__ import annotations

import json
import logging
import os
import shutil
from pathlib import Path
from typing import Any, Dict, Optional

from pet import SCHEMA_VERSION, Pet

log = logging.getLogger("capybara.persistence")

SAVE_NAME = "save_data.json"
SETTINGS_NAME = "settings.json"
LEGACY_NAME = "save_data.json"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "sound": True,
    "volume": 0.8,
    "theme": "Light",
    "language": "uk",
}


def _safe_read_json(path: Path) -> Optional[Dict[str, Any]]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except FileNotFoundError:
        return None
    except (json.JSONDecodeError, OSError, ValueError) as exc:
        log.warning("Не вдалося прочитати %s: %s", path, exc)
        return None


def _atomic_write_json(path: Path, payload: Dict[str, Any]) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        if path.exists():
            try:
                shutil.copy2(path, path.with_suffix(path.suffix + ".bak"))
            except OSError as exc:
                log.warning("Не вдалося створити .bak для %s: %s", path, exc)
        os.replace(tmp, path)
        return True
    except OSError as exc:
        log.error("Не вдалося записати %s: %s", path, exc)
        return False


class SaveManager:
    def __init__(self, user_dir: Path, legacy_dir: Optional[Path] = None):
        self.user_dir = Path(user_dir)
        self.legacy_dir = Path(legacy_dir) if legacy_dir else None
        self.save_path = self.user_dir / SAVE_NAME
        self.settings_path = self.user_dir / SETTINGS_NAME

    def load_pet(self) -> Pet:
        data = _safe_read_json(self.save_path)

        if data is None and self.legacy_dir is not None:
            legacy_path = self.legacy_dir / LEGACY_NAME
            legacy = _safe_read_json(legacy_path)
            if legacy is not None and legacy_path.resolve() != self.save_path.resolve():
                log.info("Мігрую legacy-сейв %s -> %s", legacy_path, self.save_path)
                data = legacy
                try:
                    self.save_pet(Pet.from_dict(legacy))
                except Exception as exc:
                    log.warning("Не вдалося перенести legacy-сейв: %s", exc)

        if data is None:
            return Pet()

        version = data.get("schema_version", 1)
        if version != SCHEMA_VERSION:
            log.info("Міграція сейва schema_version=%s -> %s", version, SCHEMA_VERSION)

        pet_data = data.get("pet") if isinstance(data.get("pet"), dict) else data
        return Pet.from_dict(pet_data)

    def save_pet(self, pet: Pet) -> bool:
        payload = {"schema_version": SCHEMA_VERSION, "pet": pet.to_dict()}
        return _atomic_write_json(self.save_path, payload)

    def load_settings(self) -> Dict[str, Any]:
        data = _safe_read_json(self.settings_path) or {}
        merged = dict(DEFAULT_SETTINGS)
        for key in DEFAULT_SETTINGS:
            if key in data:
                merged[key] = data[key]
        merged["sound"] = bool(merged["sound"])
        try:
            merged["volume"] = max(0.0, min(1.0, float(merged["volume"])))
        except (TypeError, ValueError):
            merged["volume"] = DEFAULT_SETTINGS["volume"]
        if merged["theme"] not in ("Light", "Dark"):
            merged["theme"] = "Light"
        if merged["language"] not in ("uk", "en"):
            merged["language"] = "uk"
        return merged

    def save_settings(self, settings: Dict[str, Any]) -> bool:
        return _atomic_write_json(self.settings_path, settings)
