import os
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

BOT_TOKEN = (os.getenv("BOT_TOKEN") or "").strip()
if not BOT_TOKEN:
    raise RuntimeError(
        "BOT_TOKEN не найден. Проверь, что рядом с f1.py есть файл .env "
        "со строкой BOT_TOKEN=... или переменная задана в окружении."
    )

CACHE_DIR = os.path.join(BASE_DIR, "cache")
LOG_FILE = os.path.join(BASE_DIR, "bot.log")
LOCK_PATH = os.path.join(BASE_DIR, ".f1_bot.lock")

DEFAULT_SEASON = 2026
AVAILABLE_SEASONS = (2026, 2027)

# Москва — UTC+3 круглый год (без перехода на летнее/зимнее время)
MOSCOW_OFFSET = timedelta(hours=3)
WEEKDAYS_RU = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")

# Флаги стран Гран-при (для /weekend и /calendar)
COUNTRY_FLAGS = {
    "Australia": "🇦🇺",
    "China": "🇨🇳",
    "Japan": "🇯🇵",
    "Bahrain": "🇧🇭",
    "Saudi Arabia": "🇸🇦",
    "USA": "🇺🇸",
    "United States": "🇺🇸",
    "Italy": "🇮🇹",
    "Emilia Romagna": "🇮🇹",
    "Monaco": "🇲🇨",
    "Canada": "🇨🇦",
    "Spain": "🇪🇸",
    "Austria": "🇦🇹",
    "Great Britain": "🇬🇧",
    "United Kingdom": "🇬🇧",
    "Hungary": "🇭🇺",
    "Belgium": "🇧🇪",
    "Netherlands": "🇳🇱",
    "Azerbaijan": "🇦🇿",
    "Singapore": "🇸🇬",
    "Mexico": "🇲🇽",
    "Brazil": "🇧🇷",
    "Qatar": "🇶🇦",
    "Abu Dhabi": "🇦🇪",
    "UAE": "🇦🇪",
    "United Arab Emirates": "🇦🇪",
    "Portugal": "🇵🇹",
    "France": "🇫🇷",
    "Germany": "🇩🇪",
    "Turkey": "🇹🇷",
    "Russia": "🇷🇺",
    "South Africa": "🇿🇦",
}

# Флаги пилотов — по фамилии (нижний регистр)
DRIVER_FLAGS = {
    "antonelli": "🇮🇹",
    "hamilton": "🇬🇧",
    "russell": "🇬🇧",
    "leclerc": "🇲🇨",
    "norris": "🇬🇧",
    "verstappen": "🇳🇱",
    "piastri": "🇦🇺",
    "hadjar": "🇫🇷",
    "lawson": "🇳🇿",
    "gasly": "🇫🇷",
    "lindblad": "🇬🇧",
    "colapinto": "🇦🇷",
    "bearman": "🇬🇧",
    "bortoleto": "🇧🇷",
    "sainz": "🇪🇸",
    "albon": "🇹🇭",
    "ocon": "🇫🇷",
    "alonso": "🇪🇸",
    "stroll": "🇨🇦",
    "bottas": "🇫🇮",
    "tsunoda": "🇯🇵",
    "hirakawa": "🇯🇵",
    # Вариации с диакритикой для API
    "hulkenberg": "🇩🇪",
    "hülkenberg": "🇩🇪",
    "perez": "🇲🇽",
    "pérez": "🇲🇽",
    "camara": "🇧🇷",
    "câmara": "🇧🇷",
}

# Флаги команд — по стране базирования (для кубка конструкторов)
CONSTRUCTOR_FLAGS = {
    "Mercedes": "🇩🇪",
    "Ferrari": "🇮🇹",
    "Red Bull": "🇦🇹",
    "McLaren": "🇬🇧",
    "Aston Martin": "🇬🇧",
    "Alpine F1 Team": "🇫🇷",
    "Williams": "🇬🇧",
    "RB F1 Team": "🇮🇹",
    "Haas F1 Team": "🇺🇸",
    "Audi": "🇩🇪",
    "Cadillac F1 Team": "🇺🇸",
}
