import asyncio
import logging
import os
import sys
import socket
import urllib.request
if os.name == 'nt':
    import msvcrt
else:
    import fcntl
import traceback
import fastf1
import pandas as pd
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    BotCommand,
)
from fastf1.ergast import Ergast

# Базовая директория скрипта (чтобы Task Scheduler всегда видел .env и cache)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# --- Защита от повторного запуска ---
# Если бот уже работает (например, забыли закрыть предыдущую копию),
# эта копия сразу завершится вместо того, чтобы плодить дубли,
# которые начинают конкурировать за один и тот же Telegram-токен.
_LOCK_PATH = os.path.join(BASE_DIR, '.f1_bot.lock')
_lock_file = open(_LOCK_PATH, 'a+')
try:
    _lock_file.seek(0)
    if os.name == 'nt':
        msvcrt.locking(_lock_file.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        fcntl.flock(_lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
except (OSError, PermissionError):
    sys.stderr.write("Бот уже запущен (обнаружен работающий процесс f1.py). Выход.\n")
    sys.exit(1)
# _lock_file держим открытым на весь срок жизни процесса — как только
# процесс завершится (в т.ч. аварийно), ОС сама снимет блокировку.

load_dotenv(os.path.join(BASE_DIR, '.env'))

ergast = Ergast()

LOG_FILE = os.path.join(BASE_DIR, 'bot.log')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

CACHE_DIR = os.path.join(BASE_DIR, 'cache')
if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)
fastf1.Cache.enable_cache(CACHE_DIR)

TOKEN = (os.getenv("BOT_TOKEN") or "").strip()
if not TOKEN:
    raise RuntimeError("BOT_TOKEN не найден. Проверь, что рядом с f1.py есть файл .env со строкой BOT_TOKEN=...")

SEASON = 2026

dp = Dispatcher()

# Флаги стран Гран-при (для /weekend и /calendar)
COUNTRY_FLAGS = {
    'Australia': '🇦🇺', 'China': '🇨🇳', 'Japan': '🇯🇵', 'Bahrain': '🇧🇭',
    'Saudi Arabia': '🇸🇦', 'USA': '🇺🇸', 'United States': '🇺🇸',
    'Italy': '🇮🇹', 'Emilia Romagna': '🇮🇹', 'Monaco': '🇲🇨', 'Canada': '🇨🇦',
    'Spain': '🇪🇸', 'Austria': '🇦🇹', 'Great Britain': '🇬🇧', 'United Kingdom': '🇬🇧',
    'Hungary': '🇭🇺', 'Belgium': '🇧🇪', 'Netherlands': '🇳🇱', 'Azerbaijan': '🇦🇿',
    'Singapore': '🇸🇬', 'Mexico': '🇲🇽', 'Brazil': '🇧🇷', 'Qatar': '🇶🇦',
    'Abu Dhabi': '🇦🇪', 'UAE': '🇦🇪', 'United Arab Emirates': '🇦🇪', 'Portugal': '🇵🇹', 'France': '🇫🇷',
    'Germany': '🇩🇪', 'Turkey': '🇹🇷', 'Russia': '🇷🇺', 'South Africa': '🇿🇦',
}

# Флаги пилотов текущего состава 2026 — по фамилии (нижний регистр)
DRIVER_FLAGS = {
    'antonelli': '🇮🇹', 'hamilton': '🇬🇧', 'russell': '🇬🇧', 'leclerc': '🇲🇨',
    'norris': '🇬🇧', 'verstappen': '🇳🇱', 'piastri': '🇦🇺', 'hadjar': '🇫🇷',
    'lawson': '🇳🇿', 'gasly': '🇫🇷', 'lindblad': '🇬🇧', 'colapinto': '🇦🇷',
    'bearman': '🇬🇧', 'bortoleto': '🇧🇷', 'sainz': '🇪🇸', 'albon': '🇹🇭',
    'ocon': '🇫🇷', 'alonso': '🇪🇸', 'stroll': '🇨🇦', 'bottas': '🇫🇮',
    'tsunoda': '🇯🇵', 'hirakawa': '🇯🇵',

    # Добавляем вариации с оригинальными символами для API
    'hulkenberg': '🇩🇪', 'hülkenberg': '🇩🇪',
    'perez': '🇲🇽', 'pérez': '🇲🇽',
    'camara': '🇧🇷', 'câmara': '🇧🇷',
}

# Флаги команд — по стране базирования (для кубка конструкторов)
CONSTRUCTOR_FLAGS = {
    'Mercedes': '🇩🇪', 'Ferrari': '🇮🇹', 'Red Bull': '🇦🇹', 'McLaren': '🇬🇧',
    'Aston Martin': '🇬🇧', 'Alpine F1 Team': '🇫🇷', 'Williams': '🇬🇧',
    'RB F1 Team': '🇮🇹', 'Haas F1 Team': '🇺🇸', 'Audi': '🇩🇪',
    'Cadillac F1 Team': '🇺🇸',
}

# Москва — UTC+3 круглый год (без перехода на летнее/зимнее время)
MOSCOW_OFFSET = timedelta(hours=3)

WEEKDAYS_RU = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

# расписание сезона грузим один раз и держим в памяти
_schedule_cache = None


def get_schedule():
    global _schedule_cache
    if _schedule_cache is None:
        _schedule_cache = fastf1.get_event_schedule(SEASON, include_testing=False)
    return _schedule_cache


def get_flag(country: str) -> str:
    return COUNTRY_FLAGS.get(country, '🏁')


def get_driver_flag(surname: str) -> str:
    return DRIVER_FLAGS.get(str(surname).strip().lower(), '🏁')


def get_constructor_flag(team_name: str) -> str:
    return CONSTRUCTOR_FLAGS.get(team_name, '🏁')


def format_time(td):
    if pd.isna(td):
        return None
    total_seconds = td.total_seconds()
    hours = int(total_seconds // 3600)
    minutes = int((total_seconds % 3600) // 60)
    seconds = total_seconds % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:06.3f}"
    return f"{minutes}:{seconds:06.3f}"


def get_driver_best_q_time(row):
    for q_stage in ['Q3', 'Q2', 'Q1']:
        if q_stage in row and pd.notna(row[q_stage]):
            t_str = format_time(row[q_stage])
            if t_str:
                return f"{t_str} ({q_stage})"
    return "без времени"


def format_session_results(session):
    results = session.results
    text = f"🏁 {session.name} — {session.event['EventName']} {SEASON}\n\n"

    is_quali = any(col in results.columns and results[col].notna().any() for col in ['Q1', 'Q2', 'Q3'])

    for _, row in results.iterrows():
        pos = int(row['Position']) if pd.notna(row.get('Position')) else "—"
        number = row['DriverNumber'] if pd.notna(row.get('DriverNumber')) else "?"
        driver_name = row['FullName'] if pd.notna(row.get('FullName')) else row.get('Abbreviation', '?')
        team_name = row['TeamName'] if pd.notna(row.get('TeamName')) else "N/A"
        flag = get_driver_flag(row.get('LastName', ''))

        if is_quali:
            time_str = get_driver_best_q_time(row)
        else:
            time_val = row.get('Time')
            status = row.get('Status', '')
            if pd.notna(time_val):
                time_str = format_time(time_val) or (status if status else '—')
            else:
                time_str = status if status else '—'

        text += f"{pos}. {flag} {driver_name} #{number} ({team_name}) — `{time_str}`\n"

    return text


def format_driver_standings(season):
    result = ergast.get_driver_standings(season=season)
    df = result.content[0]

    text = f"👤 Личный зачёт пилотов — {season}\n\n"
    for _, row in df.iterrows():
        pos = row['position']
        flag = get_driver_flag(row.get('familyName', ''))
        name = f"{row['givenName']} {row['familyName']}"
        points = row['points']
        team = row['constructorNames'][0] if row['constructorNames'] else "N/A"

        text += f"{pos}. {flag} {name} ({team}) — `{points} очк.`\n"

    return text


def format_constructor_standings(season):
    result = ergast.get_constructor_standings(season=season)
    df = result.content[0]

    text = f"🏆 Кубок конструкторов — {season}\n\n"
    for _, row in df.iterrows():
        pos = row['position']
        team = row['constructorName']
        flag = get_constructor_flag(team)
        points = row['points']

        text += f"{pos}. {flag} {team} — `{points} очк.`\n"

    return text


def build_weekends_keyboard():
    schedule = get_schedule()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    row = []
    for _, event in schedule.iterrows():
        round_num = int(event['RoundNumber'])
        flag = get_flag(event['Country'])
        event_date = event['EventDate']

        if pd.notna(event_date) and event_date < now:
            label = f"{flag} {event['EventName']}"
        else:
            label = f"{flag} {event['EventName']} 🔜"

        row.append(InlineKeyboardButton(text=label, callback_data=f"wknd:{round_num}"))
        if len(row) == 2:
            kb.inline_keyboard.append(row)
            row = []
    if row:
        kb.inline_keyboard.append(row)
    return kb


def format_weekend_schedule(event) -> str:
    """Форматирует расписание всех сессий уикенда по времени Москвы (UTC+3)."""
    event_name = event['EventName']
    flag = get_flag(event['Country'])
    lines = [f"{flag} {event_name}"]

    has_sessions = False
    for i in range(1, 6):
        name = event.get(f'Session{i}')
        if pd.isna(name) or not name:
            continue
        has_sessions = True
        utc_dt = event.get(f'Session{i}DateUtc')
        if utc_dt is None or pd.isna(utc_dt):
            lines.append(f"🏁 {name}\nТочное время пока неизвестно")
        else:
            local_dt = utc_dt + MOSCOW_OFFSET
            weekday = WEEKDAYS_RU[local_dt.weekday()]
            lines.append(
                f"🏁 {name}\n"
                f"📅 {local_dt.strftime('%d.%m.%Y')} ({weekday}) • 🕐 {local_dt.strftime('%H:%M')} МСК"
            )

    if not has_sessions:
        lines.append("❌ Расписание сессий пока недоступно.")

    return "\n\n".join(lines)


def build_calendar_gp_keyboard():
    schedule = get_schedule()
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    row = []
    for _, event in schedule.iterrows():
        round_num = int(event['RoundNumber'])
        flag = get_flag(event['Country'])
        label = f"{flag} {event['EventName']}"
        row.append(InlineKeyboardButton(text=label, callback_data=f"calgp:{round_num}"))
        if len(row) == 2:
            kb.inline_keyboard.append(row)
            row = []
    if row:
        kb.inline_keyboard.append(row)
    return kb


def build_calendar_back_to_gp_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 К списку Гран-при", callback_data="calback:gp")],
    ])


