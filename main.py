from kivymd.app import MDApp
from pathlib import Path
from kivymd.uix.label import MDLabel
from kivy.core.window import Window
from kivy.lang import Builder
from kivymd.uix.screen import MDScreen
from kivy.properties import NumericProperty, StringProperty, ListProperty, BooleanProperty
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
import random
import json

BASE = Path(__file__).resolve().parent
SAVE_FILE = BASE / 'save_data.json'

class HomeScreen(MDScreen):
    pass

class ShopScreen(MDScreen):
    pass

class GameScreen(MDScreen):
    status_text = StringProperty("Обери кущик, де сховане яблуко! 🍎")
    box1_img = StringProperty("")
    box2_img = StringProperty("")
    box3_img = StringProperty("")
    box1_icon = StringProperty("help-circle-outline")
    box2_icon = StringProperty("help-circle-outline")
    box3_icon = StringProperty("help-circle-outline")
    game_over = BooleanProperty(False)
    winning_box = NumericProperty(1)

    def on_enter(self):
        self.restart_game()

    def restart_game(self):
        self.winning_box = random.randint(1, 3)
        self.box1_img = ""
        self.box2_img = ""
        self.box3_img = ""
        self.box1_icon = "help-circle-outline"
        self.box2_icon = "help-circle-outline"
        self.box3_icon = "help-circle-outline"
        self.status_text = "Яблуко сховано! Де воно? (1, 2 чи 3)"
        self.game_over = False

    def choose_box(self, num):
        if self.game_over:
            return

        app = MDApp.get_running_app()
        if self.winning_box == 1:
            self.box1_img = "assets/apple.png"
            self.box1_icon = ""
        elif self.winning_box == 2:
            self.box2_img = "assets/apple.png"
            self.box2_icon = ""
        elif self.winning_box == 3:
            self.box3_img = "assets/apple.png"
            self.box3_icon = ""

        if num == self.winning_box:
            reward = 20 if app.has_crown else 10
            app.coins += reward
            app.happiness = min(100, app.happiness + 15)
            app.energy = max(0, app.energy - 5)
            app.fullness = max(0, app.fullness - 10)
            app.wake_up()
            app.pet_state = 'walk'
            app.walk_target_x = max(0.22, min(0.78, app.pet_x + 0.1))
            app.pet_facing = '_r' if app.walk_target_x > app.pet_x else ''
            app.update_pet_image()
            app.play_sound('win')
            bonus_str = " (👑 VIP x2!)" if app.has_crown else ""
            self.status_text = f"🎉 Ура! Ти вгадав! (+{reward} 🪙{bonus_str}, +15 ❤️)"
            app.message = f"{app.pet_name} у захваті від твоєї перемоги! (+{reward} монет)"
        else:
            if num == 1:
                self.box1_icon = "close-circle-outline"
            elif num == 2:
                self.box2_icon = "close-circle-outline"
            elif num == 3:
                self.box3_icon = "close-circle-outline"
            self.status_text = "😅 Пусто! Яблучко було в іншій схованці."
            app.energy = max(0, app.energy - 3)
            app.fullness = max(0, app.fullness - 5)
            app.wake_up()
            app.pet_state = 'sit'
            app.update_pet_image()
            Clock.schedule_once(app.finish_action, 1.5)
            app.message = f"Не вгадали, але {app.pet_name} весело побігав!"

        self.game_over = True
        app.save_game()


