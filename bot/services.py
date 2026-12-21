import os
import fastf1
import pandas as pd
from fastf1.ergast import Ergast

from bot.config import (
    CACHE_DIR,
    CONSTRUCTOR_FLAGS,
    COUNTRY_FLAGS,
    DRIVER_FLAGS,
    MOSCOW_OFFSET,
    WEEKDAYS_RU,
)

os.makedirs(CACHE_DIR, exist_ok=True)
fastf1.Cache.configure(cache_dir=CACHE_DIR)

ergast = Ergast()

# Кэш расписаний по сезонам (пустые расписания не кэшируем, чтобы бот сам подхватил публикацию)
_schedule_cache: dict[int, pd.DataFrame] = {}


def get_schedule(season: int) -> pd.DataFrame:
    cached = _schedule_cache.get(season)
    if cached is not None and not cached.empty:
        return cached

    schedule = fastf1.get_event_schedule(season, include_testing=False)
    if schedule is not None and not schedule.empty:
        _schedule_cache[season] = schedule
    return schedule


def load_session(season: int, round_num: int, sess_num: int):
    session = fastf1.get_session(season, round_num, sess_num)
    session.load()
    return session


def get_country_flag(country: str) -> str:
    return COUNTRY_FLAGS.get(country, "🏁")


def get_driver_flag(surname: str) -> str:
    return DRIVER_FLAGS.get(str(surname).strip().lower(), "🏁")


def get_constructor_flag(team_name: str) -> str:
    return CONSTRUCTOR_FLAGS.get(team_name, "🏁")


def format_time(td) -> str | None:
    if pd.isna(td):
        return None
    total_seconds = td.total_seconds()
    hours = int(total_seconds // 3600)
    minutes = int((total_seconds % 3600) // 60)
    seconds = total_seconds % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:06.3f}"
    return f"{minutes}:{seconds:06.3f}"


def get_driver_best_q_time(row) -> str:
    for q_stage in ("Q3", "Q2", "Q1"):
        if q_stage in row and pd.notna(row[q_stage]):
            t_str = format_time(row[q_stage])
            if t_str:
                return f"{t_str} ({q_stage})"
    return "без времени"


def format_session_results(session, season: int) -> str:
    results = session.results
    text = f"🏁 {session.name} — {session.event['EventName']} {season}\n\n"

    is_quali = any(
        col in results.columns and results[col].notna().any()
        for col in ("Q1", "Q2", "Q3")
    )

    for _, row in results.iterrows():
        pos = int(row["Position"]) if pd.notna(row.get("Position")) else "—"
        number = row["DriverNumber"] if pd.notna(row.get("DriverNumber")) else "?"
        driver_name = (
            row["FullName"]
            if pd.notna(row.get("FullName"))
            else row.get("Abbreviation", "?")
        )
        team_name = row["TeamName"] if pd.notna(row.get("TeamName")) else "N/A"
        flag = get_driver_flag(row.get("LastName", ""))

        if is_quali:
            time_str = get_driver_best_q_time(row)
        else:
            time_val = row.get("Time")
            status = row.get("Status", "")
            if pd.notna(time_val):
                time_str = format_time(time_val) or (status if status else "—")
            else:
                time_str = status if status else "—"

        text += f"{pos}. {flag} {driver_name} #{number} ({team_name}) — `{time_str}`\n"

    return text


def format_weekend_schedule(event, season: int) -> str:
    """Форматирует расписание всех сессий уикенда по времени Москвы (UTC+3)."""
    event_name = event["EventName"]
    flag = get_country_flag(event["Country"])
    lines = [f"{flag} {event_name} ({season})"]

    has_sessions = False
    for i in range(1, 6):
        name = event.get(f"Session{i}")
        if pd.isna(name) or not name:
            continue
        has_sessions = True
        utc_dt = event.get(f"Session{i}DateUtc")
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


def format_driver_standings(season: int) -> str:
    result = ergast.get_driver_standings(season=season)
    if not result.content or result.content[0].empty:
        return f"👤 Личный зачёт пилотов — {season}\n\nПока нет опубликованных данных."

    df = result.content[0]
    text = f"👤 Личный зачёт пилотов — {season}\n\n"
    for _, row in df.iterrows():
        pos = row["position"]
        flag = get_driver_flag(row.get("familyName", ""))
        name = f"{row['givenName']} {row['familyName']}"
        points = row["points"]
        team = row["constructorNames"][0] if row["constructorNames"] else "N/A"
        text += f"{pos}. {flag} {name} ({team}) — `{points} очк.`\n"

    return text


def format_constructor_standings(season: int) -> str:
    result = ergast.get_constructor_standings(season=season)
    if not result.content or result.content[0].empty:
        return f"🏆 Кубок конструкторов — {season}\n\nПока нет опубликованных данных."

    df = result.content[0]
    text = f"🏆 Кубок конструкторов — {season}\n\n"
    for _, row in df.iterrows():
        pos = row["position"]
        team = row["constructorName"]
        flag = get_constructor_flag(team)
        points = row["points"]
        text += f"{pos}. {flag} {team} — `{points} очк.`\n"

    return text