def build_sessions_keyboard(round_num):
    schedule = get_schedule()
    event = schedule[schedule['RoundNumber'] == round_num].iloc[0]
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    for i in range(1, 6):
        name = event.get(f'Session{i}')
        if pd.notna(name) and name:
            kb.inline_keyboard.append([InlineKeyboardButton(text=name, callback_data=f"sess:{round_num}:{i}")])
    kb.inline_keyboard.append([InlineKeyboardButton(text="🔙 К списку Гран-при", callback_data="wkback:gp")])
    return kb


def build_weekend_back_to_sessions_keyboard(round_num):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 К сессиям этапа", callback_data=f"wkback:sess:{round_num}")],
        [InlineKeyboardButton(text="🏁 К списку Гран-при", callback_data="wkback:gp")],
    ])
    return kb


# постоянная клавиатура снизу экрана
main_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🏁 Уикенд"), KeyboardButton(text="📅 Календарь")],
        [KeyboardButton(text="👤 Пилоты"), KeyboardButton(text="🏗 Конструкторы")],
    ],
    resize_keyboard=True
)


@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "🏎 F1 Bot запущен!\n\nВыбери, что интересует:",
        reply_markup=main_menu_kb,
        parse_mode="Markdown"
    )


@dp.message(Command("weekend"))
@dp.message(F.text == "🏁 Уикенд")
async def cmd_weekend(message: Message):
    status_msg = await message.answer("⏳ Загружаю календарь сезона...")
    try:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, get_schedule)
        kb = build_weekends_keyboard()
        await status_msg.edit_text(f"Выбери Гран-при сезона {SEASON}:", reply_markup=kb)
    except Exception:
        logger.error(traceback.format_exc())
        await status_msg.edit_text("❌ Не удалось загрузить календарь сезона.")


