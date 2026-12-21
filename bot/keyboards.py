from datetime import datetime, timezone
import pandas as pd
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from bot.config import AVAILABLE_SEASONS
from bot.services import get_country_flag, get_schedule


def build_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Постоянная клавиатура снизу экрана."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🏁 Уикенд"), KeyboardButton(text="📅 Календарь")],
            [KeyboardButton(text="👤 Пилоты"), KeyboardButton(text="🏗 Конструкторы")],
        ],
        resize_keyboard=True,
    )


def build_season_keyboard(action: str) -> InlineKeyboardMarkup:
    """Клавиатура выбора сезона (2026 / 2027).

    action: 'wk' (уикенд), 'cal' (календарь), 'drv' (пилоты), 'con' (конструкторы).
    """
    buttons = [
        InlineKeyboardButton(
            text=f"🗓 Сезон {season}",
            callback_data=f"season:{action}:{season}",
        )
        for season in AVAILABLE_SEASONS
    ]
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


def build_weekends_keyboard(season: int) -> InlineKeyboardMarkup:
    """Список Гран-при выбранного сезона для просмотра результатов."""
    schedule = get_schedule(season)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []

    for _, event in schedule.iterrows():
        round_num = int(event["RoundNumber"])
        flag = get_country_flag(event["Country"])
        event_date = event["EventDate"]

        if pd.notna(event_date) and event_date < now:
            label = f"{flag} {event['EventName']}"
        else:
            label = f"{flag} {event['EventName']} 🔜"

        row.append(
            InlineKeyboardButton(
                text=label,
                callback_data=f"wknd:{season}:{round_num}",
            )
        )
        if len(row) == 2:
            rows.append(row)
            row = []

    if row:
        rows.append(row)

    rows.append(
        [InlineKeyboardButton(text="🔙 К выбору сезона", callback_data="menu:wk")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_calendar_gp_keyboard(season: int) -> InlineKeyboardMarkup:
    """Список Гран-при выбранного сезона для просмотра расписания сессий."""
    schedule = get_schedule(season)
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []

    for _, event in schedule.iterrows():
        round_num = int(event["RoundNumber"])
        flag = get_country_flag(event["Country"])
        label = f"{flag} {event['EventName']}"
        row.append(
            InlineKeyboardButton(
                text=label,
                callback_data=f"calgp:{season}:{round_num}",
            )
        )
        if len(row) == 2:
            rows.append(row)
            row = []

    if row:
        rows.append(row)

    rows.append(
        [InlineKeyboardButton(text="🔙 К выбору сезона", callback_data="menu:cal")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_calendar_back_to_gp_keyboard(season: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 К списку Гран-при",
                    callback_data=f"season:cal:{season}",
                )
            ]
        ]
    )


def build_sessions_keyboard(season: int, round_num: int) -> InlineKeyboardMarkup:
    schedule = get_schedule(season)
    event = schedule[schedule["RoundNumber"] == round_num].iloc[0]
    rows: list[list[InlineKeyboardButton]] = []

    for i in range(1, 6):
        name = event.get(f"Session{i}")
        if pd.notna(name) and name:
            rows.append(
                [
                    InlineKeyboardButton(
                        text=str(name),
                        callback_data=f"sess:{season}:{round_num}:{i}",
                    )
                ]
            )

    rows.append(
        [
            InlineKeyboardButton(
                text="🔙 К списку Гран-при",
                callback_data=f"season:wk:{season}",
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_weekend_back_to_sessions_keyboard(
    season: int, round_num: int
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 К сессиям этапа",
                    callback_data=f"wknd:{season}:{round_num}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏁 К списку Гран-при",
                    callback_data=f"season:wk:{season}",
                )
            ],
        ]
    )


def build_back_to_season_keyboard(action: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 К выбору сезона",
                    callback_data=f"menu:{action}",
                )
            ]
        ]
    )
