from __future__ import annotations

import logging
import random
from pathlib import Path
from typing import Any, Dict, List, Optional

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.properties import (
    BooleanProperty,
    DictProperty,
    NumericProperty,
    StringProperty,
)
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivymd.app import MDApp
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDIcon, MDLabel
from kivymd.uix.screen import MDScreen

from i18n import tr
from persistence import SaveManager
from pet import (
    ACHIEVEMENTS,
    GAME_HAPPY_GAIN,
    SHOP_ITEMS,
    Pet,
)
from sound import SoundManager

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("capybara")

BASE = Path(__file__).resolve().parent

ROOMS = {
    "home": BASE / "assets" / "bg.png",
    "meadow": BASE / "assets" / "game_bg.png",
}


PET_STATS_KEYS = [
    ("feeds", "stat_feeds"),
    ("pets", "stat_pets"),
    ("games_played", "stat_games_played"),
    ("games_won", "stat_games_won"),
    ("games_lost", "stat_games_lost"),
    ("sleeps", "stat_sleeps"),
    ("purchases", "stat_purchases"),
    ("coins_earned", "stat_coins_earned"),
    ("max_level", "stat_max_level"),
]

class HomeScreen(MDScreen):
    pass


class ShopScreen(MDScreen):
    def on_pre_enter(self, *args: Any) -> None:
        self.populate()

    def populate(self) -> None:
        app = MDApp.get_running_app()
        box = self.ids.get("shop_list")
        if box is None:
            return
        box.clear_widgets()
        lang = app.language
        for item in SHOP_ITEMS:
            owned = app.pet.is_owned(item.id)
            can_buy = app.pet.can_buy(item.id)

            card = MDCard(
                orientation="horizontal",
                size_hint_y=None,
                height=_dp(78),
                style="elevated",
                radius=[_dp(18)],
                padding=[_dp(10), _dp(6)],
                spacing=_dp(8),
            )

            icon = MDIcon(icon=item.icon, size_hint_x=None, width=_dp(32), pos_hint={"center_y": 0.5})
            card.add_widget(icon)

            text_col = BoxLayout(orientation="vertical", spacing=_dp(1), pos_hint={"center_y": 0.5})
            title = MDLabel(
                text=app.tr("item_" + item.id, lang),
                bold=True,
                font_style="Title",
                size_hint_y=None,
                height=_dp(24),
            )
            desc = MDLabel(
                text=app.tr("item_" + item.id + "_desc", lang),
                font_style="Body",
                size_hint_y=None,
                height=_dp(20),
            )
            text_col.add_widget(title)
            text_col.add_widget(desc)

            inv = _inventory_for(app.pet, item.id)
            if inv is not None:
                text_col.add_widget(MDLabel(
                    text=app.tr("inventory", lang, {"count": inv}),
                    font_style="Body",
                    size_hint_y=None,
                    height=_dp(18),
                ))
            card.add_widget(text_col)

            buy_btn = MDCard(
                style="filled",
                radius=[_dp(14)],
                size_hint=(None, None),
                size=(_dp(86), _dp(38)),
                pos_hint={"center_y": 0.5},
            )
            if owned:
                price_text = app.tr("owned", lang)
            else:
                price_text = f"{item.price} 🪙"
            price_label = MDLabel(text=price_text, halign="center", bold=True)
            buy_btn.add_widget(price_label)
            buy_btn.opacity = 1.0 if (can_buy or owned) else 0.5
            if can_buy:
                item_id = item.id
                buy_btn.bind(on_release=lambda *a, iid=item_id: app.buy_item(iid))
            card.add_widget(buy_btn)

            box.add_widget(card)