@dp.message(Command("calendar"))
@dp.message(F.text == "📅 Календарь")
async def cmd_calendar(message: Message):
    status_msg = await message.answer("⏳ Загружаю календарь сезона...")
    try:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, get_schedule)
        kb = build_calendar_gp_keyboard()
        await status_msg.edit_text(f"Выбери Гран-при сезона {SEASON}:", reply_markup=kb)
    except Exception:
        logger.error(traceback.format_exc())
        await status_msg.edit_text("❌ Не удалось загрузить календарь сезона.")


@dp.message(Command("drivers"))
@dp.message(F.text == "👤 Пилоты")
async def cmd_drivers_standings(message: Message):
    status_msg = await message.answer("⏳ Загружаю личный зачёт...")
    try:
        loop = asyncio.get_running_loop()
        text = await loop.run_in_executor(None, format_driver_standings, SEASON)

        if len(text) > 4000:
            for i in range(0, len(text), 4000):
                await message.answer(text[i:i + 4000], parse_mode="Markdown")
            await status_msg.delete()
        else:
            await status_msg.edit_text(text, parse_mode="Markdown")

    except Exception:
        logger.error(traceback.format_exc())
        await status_msg.edit_text("❌ Не удалось загрузить личный зачёт.")


@dp.message(Command("constructors"))
@dp.message(F.text == "🏗 Конструкторы")
async def cmd_constructors_standings(message: Message):
    status_msg = await message.answer("⏳ Загружаю кубок конструкторов...")
    try:
        loop = asyncio.get_running_loop()
        text = await loop.run_in_executor(None, format_constructor_standings, SEASON)

        if len(text) > 4000:
            for i in range(0, len(text), 4000):
                await message.answer(text[i:i + 4000], parse_mode="Markdown")
            await status_msg.delete()
        else:
            await status_msg.edit_text(text, parse_mode="Markdown")

    except Exception:
        logger.error(traceback.format_exc())
        await status_msg.edit_text("❌ Не удалось загрузить кубок конструкторов.")