class CapybaraApp(MDApp):
    pet_name = StringProperty("Markovski")
    coins = NumericProperty(15)
    happiness = NumericProperty(100)
    energy = NumericProperty(70)
    fullness = NumericProperty(60)
    apples = NumericProperty(3)
    watermelons = NumericProperty(1)
    has_crown = BooleanProperty(False)
    message = StringProperty("Привіт! Я капібара!")
    shop_message = StringProperty("Обирай смаколики для капібари!")
    pet_state = StringProperty('idle')
    pet_facing = StringProperty('')
    pet_x = NumericProperty(0.5)
    walk_target_x = NumericProperty(0.5)
    frame_index = NumericProperty(0)
    pet_source = StringProperty(
        str(BASE / 'assets' / 'capy_idle_0.png')
    )
    sounds = {}

    def build(self):
        self.title = 'My Virtual Pet — урок 1'
        self.theme_cls.primary_palette = 'Green'
        self.theme_cls.primary_hue = '800'
        self.theme_cls.theme_style = 'Light'
        self.theme_cls.material_style = 'M3'
        self.load_game()
        self.load_sounds()
        Clock.schedule_interval(self.update_animation, 0.18)
        Clock.schedule_interval(self.update_movement, 0.05)
        Clock.schedule_interval(self.auto_save, 10)

    def load_sounds(self):
        self.sounds = {
            'click': SoundLoader.load(str(BASE / 'assets' / 'sounds' / 'click.wav')),
            'eat': SoundLoader.load(str(BASE / 'assets' / 'sounds' / 'eat.wav')),
            'buy': SoundLoader.load(str(BASE / 'assets' / 'sounds' / 'buy.wav')),
            'win': SoundLoader.load(str(BASE / 'assets' / 'sounds' / 'win.wav'))
        }

    def play_sound(self, name):
        sound = self.sounds.get(name)
        if sound:
            sound.play()

    def auto_save(self, dt):
        self.save_game()

    def on_stop(self):
        self.save_game()

    def load_game(self):
        if not SAVE_FILE.exists():
            return
        try:
            with open(SAVE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.coins = data.get('coins', self.coins)
            self.happiness = data.get('happiness', self.happiness)
            self.energy = data.get('energy', self.energy)
            self.fullness = data.get('fullness', self.fullness)
            self.apples = data.get('apples', self.apples)
            self.watermelons = data.get('watermelons', self.watermelons)
            self.has_crown = data.get('has_crown', self.has_crown)
            self.pet_name = data.get('pet_name', self.pet_name)
        except Exception:
            pass

    def save_game(self):
        data = {
            'coins': self.coins,
            'happiness': self.happiness,
            'energy': self.energy,
            'fullness': self.fullness,
            'apples': self.apples,
            'watermelons': self.watermelons,
            'has_crown': self.has_crown,
            'pet_name': self.pet_name
        }
        try:
            with open(SAVE_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def update_pet_image(self):
        self.pet_source = str(BASE / 'assets' / f"capy_{self.pet_state}{self.pet_facing}_{self.frame_index}.png")

    def update_animation(self, dt):
        self.frame_index = (self.frame_index + 1) % 5
        self.update_pet_image()

    def update_movement(self, dt):
        if self.pet_state == 'walk':
            dx = self.walk_target_x - self.pet_x
            if abs(dx) > 0.01:
                step = 0.007 if dx > 0 else -0.007
                self.pet_facing = '_r' if dx > 0 else ''
                self.pet_x = max(0.22, min(0.78, self.pet_x + step))
            else:
                self.pet_x = self.walk_target_x
                self.pet_state = 'idle'
                self.update_pet_image()
        elif self.pet_state == 'idle':
            if random.random() < 0.015:
                target = random.uniform(0.24, 0.76)
                if abs(target - self.pet_x) > 0.08:
                    self.walk_target_x = target
                    self.pet_facing = '_r' if target > self.pet_x else ''
                    self.pet_state = 'walk'
                    self.update_pet_image()

    def wake_up(self):
        if self.pet_state == 'sleep':
            self.pet_state = 'idle'
            self.frame_index = 0
            self.update_pet_image()

    def pet_click(self):
        self.play_sound('click')
        if self.pet_state == 'sleep':
            self.wake_up()
            self.message = f"{self.pet_name} прокинувся від твоїх пестощів! (+1 🪙)"
            self.coins += 1
            self.happiness = min(100, self.happiness + 2)
            self.save_game()
            return

        self.coins += 1
        self.happiness = min(100, self.happiness + 1)
        offset = random.choice([-0.14, 0.14])
        self.walk_target_x = max(0.22, min(0.78, self.pet_x + offset))
        self.pet_facing = '_r' if self.walk_target_x > self.pet_x else ''
        self.pet_state = 'walk'
        self.update_pet_image()
        phrases = [
            f"{self.pet_name} задоволено мурчить і гуляє! (+1 🪙)",
            f"{self.pet_name} радий твоїм пестощам! (+1 🪙)",
            f"{self.pet_name} жмуриться від щастя! (+1 🪙)"
        ]
        self.message = random.choice(phrases)
        self.save_game()

    def feed_pet(self):
        self.wake_up()
        if self.fullness >= 100:
            self.message = f"{self.pet_name} вже ситий і більше не хоче!"
            return

        if self.watermelons > 0 and self.apples == 0:
            self.watermelons -= 1
            self.fullness = min(100, self.fullness + 45)
            self.happiness = min(100, self.happiness + 15)
            self.pet_state = 'sit'
            self.frame_index = 0
            self.update_pet_image()
            Clock.schedule_once(self.finish_action, 1.8)
            self.message = f"{self.pet_name} поласував кавуном! (-1 🍉, лишилось: {self.watermelons})"
            self.play_sound('eat')
            self.save_game()
        elif self.apples > 0:
            self.apples -= 1
            self.fullness = min(100, self.fullness + 20)
            self.energy = max(0, self.energy - 3)
            self.pet_state = 'sit'
            self.frame_index = 0
            self.update_pet_image()
            Clock.schedule_once(self.finish_action, 1.8)
            self.message = f"{self.pet_name} хрумко з'їв яблучко! (-1 🍎, лишилось: {self.apples})"
            self.play_sound('eat')
            self.save_game()
        else:
            self.message = "Їжа закінчилась! Завітай у магазин 🛒"

    def finish_action(self, dt):
        if self.pet_state in ('sit', 'walk'):
            self.pet_state = 'idle'
            self.update_pet_image()

    def play_pet(self):
        self.wake_up()
        self.go_to_game()

    def sleep_pet(self):
        if self.energy >= 100:
            self.message = f"{self.pet_name} не хоче спати, повно сил!"
            return

        self.energy = min(100, self.energy + 40)
        self.fullness = max(0, self.fullness - 15)
        self.pet_state = 'sleep'
        self.frame_index = 0
        self.update_pet_image()
        self.message = f"{self.pet_name} влігся на підлогу і солодко спить... Zzz 💤 (+40 енергії)"
        self.save_game()

    def buy_item(self, item_type):
        if item_type == 'apple':
            price = 5
            if self.coins < price:
                self.shop_message = "Недостатньо монет на яблучко! 🍎"
                return
            self.coins -= price
            self.apples += 1
            self.shop_message = f"Куплено яблучко! (-{price} 🪙). Всього: {self.apples} шт."
            self.message = f"{self.pet_name} чекає на соковите яблучко!"
            self.play_sound('buy')
            self.save_game()

        elif item_type == 'watermelon':
            price = 15
            if self.coins < price:
                self.shop_message = "Недостатньо монет на кавун! 🍉"
                return
            self.coins -= price
            self.watermelons += 1
            self.shop_message = f"Куплено кавун! (-{price} 🪙). Всього: {self.watermelons} шт."
            self.message = f"{self.pet_name} стрибає від радості, бо обожнює кавуни!"
            self.play_sound('buy')
            self.save_game()

        elif item_type == 'energy':
            price = 10
            if self.coins < price:
                self.shop_message = "Недостатньо монет на напій! ☕"
                return
            if self.energy >= 100:
                self.shop_message = f"{self.pet_name} і так сповнений сил!"
                return
            self.coins -= price
            self.energy = min(100, self.energy + 35)
            self.shop_message = f"Випито енергетик! (-{price} 🪙, +35 енергії)"
            self.message = f"{self.pet_name} зарядився енергією і готовий до гри!"
            self.play_sound('buy')
            self.save_game()

        elif item_type == 'crown':
            price = 50
            if self.has_crown:
                self.shop_message = "У тебе вже є Золота Корона! 👑"
                return
            if self.coins < price:
                self.shop_message = "На корону треба 50 монет! Назбирай ще трохи 🪙"
                return
            self.coins -= price
            self.has_crown = True
            self.happiness = 100
            self.shop_message = "👑 Вітаємо! Куплено Золоту Корону!"
            self.message = f"Вау! {self.pet_name} тепер справжній король у короні! 👑"
            self.play_sound('buy')
            self.save_game()

    def go_to_game(self):
        if self.energy < 5:
            self.message = f"{self.pet_name} втомився і не має сил грати! Поспи трохи."
            return
        self.root.ids.screens.current = 'game'

    def go_to_home(self):
        self.root.ids.screens.current = 'home'

    def go_to_shop(self):
        self.root.ids.screens.current = 'shop'


if __name__ == '__main__':
    CapybaraApp().run()
