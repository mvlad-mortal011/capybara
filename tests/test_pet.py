from datetime import date

from pet import (
    CROWN_REWARD_MULT,
    DAILY_BASE_REWARD,
    GAME_BASE_REWARD,
    PET_DAILY_CAP,
    SHOP_ITEMS,
    Pet,
    clamp,
)


def test_clamp():
    assert clamp(-5) == 0
    assert clamp(150) == 100
    assert clamp(50) == 50
    assert clamp(3, 0, 10) == 3


def test_sleep_does_not_exploit_energy():
    pet = Pet()
    pet.energy = 10
    pet.fullness = 100
    pet.sleep()
    assert pet.sleeping is True
    energy_after_first = pet.energy
    pet.sleep()
    pet.sleep()
    pet.sleep()
    assert pet.energy == energy_after_first
    assert pet.stats["sleeps"] == 1


def test_sleep_requires_not_tired():
    pet = Pet()
    pet.energy = 100
    assert pet.sleep() is False
    assert pet.sleeping is False
    assert pet.message_key == "sleep_not_tired"


def test_sleep_restores_energy_gradually_and_auto_wakes():
    pet = Pet()
    pet.energy = 10
    pet.fullness = 100
    pet.sleep()
    start = pet.energy
    pet.tick(5)
    assert pet.energy > start
    pet.tick(1000)
    assert pet.sleeping is False
    assert pet.energy == 100


def test_sleeping_drains_fullness_but_not_via_repeated_press():
    pet = Pet()
    pet.energy = 10
    pet.fullness = 100
    pet.sleep()
    pet.sleep()
    pet.sleep()
    pet.tick(1)
    assert pet.fullness <= 100
    assert pet.fullness >= 0


def test_wake():
    pet = Pet()
    pet.energy = 10
    pet.sleep()
    pet.wake()
    assert pet.sleeping is False
    assert pet.message_key == "wake_msg"


def test_needs_decay_over_time_when_awake():
    pet = Pet()
    pet.fullness = 100
    pet.energy = 100
    pet.happiness = 100
    pet.tick(10)
    assert pet.fullness < 100
    assert pet.energy < 100
    assert pet.happiness < 100
    assert pet.fullness >= 0


def test_happiness_drops_when_needs_at_zero():
    pet = Pet()
    pet.fullness = 0
    pet.energy = 0
    pet.happiness = 100
    pet.tick(5)
    assert pet.happiness < 100


def test_sickness_from_neglect_and_cure_with_medicine():
    pet = Pet()
    pet.fullness = 0
    pet.energy = 0
    pet.happiness = 50
    pet.tick(10000)
    assert pet.sick is True
    assert pet.reward_mult == 0.5
    assert pet.use_medicine() is False
    pet.medicine = 1
    assert pet.use_medicine() is True
    assert pet.sick is False
    assert pet.medicine == 0


def test_sick_reduces_rewards():
    pet = Pet()
    pet.energy = 100
    pet.fullness = 100
    pet.sick = True
    coins_before = pet.coins
    pet.game_result(True, 1)
    sick_reward = pet.coins - coins_before
    pet2 = Pet()
    pet2.energy = 100
    pet2.fullness = 100
    before2 = pet2.coins
    pet2.game_result(True, 1)
    healthy_reward = pet2.coins - before2
    assert sick_reward < healthy_reward


def test_feed_apple():
    pet = Pet()
    pet.fullness = 50
    apples = pet.apples
    assert pet.feed("apple") is True
    assert pet.apples == apples - 1
    assert pet.fullness == 70
    assert pet.stats["feeds"] == 1


def test_feed_watermelon():
    pet = Pet()
    pet.fullness = 50
    pet.watermelons = 1
    assert pet.feed("watermelon") is True
    assert pet.watermelons == 0
    assert pet.fullness == 95
    assert pet.happiness == 100