async def show_calendar_gp_list(message):
    kb = build_calendar_gp_keyboard()
    await message.edit_text(f"Выбери Гран-при сезона {SEASON}:", reply_markup=kb)


async def show_calendar_weekend_schedule(message, round_num):
    schedule = get_schedule()
    event = schedule[schedule['RoundNumber'] == round_num].iloc[0]
    text = format_weekend_schedule(event)
    kb = build_calendar_back_to_gp_keyboard()
    await message.edit_text(text, reply_markup=kb)


@dp.callback_query(F.data == "calback:gp")
async def on_calendar_back(callback: CallbackQuery):
    await show_calendar_gp_list(callback.message)
    await callback.answer()


@dp.callback_query(F.data.startswith("calgp:"))
async def on_calendar_gp_selected(callback: CallbackQuery):
    round_num = int(callback.data.split(":")[1])
    await show_calendar_weekend_schedule(callback.message, round_num)
    await callback.answer()


async def show_weekend_gp_list(message):
    kb = build_weekends_keyboard()
    await message.edit_text(f"Выбери Гран-при сезона {SEASON}:", reply_markup=kb)


async def show_weekend_sessions(message, round_num):
    kb = build_sessions_keyboard(round_num)
    schedule = get_schedule()
    event_name = schedule[schedule['RoundNumber'] == round_num].iloc[0]['EventName']
    await message.edit_text(f"{event_name} — выбери сессию:", reply_markup=kb)