class GameScreen(MDScreen):
    status_text = StringProperty("")
    game_over = BooleanProperty(False)
    winning_box = NumericProperty(1)
    bushes = NumericProperty(3)
    difficulty = NumericProperty(1)

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.bush_cards: List[MDCard] = []
        self.bush_icons: List[MDIcon] = []
        self.bush_images: List[Image] = []

    def on_pre_enter(self, *args: Any) -> None:
        Clock.schedule_once(lambda dt: self.restart_game(), 0)

    def set_difficulty(self, level: int) -> None:
        self.difficulty = max(1, min(3, int(level)))
        self.restart_game()

    def restart_game(self) -> None:
        app = MDApp.get_running_app()
        self.bushes = int(self.difficulty) + 1
        self.winning_box = random.randint(1, self.bushes)
        self.game_over = False
        self.status_text = app.tr("game_hidden", app.language)
        Clock.schedule_once(lambda dt: self._build_bushes(), 0)

    def _build_bushes(self) -> None:
        app = MDApp.get_running_app()
        row = self.ids.get("bush_row")
        if row is None:
            return
        row.clear_widgets()
        self.bush_cards = []
        self.bush_icons = []
        self.bush_images = []
        for i in range(1, int(self.bushes) + 1):
            card = MDCard(
                style="elevated",
                radius=[_dp(20)],
                padding=_dp(8),
                size_hint=(1, 1),
            )
            inner = FloatLayout()
            icon = MDIcon(icon="help-circle-outline", pos_hint={"center_x": 0.5, "center_y": 0.62})
            img = Image(
                source=str(BASE / "assets" / "apple.png"),
                pos_hint={"center_x": 0.5, "center_y": 0.62},
                size_hint=(0.75, 0.75),
                fit_mode="contain",
                opacity=0,
            )
            label = MDLabel(
                text=f"{app.tr('bush', app.language)} {i}",
                pos_hint={"center_x": 0.5, "center_y": 0.16},
                halign="center",
                bold=True,
            )
            inner.add_widget(icon)
            inner.add_widget(img)
            inner.add_widget(label)
            card.add_widget(inner)
            num = i
            card.bind(on_release=lambda *a, n=num: self.choose_box(n))
            row.add_widget(card)
            self.bush_cards.append(card)
            self.bush_icons.append(icon)
            self.bush_images.append(img)

    def choose_box(self, num: int) -> None:
        if self.game_over:
            return
        app = MDApp.get_running_app()

        for idx, img in enumerate(self.bush_images):
            if idx + 1 == self.winning_box:
                img.opacity = 1
                if idx < len(self.bush_icons):
                    self.bush_icons[idx].opacity = 0

        won = num == self.winning_box
        if not won:
            chosen = num - 1
            if 0 <= chosen < len(self.bush_icons):
                self.bush_icons[chosen].icon = "close-circle-outline"
                self.bush_icons[chosen].opacity = 1
                if chosen < len(self.bush_images):
                    self.bush_images[chosen].opacity = 0

        reward = app.play_game(won, int(self.difficulty), int(self.bushes))
        lang = app.language
        if won:
            vip = app.tr("vip", lang) if app.pet.crown else ""
            self.status_text = app.tr(
                "game_win_status", lang,
                {"reward": reward, "vip": vip, "happy": GAME_HAPPY_GAIN},
            )
        else:
            self.status_text = app.tr("game_lose_status", lang)

        self.game_over = True


class SettingsScreen(MDScreen):
    def on_pre_enter(self, *args: Any) -> None:
        app = MDApp.get_running_app()
        app.reset_armed = False
        self.populate_stats()
        self.populate_achievements()

    def populate_stats(self) -> None:
        app = MDApp.get_running_app()
        box = self.ids.get("stats_box")
        if box is None:
            return
        box.clear_widgets()
        lang = app.language
        stats = app.pet.stats
        rows = [(app.tr("level", lang), str(app.pet.level))]
        rows += [(app.tr(key, lang), str(stats.get(stat, 0))) for stat, key in PET_STATS_KEYS]
        rows.append((app.tr("streak", lang), str(app.pet.streak)))
        for label, value in rows:
            box.add_widget(_kv_row(label, value))

    def populate_achievements(self) -> None:
        app = MDApp.get_running_app()
        box = self.ids.get("achievements_box")
        if box is None:
            return
        box.clear_widgets()
        lang = app.language
        for ach in ACHIEVEMENTS:
            unlocked = ach.id in app.pet.achievements
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=_dp(32), spacing=_dp(8))
            row.add_widget(MDIcon(icon="check-circle" if unlocked else "circle-outline", size_hint_x=None, width=_dp(28)))
            lbl = MDLabel(text=app.tr("ach_" + ach.id, lang), bold=unlocked)
            lbl.opacity = 1.0 if unlocked else 0.5
            row.add_widget(lbl)
            box.add_widget(row)


