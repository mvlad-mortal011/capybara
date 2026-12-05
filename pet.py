from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Set

STAT_MIN = 0
STAT_MAX = 100

SCHEMA_VERSION = 2

FULLNESS_DECAY_PER_SEC = 100.0 / 600.0
ENERGY_DECAY_PER_SEC = 100.0 / 900.0
HAPPINESS_DECAY_PER_SEC = 100.0 / 1200.0
HAPPINESS_NEGLECT_PER_SEC = 100.0 / 300.0

SLEEP_ENERGY_PER_SEC = 100.0 / 45.0
SLEEP_HUNGER_PER_SEC = 100.0 / 600.0
SLEEP_HAPPY_PER_SEC = 100.0 / 300.0
SLEEP_MIN_ENERGY_TO_SLEEP = 100

NEGLECT_TO_SICK_SEC = 90.0
SICK_REWARD_MULT = 0.5

PET_HAPPY_GAIN = 1
PET_COIN_GAIN = 1
PET_REWARD_COOLDOWN = 1.5
PET_DAILY_CAP = 25
PET_SLEEP_WAKE_COIN = 1

XP_PET = 1
XP_FEED = 2
XP_GAME_WIN = 5
XP_GAME_LOSE = 1
XP_SLEEP = 1
XP_BUY = 1
XP_DAILY = 5

GAME_BASE_REWARD = 10
GAME_HAPPY_GAIN = 15
GAME_ENERGY_COST = 5
GAME_FULLNESS_COST = 10
GAME_LOSE_ENERGY_COST = 3
GAME_LOSE_FULLNESS_COST = 5
CROWN_REWARD_MULT = 2

DAILY_BASE_REWARD = 10
DAILY_STREAK_STEP = 2
DAILY_STREAK_CAP = 7

FEEDS: Dict[str, Dict[str, Any]] = {
    "apple": {
        "fullness": 20, "energy": -3, "happiness": 3, "xp": XP_FEED,
        "inventory": "apples", "icon": "food-apple", "price": 5,
    },
    "watermelon": {
        "fullness": 45, "energy": 0, "happiness": 15, "xp": XP_FEED + 1,
        "inventory": "watermelons", "icon": "fruit-watermelon", "price": 15,
    },
}


@dataclass(frozen=True)
class ShopItem:
    id: str
    price: int
    icon: str
    kind: str
    effect: Dict[str, Any] = field(default_factory=dict)


SHOP_ITEMS: List[ShopItem] = [
    ShopItem("apple", 5, "food-apple", "inventory", {"field": "apples", "amount": 1}),
    ShopItem("watermelon", 15, "fruit-watermelon", "inventory", {"field": "watermelons", "amount": 1}),
    ShopItem("medicine", 25, "medical-bag", "inventory", {"field": "medicine", "amount": 1}),
    ShopItem("energy", 10, "coffee", "effect", {"energy": 35}),
    ShopItem("crown", 50, "crown", "flag", {"flag": "crown"}),
]

SHOP_BY_ID = {item.id: item for item in SHOP_ITEMS}


@dataclass(frozen=True)
class Achievement:
    id: str
    icon: str
    stat: str
    threshold: int


ACHIEVEMENTS: List[Achievement] = [
    Achievement("first_feed", "food-apple", "feeds", 1),
    Achievement("pet_lover", "hand-heart", "pets", 25),
    Achievement("games_10", "gamepad-variant", "games_played", 10),
    Achievement("wins_5", "trophy", "games_won", 5),
    Achievement("rich", "currency-usd", "coins_earned", 100),
    Achievement("sleeper", "bed", "sleeps", 5),
    Achievement("shopper", "cart", "purchases", 5),
    Achievement("level_5", "star-circle", "max_level", 5),
    Achievement("caring", "heart", "happiness_max", 100),
]