def test_feed_choice_both_available():
    pet = Pet()
    pet.fullness = 50
    pet.apples = 1
    pet.watermelons = 1
    pet.feed("watermelon")
    assert pet.apples == 1
    assert pet.watermelons == 0


def test_feed_no_food():
    pet = Pet()
    pet.apples = 0
    pet.watermelons = 0
    pet.fullness = 50
    assert pet.feed("apple") is False
    assert pet.message_key == "no_food"


def test_feed_when_full():
    pet = Pet()
    pet.fullness = 100
    assert pet.feed("apple") is False
    assert pet.message_key == "pet_full"


def test_feed_wakes_pet():
    pet = Pet()
    pet.energy = 10
    pet.fullness = 50
    pet.sleep()
    pet.apples = 1
    pet.feed("apple")
    assert pet.sleeping is False


def test_pet_click_cooldown_and_daily_cap():
    pet = Pet()
    start = pet.coins
    for _ in range(5):
        pet.pet_click()
    assert pet.coins == start + 1
    pet.tick(10)
    pet.pet_click()
    assert pet.coins == start + 2
    for _ in range(1000):
        pet.tick(10)
        pet.pet_click()
    assert pet.stats["pet_coins_today"] <= PET_DAILY_CAP


def test_pet_click_sleeping_wakes_and_rewards():
    pet = Pet()
    pet.energy = 10
    pet.sleep()
    before = pet.coins
    pet.pet_click()
    assert pet.sleeping is False
    assert pet.coins == before + 1


def test_mini_game_win_and_lose():
    pet = Pet()
    pet.energy = 100
    pet.fullness = 100
    before = pet.coins
    reward = pet.game_result(True, 1)
    assert reward == GAME_BASE_REWARD
    assert pet.coins == before + GAME_BASE_REWARD
    assert pet.happiness == 100
    assert pet.stats["games_won"] == 1
    assert pet.stats["games_played"] == 1
    assert pet.energy == 95
    assert pet.fullness == 90

    before = pet.coins
    reward = pet.game_result(False, 1)
    assert reward == 0
    assert pet.coins == before
    assert pet.stats["games_lost"] == 1


def test_mini_game_difficulty_scaling():
    pet = Pet()
    pet.energy = 100
    pet.fullness = 100
    r1 = pet.game_result(True, 1)
    pet.energy = 100
    pet.fullness = 100
    r3 = pet.game_result(True, 3)
    assert r3 > r1


def test_crown_doubles_reward():
    pet = Pet()
    pet.energy = 100
    pet.fullness = 100
    pet.crown = True
    assert pet.reward_mult == CROWN_REWARD_MULT
    reward = pet.game_result(True, 1)
    assert reward == GAME_BASE_REWARD * CROWN_REWARD_MULT
    assert pet.happiness == 100


def test_can_play():
    pet = Pet()
    pet.energy = 4
    assert pet.can_play() is False
    pet.energy = 5
    assert pet.can_play() is True
    pet.energy = 50
    pet.sleeping = True
    assert pet.can_play() is False


def test_shop_table_and_buy():
    pet = Pet()
    pet.coins = 1000
    ids = {i.id for i in SHOP_ITEMS}
    assert {"apple", "watermelon", "medicine", "energy", "crown"} <= ids
    assert pet.buy("apple") is True
    assert pet.apples == 4
    assert pet.buy("watermelon") is True
    assert pet.watermelons == 2
    assert pet.buy("medicine") is True
    assert pet.medicine == 1
    pet.energy = 10
    assert pet.buy("energy") is True
    assert pet.energy == 45
    assert pet.buy("crown") is True
    assert pet.crown is True
    assert pet.happiness == 100
    assert pet.buy("crown") is False
    assert pet.message_key == "already_owned"


def test_shop_insufficient_coins():
    pet = Pet()
    pet.coins = 0
    before_apples = pet.apples
    assert pet.buy("apple") is False
    assert pet.message_key == "not_enough_coins"
    assert pet.apples == before_apples


