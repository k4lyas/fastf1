import asyncio
import logging
import traceback
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.keyboards import (
    build_back_to_season_keyboard,
    build_calendar_back_to_gp_keyboard,
    build_calendar_gp_keyboard,
    build_main_menu_keyboard,
    build_season_keyboard,
    build_sessions_keyboard,
    build_weekend_back_to_sessions_keyboard,
    build_weekends_keyboard,
)
from bot.services import (
    format_constructor_standings,
    format_driver_standings,
    format_session_results,
    format_weekend_schedule,
    get_schedule,
    load_session,
)

logger = logging.getLogger(__name__)
router = Router()

ACTION_TITLES = {
    "wk": "🏁 Результаты уикенда — выбери сезон:",
    "cal": "📅 Календарь сезона — выбери год:",
    "drv": "👤 Личный зачёт пилотов — выбери сезон:",
    "con": "🏗 Кубок конструкторов — выбери сезон:",
}


async def _send_long_message(message: Message, text: str, reply_markup=None):
    """Редактирует сообщение или разбивает длинный текст на части по 4000 символов."""
    if len(text) <= 4000:
        await message.edit_text(text, parse_mode="Markdown", reply_markup=reply_markup)
        return

    chunks = [text[i : i + 4000] for i in range(0, len(text), 4000)]
    await message.edit_text(chunks[0], parse_mode="Markdown")
    for chunk in chunks[1:-1]:
        await message.answer(chunk, parse_mode="Markdown")
    await message.answer(chunks[-1], parse_mode="Markdown", reply_markup=reply_markup)


@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "🏎 F1 Bot запущен!\n\nВыбери, что интересует:",
        reply_markup=build_main_menu_keyboard(),
    )


@router.message(Command("weekend"))
@router.message(F.text == "🏁 Уикенд")
async def cmd_weekend(message: Message):
    await message.answer(ACTION_TITLES["wk"], reply_markup=build_season_keyboard("wk"))


@router.message(Command("calendar"))
@router.message(F.text == "📅 Календарь")
async def cmd_calendar(message: Message):
    await message.answer(
        ACTION_TITLES["cal"], reply_markup=build_season_keyboard("cal")
    )


@router.message(Command("drivers"))
@router.message(F.text == "👤 Пилоты")
async def cmd_drivers_standings(message: Message):
    await message.answer(
        ACTION_TITLES["drv"], reply_markup=build_season_keyboard("drv")
    )


@router.message(Command("constructors"))
@router.message(F.text == "🏗 Конструкторы")
async def cmd_constructors_standings(message: Message):
    await message.answer(
        ACTION_TITLES["con"], reply_markup=build_season_keyboard("con")
    )


@router.callback_query(F.data.startswith("menu:"))
async def on_back_to_season(callback: CallbackQuery):
    action = callback.data.split(":")[1]
    title = ACTION_TITLES.get(action, "Выбери сезон:")
    await callback.message.edit_text(title, reply_markup=build_season_keyboard(action))
    await callback.answer()