class CapybaraApp(MDApp):
    pet_name = StringProperty("Markovski")
    coins = NumericProperty(0)
    fullness = NumericProperty(0)
    energy = NumericProperty(0)
    happiness = NumericProperty(0)
    apples = NumericProperty(0)
    watermelons = NumericProperty(0)
    medicine = NumericProperty(0)
    crown = BooleanProperty(False)
    sleeping = BooleanProperty(False)
    sick = BooleanProperty(False)
    level = NumericProperty(1)
    xp = NumericProperty(0)
    xp_max = NumericProperty(50)
    streak = NumericProperty(0)
    daily_ready = BooleanProperty(True)
    message_key = StringProperty("greeting")
    message_params = DictProperty({"name": "Markovski"})
    shop_message_key = StringProperty("shop_sub")
    shop_message_params = DictProperty({})
    game_reward_preview = NumericProperty(10)

    language = StringProperty("uk")
    sound_enabled = BooleanProperty(True)
    volume = NumericProperty(0.8)
    dark = BooleanProperty(False)

    pet_state = StringProperty("idle")
    pet_facing = StringProperty("")
    pet_x = NumericProperty(0.5)
    walk_target_x = NumericProperty(0.5)
    frame_index = NumericProperty(0)
    pet_source = StringProperty(str(BASE / "assets" / "capy_idle_0.png"))
    room_image = StringProperty(str(BASE / "assets" / "bg.png"))
    room = StringProperty("home")

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.pet = Pet()
        self.save_manager: Optional[SaveManager] = None
        self.sound_manager: Optional[SoundManager] = None
        self.settings: Dict[str, Any] = {}
        self.reset_armed = False

    def tr(self, key: str, lang: Optional[str] = None, params: Optional[Dict[str, Any]] = None) -> str:
        return tr(key, lang or self.language, params)

    def build(self):
        self.title = self.tr("app_title")
        self.theme_cls.primary_palette = "Green"
        self.theme_cls.primary_hue = "800"
        self.theme_cls.theme_style = "Light"
        self.theme_cls.material_style = "M3"
        base = 14.0
        for style in ("Body", "Label"):
            if style in self.theme_cls.font_styles:
                for size in ("small", "medium", "large"):
                    self.theme_cls.font_styles[style][size]["font-size"] = base if size == "medium" else base - 1.0

        user_dir = Path(self.user_data_dir)
        self.save_manager = SaveManager(user_dir=user_dir, legacy_dir=BASE)
        self.pet = self.save_manager.load_pet()
        self.settings = self.save_manager.load_settings()

        self.language = self.settings.get("language", "uk")
        self.sound_enabled = self.settings.get("sound", True)
        self.volume = self.settings.get("volume", 0.8)
        self.dark = self.settings.get("theme", "Light") == "Dark"
        self.theme_cls.theme_style = "Dark" if self.dark else "Light"
        self.title = self.tr("app_title")

        self.sound_manager = SoundManager()
        self.sound_manager.set_enabled(self.sound_enabled)
        self.sound_manager.set_volume(self.volume)

        Clock.schedule_interval(self.update_animation, 0.18)
        Clock.schedule_interval(self.update_movement, 0.05)
        Clock.schedule_interval(self.needs_tick, 1.0)
        Clock.schedule_interval(self.auto_save, 10.0)

        Window.bind(on_keyboard=self._on_keyboard)

        self._sync()
        self._update_pet_image()
        return None

    def on_start(self) -> None:
        self._sync()

    def _on_keyboard(self, window, key, scancode, codepoint, modifier):
        if key == 27:
            screens = self.root.ids.get("screens") if self.root else None
            if screens is not None and screens.current != "home":
                screens.current = "home"
                return True
        return False

    def tr_lang(self) -> str:
        return self.language

    def _say_shop(self, key: str, params: Optional[Dict[str, Any]] = None) -> None:
        self.shop_message_key = key
        self.shop_message_params = params or {}

    def _sync(self) -> None:
        p = self.pet
        self.pet_name = p.name
        self.coins = p.coins
        self.fullness = int(round(p.fullness))
        self.energy = int(round(p.energy))
        self.happiness = int(round(p.happiness))
        self.apples = p.apples
        self.watermelons = p.watermelons
        self.medicine = p.medicine
        self.crown = p.crown
        self.sleeping = p.sleeping
        self.sick = p.sick
        self.level = p.level
        self.xp = p.xp
        self.xp_max = Pet.xp_for_next(p.level)
        self.streak = p.streak
        self.daily_ready = p.can_claim_daily()
        self.message_key = p.message_key
        self.message_params = dict(p.message_params)
        self.game_reward_preview = 20 if p.crown else 10
        self.room = p.room if p.room in ROOMS else "home"
        self.room_image = str(ROOMS.get(p.room, ROOMS["home"]))
        self._sync_sleep_animation()

    def _sync_sleep_animation(self) -> None:
        if self.pet.sleeping:
            if self.pet_state != "sleep":
                self.pet_state = "sleep"
                self.frame_index = 0
                self._update_pet_image()
        elif self.pet_state == "sleep":
            self.pet_state = "idle"
            self.frame_index = 0
            self._update_pet_image()

    def _save(self) -> None:
        if self.save_manager is not None:
            self.save_manager.save_pet(self.pet)

    def auto_save(self, dt: float) -> None:
        self._save()

    def on_stop(self) -> None:
        self._save()
        self._save_settings()

    def _save_settings(self) -> None:
        if self.save_manager is None:
            return
        self.settings.update({
            "sound": self.sound_enabled,
            "volume": float(self.volume),
            "theme": "Dark" if self.dark else "Light",
            "language": self.language,
        })
        self.save_manager.save_settings(self.settings)

    def play_sound(self, name: str) -> None:
        if self.sound_manager is not None:
            self.sound_manager.play(name)

    def needs_tick(self, dt: float) -> None:
        was_sick = self.pet.sick
        was_sleeping = self.pet.sleeping
        self.pet.tick(dt)
        self._sync()
        if self.pet.sick and not was_sick:
            self.play_sound("lose")
        if was_sleeping and not self.pet.sleeping:
            self.play_sound("wake")

    def _update_pet_image(self) -> None:
        self.pet_source = str(
            BASE / "assets" / f"capy_{self.pet_state}{self.pet_facing}_{self.frame_index}.png"
        )

    def update_animation(self, dt: float) -> None:
        self.frame_index = (self.frame_index + 1) % 5
        self._update_pet_image()

    def update_movement(self, dt: float) -> None:
        if self.pet.sleeping:
            return
        if self.pet_state == "walk":
            dx = self.walk_target_x - self.pet_x
            if abs(dx) > 0.01:
                step = 0.007 if dx > 0 else -0.007
                self.pet_facing = "_r" if dx > 0 else ""
                self.pet_x = max(0.22, min(0.78, self.pet_x + step))
            else:
                self.pet_x = self.walk_target_x
                self.pet_state = "idle"
                self._update_pet_image()
        elif self.pet_state == "idle":
            if random.random() < 0.015:
                target = random.uniform(0.24, 0.76)
                if abs(target - self.pet_x) > 0.08:
                    self.walk_target_x = target
                    self.pet_facing = "_r" if target > self.pet_x else ""
                    self.pet_state = "walk"
                    self._update_pet_image()

    def pet_click(self) -> None:
        was_sleeping = self.pet.sleeping
        self.pet.pet_click()
        self.play_sound("click")
        if not was_sleeping and not self.pet.sleeping and self.pet_state != "sleep":
            offset = random.choice([-0.14, 0.14])
            self.walk_target_x = max(0.22, min(0.78, self.pet_x + offset))
            self.pet_facing = "_r" if self.walk_target_x > self.pet_x else ""
            self.pet_state = "walk"
            self._update_pet_image()
        self._sync()
        self._save()

    def feed_pet(self, item: str = "apple") -> None:
        ok = self.pet.feed(item)
        if ok:
            self.play_sound("eat")
            if not self.pet.sleeping and self.pet_state != "sleep":
                self.pet_state = "sit"
                self.frame_index = 0
                self._update_pet_image()
                Clock.schedule_once(self.finish_action, 1.8)
        self._sync()
        self._save()

    def toggle_sleep(self) -> None:
        if self.pet.sleeping:
            self.pet.wake(silent=False)
            self.play_sound("wake")
        else:
            self.pet.sleep()
            self.play_sound("sleep")
        self._sync()
        self._save()

    def use_medicine(self) -> None:
        ok = self.pet.use_medicine()
        if ok:
            self.play_sound("buy")
        self._sync()
        self._save()

    def finish_action(self, dt: float) -> None:
        if self.pet_state in ("sit", "walk") and not self.pet.sleeping:
            self.pet_state = "idle"
            self._update_pet_image()

    def can_play(self) -> bool:
        return self.pet.can_play()

    def play_game(self, won: bool, difficulty: int = 1, bushes: int = 3) -> int:
        if not self.pet.can_play():
            return 0
        reward = self.pet.game_result(won, difficulty, bushes)
        self.play_sound("win" if won else "lose")
        if won and not self.pet.sleeping and self.pet_state != "sleep":
            self.pet_state = "walk"
            target = max(0.22, min(0.78, self.pet_x + 0.1))
            self.walk_target_x = target
            self.pet_facing = "_r" if target > self.pet_x else ""
            self._update_pet_image()
        self._sync()
        self._save()
        return reward

    def buy_item(self, item_id: str) -> None:
        ok = self.pet.buy(item_id)
        if ok:
            self.play_sound("buy")
        self._say_shop(self.pet.message_key, dict(self.pet.message_params))
        self._sync()
        self._save()
        screen = self.root.ids.get("screens")
        if screen is not None:
            shop = screen.get_screen("shop") if hasattr(screen, "get_screen") else None
            if shop is not None and hasattr(shop, "populate"):
                shop.populate()

    def claim_daily(self) -> None:
        reward = self.pet.claim_daily()
        if reward > 0:
            self.play_sound("daily")
        self._sync()
        self._save()

    def set_theme(self, dark: bool) -> None:
        self.dark = bool(dark)
        self.theme_cls.theme_style = "Dark" if self.dark else "Light"
        self._save_settings()

    def set_language(self, lang: str) -> None:
        self.language = lang if lang in ("uk", "en") else "uk"
        self.title = self.tr("app_title")
        self._save_settings()
        self._sync()
        self._refresh_dynamic()

    def _refresh_dynamic(self) -> None:
        screens = self.root.ids.get("screens") if self.root else None
        if screens is None:
            return
        if hasattr(screens, "get_screen"):
            shop = screens.get_screen("shop")
            if shop is not None and hasattr(shop, "populate"):
                shop.populate()
            settings = screens.get_screen("settings")
            if settings is not None:
                if hasattr(settings, "populate_stats"):
                    settings.populate_stats()
                if hasattr(settings, "populate_achievements"):
                    settings.populate_achievements()

    def toggle_language(self) -> None:
        self.set_language("en" if self.language == "uk" else "uk")

    def set_sound(self, enabled: bool) -> None:
        self.sound_enabled = bool(enabled)
        if self.sound_manager is not None:
            self.sound_manager.set_enabled(self.sound_enabled)
        self._save_settings()

    def set_volume(self, value: float) -> None:
        try:
            self.volume = max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            self.volume = 0.8
        if self.sound_manager is not None:
            self.sound_manager.set_volume(self.volume)
        self._save_settings()

    def rename_pet(self, new_name: str) -> None:
        self.pet.rename(new_name)
        self._sync()
        self._save()

    def reset_progress(self) -> None:
        if not self.reset_armed:
            self.reset_armed = True
            self._say_shop("reset_confirm")
            return
        self.reset_armed = False
        self.pet = Pet()
        self._say_shop("reset_done")
        self._sync()
        self._save()

    def set_room(self, room: str) -> None:
        self.pet.room = room if room in ROOMS else "home"
        self._sync()
        self._save()

    def go_to_game(self) -> None:
        if not self.pet.can_play():
            self.pet.say("game_cant_play")
            self._sync()
            return
        self.root.ids.screens.current = "game"

    def go_to_home(self) -> None:
        self.root.ids.screens.current = "home"

    def go_to_shop(self) -> None:
        self.root.ids.screens.current = "shop"

    def go_to_settings(self) -> None:
        self.root.ids.screens.current = "settings"


def _inventory_for(pet: Pet, item_id: str) -> Optional[int]:
    if item_id == "apple":
        return pet.apples
    if item_id == "watermelon":
        return pet.watermelons
    if item_id == "medicine":
        return pet.medicine
    return None


def _dp(value: float) -> float:
    return dp(value)


def _kv_row(label: str, value: str) -> BoxLayout:
    row = BoxLayout(orientation="horizontal", size_hint_y=None, height=_dp(28), spacing=_dp(8))
    row.add_widget(MDLabel(text=label))
    row.add_widget(MDLabel(text=value, halign="right", bold=True))
    return row





if __name__ == "__main__":
    CapybaraApp().run()