def test_shop_unknown_item():
    pet = Pet()
    assert pet.buy("nope") is False
    assert pet.message_key == "unknown_item"


def test_xp_and_levels():
    pet = Pet()
    assert pet.level == 1
    start_coins = pet.coins
    pet._add_xp(pet.xp_for_next(1))
    assert pet.level == 2
    assert pet.coins > start_coins
    assert pet.stats["max_level"] == 2


def test_daily_bonus_streak():
    pet = Pet()
    d1 = date(2026, 1, 1)
    r1 = pet.claim_daily(d1)
    assert r1 == DAILY_BASE_REWARD
    assert pet.streak == 1
    assert pet.can_claim_daily(d1) is False
    assert pet.claim_daily(d1) == 0
    r2 = pet.claim_daily(date(2026, 1, 2))
    assert pet.streak == 2
    assert r2 > r1
    pet.claim_daily(date(2026, 1, 10))
    assert pet.streak == 1
    assert pet.can_claim_daily(date(2026, 1, 11)) is True


def test_rename():
    pet = Pet()
    assert pet.rename("  Льолік  ") is True
    assert pet.name == "Льолік"
    assert pet.rename("   ") is False
    assert pet.name == "Льолік"
    assert pet.rename("x" * 100) is True
    assert len(pet.name) == 24


def test_save_roundtrip():
    pet = Pet("Капі")
    pet.coins = 77
    pet.energy = 12
    pet.crown = True
    pet.apples = 9
    pet.sick = True
    pet.level = 4
    pet.xp = 10
    pet.streak = 3
    pet.last_daily = "2026-01-01"
    pet.achievements = {"first_feed"}
    pet.stats["feeds"] = 42
    pet.sleeping = True
    data = pet.to_dict()
    restored = Pet.from_dict(data)
    assert restored.name == "Капі"
    assert restored.coins == 77
    assert restored.energy == 12
    assert restored.crown is True
    assert restored.apples == 9
    assert restored.sick is True
    assert restored.level == 4
    assert restored.xp == 10
    assert restored.streak == 3
    assert restored.last_daily == "2026-01-01"
    assert "first_feed" in restored.achievements
    assert restored.stats["feeds"] == 42
    assert restored.sleeping is True


def test_legacy_save_migration():
    legacy = {
        "coins": 98,
        "happiness": 100,
        "energy": 72,
        "fullness": 0,
        "apples": 3,
        "watermelons": 0,
        "has_crown": True,
        "pet_name": "Markovski",
    }
    pet = Pet.from_dict(legacy)
    assert pet.name == "Markovski"
    assert pet.coins == 98
    assert pet.crown is True
    assert pet.fullness == 0
    assert pet.medicine == 0
    assert pet.level == 1


def test_from_dict_clamps_and_sanitizes():
    bad = {
        "coins": -50,
        "happiness": 9999,
        "energy": -3,
        "fullness": "lots",
        "apples": "x",
        "watermelons": -2,
        "pet_name": "",
        "has_crown": "yes",
        "accessories": "notalist",
        "active_accessory": "hat",
        "level": 0,
        "xp": -5,
        "stats": {"feeds": "many"},
    }
    pet = Pet.from_dict(bad)
    assert pet.coins == 0
    assert pet.happiness == 100
    assert pet.energy == 0
    assert pet.fullness == 60
    assert pet.apples >= 0
    assert pet.watermelons == 0
    assert pet.name == "Markovski"
    assert pet.level == 1
    assert pet.xp == 0
    assert pet.stats["feeds"] == 0


def test_from_dict_never_crashes_on_garbage():
    assert isinstance(Pet.from_dict({}), Pet)
    assert isinstance(Pet.from_dict([]), Pet)
    assert isinstance(Pet.from_dict(None), Pet)
    assert isinstance(Pet.from_dict({"stats": "x", "achievements": 9}), Pet)
