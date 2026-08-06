import asyncio
import logging
import os
import traceback
import fastf1
import pandas as pd
from datetime import datetime, timezone
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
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

load_dotenv()

ergast = Ergast()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

if not os.path.exists('cache'):
    os.makedirs('cache')
fastf1.Cache.enable_cache('cache')

TOKEN = os.getenv("BOT_TOKEN")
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
    'Abu Dhabi': '🇦🇪', 'UAE': '🇦🇪', 'Portugal': '🇵🇹', 'France': '🇫🇷',
    'Germany': '🇩🇪', 'Turkey': '🇹🇷', 'Russia': '🇷🇺', 'South Africa': '🇿🇦',
}

# Флаги пилотов текущего состава 2026 — по фамилии (нижний регистр)
# Флаги пилотов текущего состава 2026 — по фамилии (нижний регистр)
DRIVER_FLAGS = {
    'antonelli': '🇮🇹', 'hamilton': '🇬🇧', 'russell': '🇬🇧', 'leclerc': '🇲🇨',
    'norris': '🇬🇧', 'verstappen': '🇳🇱', 'piastri': '🇦🇺', 'hadjar': '🇫🇷',
    'lawson': '🇳🇿', 'gasly': '🇫🇷', 'lindblad': '🇬🇧', 'colapinto': '🇦🇷',
    'bearman': '🇬🇧', 'bortoleto': '🇧🇷', 'sainz': '🇪🇸', 'albon': '🇹🇭',
    'ocon': '🇫🇷', 'alonso': '🇪🇸', 'stroll': '🇨🇦', 'bottas': '🇫🇮',
    
    # Добавляем вариации с оригинальными символами для API
    'hulkenberg': '🇩🇪', 'hülkenberg': '🇩🇪',
    'perez': '🇲🇽', 'pérez': '🇲🇽',
}

# Флаги команд — по стране базирования (для кубка конструкторов)
CONSTRUCTOR_FLAGS = {
    'Mercedes': '🇩🇪', 'Ferrari': '🇮🇹', 'Red Bull': '🇦🇹', 'McLaren': '🇬🇧',
    'Aston Martin': '🇬🇧', 'Alpine F1 Team': '🇫🇷', 'Williams': '🇬🇧',
    'RB F1 Team': '🇮🇹', 'Haas F1 Team': '🇺🇸', 'Audi': '🇩🇪',
    'Cadillac F1 Team': '🇺🇸',
}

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
    text = f"🏁 **{session.name} — {session.event['EventName']} {SEASON}**\n\n"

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

        text += f"**{pos}. {flag} {driver_name} #{number}** ({team_name}) — `{time_str}`\n"

    return text


def format_driver_standings(season):
    result = ergast.get_driver_standings(season=season)
    df = result.content[0]

    text = f"👤 **Личный зачёт пилотов — {season}**\n\n"
    for _, row in df.iterrows():
        pos = row['position']
        flag = get_driver_flag(row.get('familyName', ''))
        name = f"{row['givenName']} {row['familyName']}"
        points = row['points']
        team = row['constructorNames'][0] if row['constructorNames'] else "N/A"

        text += f"**{pos}. {flag} {name}** ({team}) — `{points} очк.`\n"

    return text


def format_constructor_standings(season):
    result = ergast.get_constructor_standings(season=season)
    df = result.content[0]

    text = f"🏆 **Кубок конструкторов — {season}**\n\n"
    for _, row in df.iterrows():
        pos = row['position']
        team = row['constructorName']
        flag = get_constructor_flag(team)
        points = row['points']

        text += f"**{pos}. {flag} {team}** — `{points} очк.`\n"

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


def build_sessions_keyboard(round_num):
    schedule = get_schedule()
    event = schedule[schedule['RoundNumber'] == round_num].iloc[0]
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    for i in range(1, 6):
        name = event.get(f'Session{i}')
        if pd.notna(name) and name:
            kb.inline_keyboard.append([InlineKeyboardButton(text=name, callback_data=f"sess:{round_num}:{i}")])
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
        "🏎 **F1 Bot запущен!**\n\nВыбери, что интересует:",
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
        schedule = await loop.run_in_executor(None, get_schedule)
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        text = f"📅 **Календарь сезона {SEASON}**\n\n"
        for _, event in schedule.iterrows():
            flag = get_flag(event['Country'])
            round_num = int(event['RoundNumber'])
            event_date = event['EventDate']  # Дата гонки (воскресенье)
            
            if pd.notna(event_date):
                # Достаем дату первой сессии (пятница) или вычитаем 2 дня от воскресенья
                session1_date = event.get('Session1Date')
                fri_date = session1_date if pd.notna(session1_date) else (event_date - pd.Timedelta(days=2))
                
                # Форматируем интервал: ДД.ММ – ДД.ММ
                date_str = f"{fri_date.strftime('%d.%m.')} – {event_date.strftime('%d.%m.')}"
            else:
                date_str = '—'

            status = "✅" if pd.notna(event_date) and event_date < now else "🔜"
            sprint_mark = " 🏃" if 'Sprint' in str(event.get('EventFormat', '')) else ""

            text += f"{status} {flag} **R{round_num}. {event['EventName']}**{sprint_mark} — {date_str}\n"

        if len(text) > 4000:
            for i in range(0, len(text), 4000):
                await message.answer(text[i:i + 4000], parse_mode="Markdown")
            await status_msg.delete()
        else:
            await status_msg.edit_text(text, parse_mode="Markdown")

    except Exception:
        logger.error(traceback.format_exc())
        await status_msg.edit_text("❌ Не удалось загрузить календарь.")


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


@dp.callback_query(F.data.startswith("wknd:"))
async def on_weekend_selected(callback: CallbackQuery):
    round_num = int(callback.data.split(":")[1])
    kb = build_sessions_keyboard(round_num)
    schedule = get_schedule()
    event_name = schedule[schedule['RoundNumber'] == round_num].iloc[0]['EventName']
    await callback.message.edit_text(f"**{event_name}** — выбери сессию:", reply_markup=kb)
    await callback.answer()


@dp.callback_query(F.data.startswith("sess:"))
async def on_session_selected(callback: CallbackQuery):
    _, round_str, sess_num_str = callback.data.split(":")
    round_num, sess_num = int(round_str), int(sess_num_str)

    await callback.message.edit_text("⏳ Скачиваю данные сессии...")
    await callback.answer()

    try:
        loop = asyncio.get_running_loop()

        def fetch():
            session = fastf1.get_session(SEASON, round_num, sess_num)
            session.load()
            return session

        session = await loop.run_in_executor(None, fetch)

        if session.results is None or session.results.empty:
            await callback.message.edit_text("❌ Результаты для этой сессии ещё не опубликованы.")
            return

        text = format_session_results(session)

        if len(text) > 4000:
            await callback.message.edit_text(text[:4000], parse_mode="Markdown")
            for i in range(4000, len(text), 4000):
                await callback.message.answer(text[i:i + 4000], parse_mode="Markdown")
        else:
            await callback.message.edit_text(text, parse_mode="Markdown")

    except Exception:
        logger.error(traceback.format_exc())
        await callback.message.edit_text("❌ Ошибка при получении данных сессии.")


async def main():
    bot = Bot(token=TOKEN)

    await bot.set_my_commands([
        BotCommand(command="weekend", description="Выбрать Гран-при и сессию"),
        BotCommand(command="calendar", description="Календарь сезона"),
        BotCommand(command="drivers", description="Личный зачёт пилотов"),
        BotCommand(command="constructors", description="Кубок конструкторов"),
    ])

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())