@router.callback_query(F.data.startswith("season:"))
async def on_season_selected(callback: CallbackQuery):
    _, action, season_str = callback.data.split(":")
    season = int(season_str)
    await callback.answer()

    loop = asyncio.get_running_loop()

    if action in ("wk", "cal"):
        await callback.message.edit_text(f"⏳ Загружаю календарь сезона {season}...")
        try:
            schedule = await loop.run_in_executor(None, get_schedule, season)
            if schedule is None or schedule.empty:
                await callback.message.edit_text(
                    f"📅 Расписание сезона {season} пока ещё не опубликовано в FastF1.\n"
                    f"Как только оно появится, бот подхватит его автоматически.",
                    reply_markup=build_back_to_season_keyboard(action),
                )
                return

            kb = (
                build_weekends_keyboard(season)
                if action == "wk"
                else build_calendar_gp_keyboard(season)
            )
            await callback.message.edit_text(
                f"Выбери Гран-при сезона {season}:", reply_markup=kb
            )
        except Exception:
            logger.error(traceback.format_exc())
            await callback.message.edit_text(
                f"❌ Не удалось загрузить календарь сезона {season}.",
                reply_markup=build_back_to_season_keyboard(action),
            )
        return

    if action == "drv":
        await callback.message.edit_text(f"⏳ Загружаю личный зачёт {season}...")
        try:
            text = await loop.run_in_executor(None, format_driver_standings, season)
            await _send_long_message(
                callback.message,
                text,
                reply_markup=build_back_to_season_keyboard("drv"),
            )
        except Exception:
            logger.error(traceback.format_exc())
            await callback.message.edit_text(
                f"❌ Не удалось загрузить личный зачёт сезона {season}.",
                reply_markup=build_back_to_season_keyboard("drv"),
            )
        return

    if action == "con":
        await callback.message.edit_text(f"⏳ Загружаю кубок конструкторов {season}...")
        try:
            text = await loop.run_in_executor(
                None, format_constructor_standings, season
            )
            await _send_long_message(
                callback.message,
                text,
                reply_markup=build_back_to_season_keyboard("con"),
            )
        except Exception:
            logger.error(traceback.format_exc())
            await callback.message.edit_text(
                f"❌ Не удалось загрузить кубок конструкторов сезона {season}.",
                reply_markup=build_back_to_season_keyboard("con"),
            )


@router.callback_query(F.data.startswith("calgp:"))
async def on_calendar_gp_selected(callback: CallbackQuery):
    _, season_str, round_str = callback.data.split(":")
    season, round_num = int(season_str), int(round_str)

    schedule = get_schedule(season)
    event = schedule[schedule["RoundNumber"] == round_num].iloc[0]
    text = format_weekend_schedule(event, season)
    kb = build_calendar_back_to_gp_keyboard(season)
    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith("wknd:"))
async def on_weekend_selected(callback: CallbackQuery):
    _, season_str, round_str = callback.data.split(":")
    season, round_num = int(season_str), int(round_str)

    schedule = get_schedule(season)
    event_name = schedule[schedule["RoundNumber"] == round_num].iloc[0]["EventName"]
    kb = build_sessions_keyboard(season, round_num)
    await callback.message.edit_text(
        f"{event_name} ({season}) — выбери сессию:", reply_markup=kb
    )
    await callback.answer()


@router.callback_query(F.data.startswith("sess:"))
async def on_session_selected(callback: CallbackQuery):
    _, season_str, round_str, sess_num_str = callback.data.split(":")
    season, round_num, sess_num = int(season_str), int(round_str), int(sess_num_str)

    await callback.message.edit_text("⏳ Скачиваю данные сессии...")
    await callback.answer()

    kb = build_weekend_back_to_sessions_keyboard(season, round_num)

    schedule = get_schedule(season)
    event_rows = schedule[schedule["RoundNumber"] == round_num]
    if not event_rows.empty and bool(event_rows.iloc[0].get("IsFallback", False)):
        await callback.message.edit_text(
            f"📅 Сезон {season} ещё не опубликован в FastF1 — результаты и телеметрия "
            "появятся автоматически после публикации расписания.",
            reply_markup=kb,
        )
        return

    try:
        loop = asyncio.get_running_loop()
        session = await loop.run_in_executor(None, load_session, season, round_num, sess_num)

        if session.results is None or session.results.empty:
            await callback.message.edit_text(
                "❌ Результаты для этой сессии ещё не опубликованы.", reply_markup=kb
            )
            return

        text = format_session_results(session, season)
        await _send_long_message(callback.message, text, reply_markup=kb)
    except Exception:
        logger.error(traceback.format_exc())
        await callback.message.edit_text(
            "❌ Ошибка при получении данных сессии.", reply_markup=kb
        )