DEFAULT_STATS: Dict[str, int] = {
    "feeds": 0,
    "pets": 0,
    "games_played": 0,
    "games_won": 0,
    "games_lost": 0,
    "sleeps": 0,
    "purchases": 0,
    "coins_earned": 0,
    "max_level": 1,
    "happiness_max": STAT_MIN,
    "pet_coins_today": 0,
}


def clamp(value: float, lo: float = STAT_MIN, hi: float = STAT_MAX) -> float:
    return max(lo, min(hi, value))


def _to_int(value: Any, default: int = 0) -> int:
    try:
        if isinstance(value, bool):
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def _to_float(value: Any, default: float = 0.0) -> float:
    try:
        if isinstance(value, bool):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


class Pet:
    def __init__(self, name: str = "Markovski"):
        self.name: str = name or "Markovski"
        self.coins: int = 15
        self.fullness: float = 60.0
        self.energy: float = 70.0
        self.happiness: float = 100.0

        self.apples: int = 3
        self.watermelons: int = 1
        self.medicine: int = 0

        self.crown: bool = False
        self.accessories: Set[str] = set()
        self.active_accessory: Optional[str] = None
        self.room: str = "home"

        self.sleeping: bool = False
        self.sick: bool = False
        self.neglect_timer: float = 0.0

        self.xp: int = 0
        self.level: int = 1

        self.streak: int = 0
        self.last_daily: Optional[str] = None

        self.achievements: Set[str] = set()
        self.stats: Dict[str, int] = dict(DEFAULT_STATS)

        self.pet_cooldown: float = 0.0
        self.message_key: str = "greeting"
        self.message_params: Dict[str, Any] = {"name": self.name}

    def say(self, key: str, **params: Any) -> None:
        self.message_key = key
        merged = {"name": self.name}
        merged.update(params)
        self.message_params = merged

    def _clamp_stats(self) -> None:
        self.fullness = clamp(self.fullness)
        self.energy = clamp(self.energy)
        self.happiness = clamp(self.happiness)
        self.coins = max(0, int(self.coins))
        self.apples = max(0, int(self.apples))
        self.watermelons = max(0, int(self.watermelons))
        self.medicine = max(0, int(self.medicine))
        self.level = max(1, int(self.level))
        self.xp = max(0, int(self.xp))
        self.streak = max(0, int(self.streak))

    def _add_coins(self, amount: int) -> None:
        if amount <= 0:
            return
        self.coins += amount
        self.stats["coins_earned"] = self.stats.get("coins_earned", 0) + amount

    def _add_xp(self, amount: int) -> None:
        if amount <= 0:
            return
        self.xp += amount
        while self.xp >= self.xp_for_next(self.level):
            self.xp -= self.xp_for_next(self.level)
            self.level += 1
            self.stats["max_level"] = max(self.stats.get("max_level", 1), self.level)
            self._add_coins(5 * self.level)
            self.say("level_up", level=self.level)

    @staticmethod
    def xp_for_next(level: int) -> int:
        return 50 + (level - 1) * 25

    @property
    def reward_mult(self) -> float:
        mult = CROWN_REWARD_MULT if self.crown else 1.0
        if self.sick:
            mult *= SICK_REWARD_MULT
        return mult

    def tick(self, dt: float) -> None:
        if dt <= 0:
            return

        self.pet_cooldown = max(0.0, self.pet_cooldown - dt)

        if self.sleeping:
            self.energy = clamp(self.energy + SLEEP_ENERGY_PER_SEC * dt)
            self.fullness = clamp(self.fullness - SLEEP_HUNGER_PER_SEC * dt)
            self.happiness = clamp(self.happiness + SLEEP_HAPPY_PER_SEC * dt)
            if self.energy >= STAT_MAX:
                self.wake(silent=False)
        else:
            self.fullness = clamp(self.fullness - FULLNESS_DECAY_PER_SEC * dt)
            self.energy = clamp(self.energy - ENERGY_DECAY_PER_SEC * dt)
            self.happiness = clamp(self.happiness - HAPPINESS_DECAY_PER_SEC * dt)
            if self.fullness <= STAT_MIN or self.energy <= STAT_MIN:
                self.happiness = clamp(self.happiness - HAPPINESS_NEGLECT_PER_SEC * dt)

        if not self.sleeping and self.fullness <= STAT_MIN and self.energy <= STAT_MIN:
            self.neglect_timer += dt
            if self.neglect_timer >= NEGLECT_TO_SICK_SEC and not self.sick:
                self.sick = True
                self.say("got_sick")
        else:
            self.neglect_timer = max(0.0, self.neglect_timer - dt)

        self.stats["happiness_max"] = max(
            self.stats.get("happiness_max", 0), int(self.happiness)
        )
        self._check_achievements()
        self._clamp_stats()

    def pet_click(self) -> None:
        self.stats["pets"] = self.stats.get("pets", 0) + 1

        if self.sleeping:
            self.wake(silent=True)
            self.happiness = clamp(self.happiness + 2)
            self._add_coins(PET_SLEEP_WAKE_COIN)
            self.say("pet_click_sleeping", coin=PET_SLEEP_WAKE_COIN)
            self._add_xp(XP_PET)
            self._check_achievements()
            self._clamp_stats()
            return

        self.happiness = clamp(self.happiness + PET_HAPPY_GAIN)

        if (
            self.pet_cooldown <= 0.0
            and not self.sick
            and self.stats.get("pet_coins_today", 0) < PET_DAILY_CAP
        ):
            self._add_coins(PET_COIN_GAIN)
            self.stats["pet_coins_today"] = self.stats.get("pet_coins_today", 0) + PET_COIN_GAIN
            self.pet_cooldown = PET_REWARD_COOLDOWN
            self.say("pet_click", coin=PET_COIN_GAIN)
        else:
            self.say("pet_click_love")

        self._add_xp(XP_PET)
        self.stats["happiness_max"] = max(
            self.stats.get("happiness_max", 0), int(self.happiness)
        )
        self._check_achievements()
        self._clamp_stats()

    def feed(self, item: str = "apple") -> bool:
        spec = FEEDS.get(item)
        if spec is None:
            self.say("no_food")
            return False

        if self.fullness >= STAT_MAX:
            self.say("pet_full")
            return False

        inventory = spec["inventory"]
        if getattr(self, inventory) <= 0:
            self.say("no_food")
            return False

        setattr(self, inventory, getattr(self, inventory) - 1)
        self.fullness = clamp(self.fullness + spec["fullness"])
        self.energy = clamp(self.energy + spec["energy"])
        self.happiness = clamp(self.happiness + spec["happiness"])
        self.stats["feeds"] = self.stats.get("feeds", 0) + 1

        if self.sleeping:
            self.wake(silent=True)

        left = getattr(self, inventory)
        self.say(
            "pet_fed_" + item,
            left=left,
            fullness=spec["fullness"],
        )
        self._add_xp(spec["xp"])
        self._check_achievements()
        self._clamp_stats()
        return True

    def sleep(self) -> bool:
        if self.sleeping:
            self.say("sleep_already")
            return False
        if self.energy >= SLEEP_MIN_ENERGY_TO_SLEEP:
            self.say("sleep_not_tired")
            return False
        self.sleeping = True
        self.stats["sleeps"] = self.stats.get("sleeps", 0) + 1
        self.say("sleep_start")
        self._add_xp(XP_SLEEP)
        self._check_achievements()
        return True

    def wake(self, silent: bool = False) -> None:
        if not self.sleeping:
            return
        self.sleeping = False
        if not silent:
            self.say("wake_msg")

    def use_medicine(self) -> bool:
        if not self.sick:
            self.say("not_sick")
            return False
        if self.medicine <= 0:
            self.say("need_medicine")
            return False
        self.medicine -= 1
        self.sick = False
        self.neglect_timer = 0.0
        self.happiness = clamp(self.happiness + 10)
        self.say("cured")
        self._add_xp(XP_FEED)
        self._check_achievements()
        self._clamp_stats()
        return True

    def can_play(self, min_energy: int = GAME_ENERGY_COST) -> bool:
        return not self.sleeping and self.energy >= min_energy

    def game_result(self, won: bool, difficulty: int = 1, bushes: int = 3) -> int:
        self.stats["games_played"] = self.stats.get("games_played", 0) + 1

        if won:
            base = GAME_BASE_REWARD + (difficulty - 1) * 5
            reward = int(round(base * self.reward_mult))
            self._add_coins(reward)
            self.happiness = clamp(self.happiness + GAME_HAPPY_GAIN)
            self.stats["games_won"] = self.stats.get("games_won", 0) + 1
            self.say(
                "game_win",
                reward=reward,
                vip=CROWN_REWARD_MULT if self.crown else 1,
            )
            self._add_xp(XP_GAME_WIN + difficulty - 1)
            self.energy = clamp(self.energy - GAME_ENERGY_COST)
            self.fullness = clamp(self.fullness - GAME_FULLNESS_COST)
        else:
            reward = 0
            self.stats["games_lost"] = self.stats.get("games_lost", 0) + 1
            self.say("game_lose")
            self._add_xp(XP_GAME_LOSE)
            self.energy = clamp(self.energy - GAME_LOSE_ENERGY_COST)
            self.fullness = clamp(self.fullness - GAME_LOSE_FULLNESS_COST)

        if self.sleeping:
            self.wake(silent=True)

        self._check_achievements()
        self._clamp_stats()
        return reward

    def is_owned(self, item_id: str) -> bool:
        item = SHOP_BY_ID.get(item_id)
        if item is None:
            return False
        if item.kind == "flag":
            return bool(getattr(self, item.effect.get("flag", ""), False))
        return False

    def can_buy(self, item_id: str) -> bool:
        item = SHOP_BY_ID.get(item_id)
        if item is None:
            return False
        if self.is_owned(item_id):
            return False
        if item.kind == "effect" and item_id == "energy" and self.energy >= STAT_MAX:
            return False
        return self.coins >= item.price

    def buy(self, item_id: str) -> bool:
        item = SHOP_BY_ID.get(item_id)
        if item is None:
            self.say("unknown_item")
            return False
        if self.is_owned(item_id):
            self.say("already_owned")
            return False
        if self.coins < item.price:
            self.say("not_enough_coins", price=item.price)
            return False
        if item.kind == "effect" and item_id == "energy" and self.energy >= STAT_MAX:
            self.say("energy_full")
            return False

        self.coins -= item.price
        self.stats["purchases"] = self.stats.get("purchases", 0) + 1

        if item.kind == "inventory":
            field_name = item.effect["field"]
            setattr(self, field_name, getattr(self, field_name) + item.effect.get("amount", 1))
        elif item.kind == "effect":
            for key, value in item.effect.items():
                if key in ("fullness", "energy", "happiness"):
                    setattr(self, key, clamp(getattr(self, key) + value))
        elif item.kind == "flag":
            setattr(self, item.effect["flag"], True)
            if item.effect["flag"] == "crown":
                self.happiness = STAT_MAX

        self.say("bought_" + item.id, price=item.price)
        self._add_xp(XP_BUY)
        self._check_achievements()
        self._clamp_stats()
        return True

    def claim_daily(self, today: Optional[date] = None) -> int:
        today = today or date.today()
        iso = today.isoformat()

        if self.last_daily == iso:
            self.say("daily_already")
            return 0

        if self.last_daily is not None:
            try:
                prev = datetime.fromisoformat(self.last_daily).date()
                if (today - prev).days == 1:
                    self.streak += 1
                else:
                    self.streak = 1
            except ValueError:
                self.streak = 1
        else:
            self.streak = 1

        self.last_daily = iso
        reward = DAILY_BASE_REWARD + DAILY_STREAK_STEP * min(self.streak - 1, DAILY_STREAK_CAP)
        self._add_coins(reward)
        self.stats["pet_coins_today"] = 0
        self.say("daily_claimed", reward=reward, streak=self.streak)
        self._add_xp(XP_DAILY)
        self._check_achievements()
        self._clamp_stats()
        return reward

    def can_claim_daily(self, today: Optional[date] = None) -> bool:
        today = today or date.today()
        return self.last_daily != today.isoformat()

    def _check_achievements(self) -> None:
        for ach in ACHIEVEMENTS:
            if ach.id in self.achievements:
                continue
            if self.stats.get(ach.stat, 0) >= ach.threshold:
                self.achievements.add(ach.id)

    def rename(self, new_name: str) -> bool:
        cleaned = (new_name or "").strip()
        if not cleaned:
            self.say("rename_empty")
            return False
        cleaned = cleaned[:24]
        self.name = cleaned
        self.say("rename_ok")
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "name": self.name,
            "coins": self.coins,
            "fullness": self.fullness,
            "energy": self.energy,
            "happiness": self.happiness,
            "apples": self.apples,
            "watermelons": self.watermelons,
            "medicine": self.medicine,
            "crown": self.crown,
            "accessories": sorted(self.accessories),
            "active_accessory": self.active_accessory,
            "room": self.room,
            "sleeping": self.sleeping,
            "sick": self.sick,
            "neglect_timer": self.neglect_timer,
            "xp": self.xp,
            "level": self.level,
            "streak": self.streak,
            "last_daily": self.last_daily,
            "achievements": sorted(self.achievements),
            "stats": self.stats,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Pet":
        pet = cls()
        if not isinstance(data, dict):
            return pet

        name = data.get("name", data.get("pet_name", pet.name))
        if isinstance(name, str) and name.strip():
            pet.name = name.strip()[:24]

        pet.coins = max(0, _to_int(data.get("coins", pet.coins), pet.coins))
        pet.fullness = clamp(_to_float(data.get("fullness", pet.fullness), pet.fullness))
        pet.energy = clamp(_to_float(data.get("energy", pet.energy), pet.energy))
        pet.happiness = clamp(_to_float(data.get("happiness", pet.happiness), pet.happiness))
        pet.apples = max(0, _to_int(data.get("apples", pet.apples), pet.apples))
        pet.watermelons = max(0, _to_int(data.get("watermelons", pet.watermelons), pet.watermelons))
        pet.medicine = max(0, _to_int(data.get("medicine", 0)))

        pet.crown = bool(data.get("crown", data.get("has_crown", False)))
        accs = data.get("accessories", [])
        pet.accessories = {a for a in accs if isinstance(a, str)} if isinstance(accs, list) else set()
        active = data.get("active_accessory")
        pet.active_accessory = active if active in pet.accessories else None
        pet.room = data.get("room", "home") if isinstance(data.get("room", "home"), str) else "home"

        pet.sleeping = bool(data.get("sleeping", False))
        pet.sick = bool(data.get("sick", False))
        pet.neglect_timer = max(0.0, _to_float(data.get("neglect_timer", 0.0)))

        pet.xp = max(0, _to_int(data.get("xp", 0)))
        pet.level = max(1, _to_int(data.get("level", 1), 1))
        pet.streak = max(0, _to_int(data.get("streak", 0)))

        last_daily = data.get("last_daily")
        pet.last_daily = last_daily if isinstance(last_daily, str) else None

        ach = data.get("achievements", [])
        pet.achievements = {a for a in ach if isinstance(a, str)} if isinstance(ach, list) else set()

        stats = dict(DEFAULT_STATS)
        saved_stats = data.get("stats", {})
        if isinstance(saved_stats, dict):
            for key in stats:
                stats[key] = _to_int(saved_stats.get(key, stats[key]), stats[key])
        pet.stats = stats
        pet.stats["max_level"] = max(pet.stats.get("max_level", 1), pet.level)
        pet.stats["happiness_max"] = max(pet.stats.get("happiness_max", 0), int(pet.happiness))

        pet._check_achievements()
        pet._clamp_stats()
        return pet
