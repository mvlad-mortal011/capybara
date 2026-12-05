import json

from persistence import SaveManager
from pet import Pet


def test_save_and_load_roundtrip(tmp_path):
    mgr = SaveManager(user_dir=tmp_path)
    pet = Pet("Тест")
    pet.coins = 123
    pet.crown = True
    assert mgr.save_pet(pet) is True
    assert mgr.save_path.exists()
    loaded = mgr.load_pet()
    assert loaded.name == "Тест"
    assert loaded.coins == 123
    assert loaded.crown is True


def test_atomic_backup_created(tmp_path):
    mgr = SaveManager(user_dir=tmp_path)
    pet = Pet()
    pet.coins = 1
    mgr.save_pet(pet)
    pet.coins = 2
    mgr.save_pet(pet)
    bak = tmp_path / "save_data.json.bak"
    assert bak.exists()
    data = json.loads(bak.read_text(encoding="utf-8"))
    inner = data.get("pet", data)
    assert inner["coins"] == 1
    assert mgr.load_pet().coins == 2


def test_corrupt_save_does_not_crash(tmp_path):
    mgr = SaveManager(user_dir=tmp_path)
    mgr.save_path.parent.mkdir(parents=True, exist_ok=True)
    mgr.save_path.write_text("{ not valid json !!!", encoding="utf-8")
    pet = mgr.load_pet()
    assert isinstance(pet, Pet)
    assert pet.coins == 15


def test_missing_save_returns_default(tmp_path):
    mgr = SaveManager(user_dir=tmp_path)
    pet = mgr.load_pet()
    assert isinstance(pet, Pet)
    assert pet.name == "Markovski"


def test_legacy_migration_from_app_dir(tmp_path):
    user = tmp_path / "user"
    legacy_dir = tmp_path / "app"
    legacy_dir.mkdir()
    (legacy_dir / "save_data.json").write_text(json.dumps({
        "coins": 98,
        "happiness": 100,
        "energy": 72,
        "fullness": 0,
        "apples": 3,
        "watermelons": 0,
        "has_crown": False,
        "pet_name": "Markovski",
    }), encoding="utf-8")
    mgr = SaveManager(user_dir=user, legacy_dir=legacy_dir)
    pet = mgr.load_pet()
    assert pet.coins == 98
    assert pet.name == "Markovski"
    assert mgr.save_path.exists()


def test_existing_user_save_wins_over_legacy(tmp_path):
    user = tmp_path / "user"
    legacy_dir = tmp_path / "app"
    user.mkdir()
    legacy_dir.mkdir()
    (legacy_dir / "save_data.json").write_text(json.dumps({"coins": 999}), encoding="utf-8")
    mgr = SaveManager(user_dir=user, legacy_dir=legacy_dir)
    pet = Pet()
    pet.coins = 5
    mgr.save_pet(pet)
    loaded = mgr.load_pet()
    assert loaded.coins == 5


def test_schema_version_written(tmp_path):
    mgr = SaveManager(user_dir=tmp_path)
    mgr.save_pet(Pet())
    data = json.loads(mgr.save_path.read_text(encoding="utf-8"))
    assert data["schema_version"] == 2
    assert "pet" in data


def test_settings_defaults_and_sanitize(tmp_path):
    mgr = SaveManager(user_dir=tmp_path)
    s = mgr.load_settings()
    assert s["sound"] is True
    assert s["language"] == "uk"
    assert s["theme"] == "Light"
    mgr.save_settings({"sound": False, "volume": 5, "theme": "Nope", "language": "xx"})
    s = mgr.load_settings()
    assert s["sound"] is False
    assert s["volume"] == 1.0
    assert s["theme"] == "Light"
    assert s["language"] == "uk"


def test_settings_roundtrip(tmp_path):
    mgr = SaveManager(user_dir=tmp_path)
    mgr.save_settings({"sound": False, "volume": 0.3, "theme": "Dark", "language": "en"})
    s = mgr.load_settings()
    assert s == {"sound": False, "volume": 0.3, "theme": "Dark", "language": "en"}