@dp.callback_query(F.data.startswith("wkback:"))
async def on_weekend_back(callback: CallbackQuery):
    parts = callback.data.split(":")
    if parts[1] == "gp":
        await show_weekend_gp_list(callback.message)
    elif parts[1] == "sess":
        round_num = int(parts[2])
        await show_weekend_sessions(callback.message, round_num)
    await callback.answer()


@dp.callback_query(F.data.startswith("wknd:"))
async def on_weekend_selected(callback: CallbackQuery):
    round_num = int(callback.data.split(":")[1])
    await show_weekend_sessions(callback.message, round_num)
    await callback.answer()


@dp.callback_query(F.data.startswith("sess:"))
async def on_session_selected(callback: CallbackQuery):
    _, round_str, sess_num_str = callback.data.split(":")
    round_num, sess_num = int(round_str), int(sess_num_str)

    await callback.message.edit_text("⏳ Скачиваю данные сессии...")
    await callback.answer()

    kb = build_weekend_back_to_sessions_keyboard(round_num)

    try:
        loop = asyncio.get_running_loop()

        def fetch():
            session = fastf1.get_session(SEASON, round_num, sess_num)
            session.load()
            return session

        session = await loop.run_in_executor(None, fetch)

        if session.results is None or session.results.empty:
            await callback.message.edit_text("❌ Результаты для этой сессии ещё не опубликованы.", reply_markup=kb)
            return

        text = format_session_results(session)

        if len(text) > 4000:
            await callback.message.edit_text(text[:4000], parse_mode="Markdown")
            chunks = [text[i:i + 4000] for i in range(4000, len(text), 4000)]
            for chunk in chunks[:-1]:
                await callback.message.answer(chunk, parse_mode="Markdown")
            if chunks:
                await callback.message.answer(chunks[-1], parse_mode="Markdown", reply_markup=kb)
            else:
                await callback.message.answer("⬇️", reply_markup=kb)
        else:
            await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=kb)

    except Exception:
        logger.error(traceback.format_exc())
        await callback.message.edit_text("❌ Ошибка при получении данных сессии.", reply_markup=kb)


def create_bot() -> Bot:
    session = AiohttpSession()
    # Принудительно используем только IPv4
    session._connector_init["family"] = socket.AF_INET
    return Bot(token=TOKEN, session=session)


async def start_health_server():
    port = os.getenv("PORT")
    if not port:
        return None
    from aiohttp import web

    async def handle(_request):
        return web.Response(text="OK")

    app = web.Application()
    app.router.add_get("/", handle)
    app.router.add_get("/health", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(port))
    await site.start()
    logger.info(f"Health-check сервер запущен на порту {port}")
    return runner


async def main():
    health_runner = await start_health_server()
    try:
        while True:
            bot = create_bot()
            try:
                logger.info("Подключение к серверам Telegram...")
                await bot.set_my_commands([
                    BotCommand(command="weekend", description="Выбрать Гран-при и сессию"),
                    BotCommand(command="calendar", description="Календарь сезона"),
                    BotCommand(command="drivers", description="Личный зачёт пилотов"),
                    BotCommand(command="constructors", description="Кубок конструкторов"),
                ])
                logger.info("Бот успешно запущен и готов к работе!")
                # polling_timeout=10 не дает VPN-клиенту разрывать соединение по простою
                await dp.start_polling(bot, polling_timeout=10)
                logger.warning("Опрос Telegram завершился. Переподключение через 5 секунд...")
            except Exception as e:
                logger.warning(f"Ошибка связи с Telegram ({e}). Повтор через 5 секунд...")
            finally:
                try:
                    await bot.session.close()
                except Exception:
                    pass
            await asyncio.sleep(5)
    finally:
        if health_runner is not None:
            await health_runner.cleanup()

if __name__ == "__main__":
    asyncio.run(main())