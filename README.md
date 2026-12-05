# My Capybara

**Версія 1.1.0**

Віртуальний улюбленець-капібара на **KivyMD**. Годуй, доглядай, грай у міні‑гру,
купуй корону, відкривай досягнення. Гра українською + англійською.

## Можливості

- **Потреби в реальному часі**: ситість / енергія / щастя повільно спадають.
- **Сон**: поки капібара спить, енергія відновлюється поступово; авто‑пробудження.
- **Хвороба занедбання** і лікування.
- **Міні‑гра «Де сховане яблуко?»**: 2–4 кущі, 3 рівні складності, прогресивна нагорода.
- **Магазин**: їжа, ліки, енергетик, Золота Корона (VIP x2).
- **Економіка**: монети, XP/рівні, щоденний бонус зі серією, денний ліміт.
- **Досягнення** + **статистика**.
- **Налаштування**: звук on/off + гучність, світла/темна тема, UK/EN, перейменування, скидання.
- **Звук** на `pygame` + **надійне збереження**: `user_data_dir`, атомарний запис + `.bak`, `schema_version`, міграція, clamping.
- **Android** (buildozer) + **CI** (тести + збірка APK).

## Структура

```
main.py          KivyMD‑застосунок, екрани, зв'язок з моделлю
capybara.kv      UI‑розмітка
pet.py           чиста модель улюбленця + економіка (без Kivy) + серіалізація
persistence.py   SaveManager: надійне збереження + міграція
sound.py         SoundManager на pygame.mixer + тихий фолбек
i18n.py          локалізація UK/EN
tests/           pytest
assets/          спрайти, фони, звуки
buildozer.spec   пакетація під Android
```

## Запуск (десктоп)

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

## Тести

```bash
.venv/bin/pip install -r requirements-dev.txt
KIVY_AUDIO=silent SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -m pytest -q
```

## Android (APK)

```bash
buildozer -v android debug
```

або запусти **CI → Build Android APK** у GitHub Actions.

Збереження лежать у `user_data_dir` (`save_data.json` + `settings.json`), не у теці програми.

## Ліцензія

MIT. Код без коментарів. Капібари всередині — з любов'ю. 🧡
