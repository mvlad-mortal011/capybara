from i18n import STRINGS, SUPPORTED, tr
from pet import ACHIEVEMENTS, SHOP_ITEMS

PET_MESSAGE_KEYS = [
    "greeting", "pet_click", "pet_click_love", "pet_click_sleeping", "pet_full",
    "pet_fed_apple", "pet_fed_watermelon", "no_food",
    "sleep_start", "sleep_already", "sleep_not_tired", "wake", "wake_msg",
    "got_sick", "not_sick", "need_medicine", "cured",
    "game_win", "game_lose", "game_cant_play",
    "unknown_item", "already_owned", "not_enough_coins", "energy_full",
    "daily_already", "daily_claimed", "level_up",
    "rename_empty", "rename_ok", "reset_confirm", "reset_done",
]


def test_supported_languages():
    assert set(SUPPORTED) == {"uk", "en"}
    assert "uk" in STRINGS and "en" in STRINGS


def test_key_parity_between_languages():
    assert set(STRINGS["uk"].keys()) == set(STRINGS["en"].keys())


def test_pet_message_keys_translated_both_languages():
    for key in PET_MESSAGE_KEYS:
        assert key in STRINGS["uk"], key
        assert key in STRINGS["en"], key


def test_shop_item_keys_present():
    for item in SHOP_ITEMS:
        for lang in ("uk", "en"):
            assert "item_" + item.id in STRINGS[lang]
            assert "item_" + item.id + "_desc" in STRINGS[lang]
            assert "bought_" + item.id in STRINGS[lang]


def test_achievement_keys_present():
    for ach in ACHIEVEMENTS:
        assert "ach_" + ach.id in STRINGS["uk"]
        assert "ach_" + ach.id in STRINGS["en"]


def test_tr_interpolation_and_safe_missing():
    assert tr("pet_click", "uk", {"name": "X", "coin": 1}) == "X задоволено мурчить! (+1 🪙)"
    assert tr("unknown_key_xyz", "uk") == "unknown_key_xyz"
    assert tr("pet_click", "uk", {}) .find("{name}") == -1
    assert tr("pet_click", "zz", {"name": "X", "coin": 1}).startswith("X")


def test_tr_defaults_ukrainian():
    assert tr("app_title") == STRINGS["uk"]["app_title"]
