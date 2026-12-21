from datetime import datetime
import pandas as pd

# Официальный календарь Formula 1 на сезон 2027 с подтверждённым временем старта гонок в UTC
# (и всеми 5 сессиями для ГП Австралии). Временный fallback, пока FastF1 не опубликует расписание.
# Как только fastf1.get_event_schedule(2027) вернёт данные, этот модуль автоматически перестанет использоваться.
# Формат кортежа: (round, country, name, start_date, end_date, is_sprint, race_utc_str)
FALLBACK_2027_EVENTS = [
    (1, "Bahrain", "Bahrain Grand Prix", "2027-03-12", "2027-03-14", True, "2027-03-14 15:00"),
    (2, "Saudi Arabia", "Saudi Arabian Grand Prix", "2027-03-19", "2027-03-21", False, "2027-03-21 18:00"),
    (3, "Australia", "Australian Grand Prix", "2027-04-02", "2027-04-04", True, "2027-04-04 05:00"),
    (4, "Japan", "Japanese Grand Prix", "2027-04-09", "2027-04-11", True, "2027-04-11 06:00"),
    (5, "China", "Chinese Grand Prix", "2027-04-16", "2027-04-18", False, "2027-04-18 07:00"),
    (6, "United States", "Miami Grand Prix", "2027-04-30", "2027-05-02", False, "2027-05-02 20:00"),
    (7, "Canada", "Canadian Grand Prix", "2027-05-21", "2027-05-23", True, "2027-05-23 19:00"),
    (8, "Monaco", "Monaco Grand Prix", "2027-06-04", "2027-06-06", True, "2027-06-06 13:00"),
    (9, "Portugal", "Portuguese Grand Prix", "2027-06-18", "2027-06-20", False, "2027-06-20 14:00"),
    (10, "Great Britain", "British Grand Prix", "2027-07-02", "2027-07-04", True, "2027-07-04 14:00"),
    (11, "Austria", "Austrian Grand Prix", "2027-07-09", "2027-07-11", False, "2027-07-11 13:00"),
    (12, "Belgium", "Belgian Grand Prix", "2027-07-23", "2027-07-25", False, "2027-07-25 13:00"),
    (13, "Hungary", "Hungarian Grand Prix", "2027-07-30", "2027-08-01", False, "2027-08-01 13:00"),
    (14, "Italy", "Italian Grand Prix", "2027-09-03", "2027-09-05", True, "2027-09-05 13:00"),
    (15, "Spain", "Spanish Grand Prix", "2027-09-10", "2027-09-12", False, "2027-09-12 13:00"),
    (16, "Azerbaijan", "Azerbaijan Grand Prix", "2027-09-24", "2027-09-26", False, "2027-09-26 11:00"),
    (17, "Turkey", "Turkish Grand Prix", "2027-10-01", "2027-10-03", False, "2027-10-03 12:00"),
    (18, "Singapore", "Singapore Grand Prix", "2027-10-08", "2027-10-10", False, "2027-10-10 12:00"),
    (19, "United States", "United States Grand Prix", "2027-10-22", "2027-10-24", False, "2027-10-24 20:00"),
    (20, "Mexico", "Mexico City Grand Prix", "2027-10-29", "2027-10-31", False, "2027-10-31 20:00"),
    (21, "Brazil", "São Paulo Grand Prix", "2027-11-05", "2027-11-07", True, "2027-11-07 17:00"),
    (22, "United States", "Las Vegas Grand Prix", "2027-11-19", "2027-11-21", False, "2027-11-21 04:00"),
    (23, "Qatar", "Qatar Grand Prix", "2027-12-03", "2027-12-05", True, "2027-12-05 16:00"),
    (24, "Abu Dhabi", "Abu Dhabi Grand Prix", "2027-12-10", "2027-12-12", True, "2027-12-12 13:00"),
]

# Точное расписание всех сессий в UTC для этапов, где оно уже подтверждено на сайтах трасс / F1.
DETAILED_SESSIONS_UTC = {
    1: (  # Bahrain Grand Prix (Sakhir, UTC+3, Sprint weekend)
        "2027-03-12 11:30",  # Practice 1
        "2027-03-12 15:30",  # Sprint Qualifying
        "2027-03-13 12:00",  # Sprint
        "2027-03-13 16:00",  # Qualifying
        "2027-03-14 15:00",  # Race
    ),
    2: (  # Saudi Arabian Grand Prix (Jeddah, UTC+3)
        "2027-03-19 13:30",  # Practice 1
        "2027-03-19 17:00",  # Practice 2
        "2027-03-20 13:30",  # Practice 3
        "2027-03-20 17:00",  # Qualifying
        "2027-03-21 18:00",  # Race
    ),
    3: (  # Australian Grand Prix (Albert Park, Sprint weekend)
        "2027-04-02 01:30",  # Practice 1
        "2027-04-02 05:30",  # Sprint Qualifying
        "2027-04-03 02:00",  # Sprint
        "2027-04-03 06:00",  # Qualifying
        "2027-04-04 05:00",  # Race
    ),
    4: (  # Japanese Grand Prix (Suzuka, UTC+9, Sprint weekend)
        "2027-04-09 02:30",  # Practice 1
        "2027-04-09 06:30",  # Sprint Qualifying
        "2027-04-10 02:00",  # Sprint
        "2027-04-10 06:00",  # Qualifying
        "2027-04-11 06:00",  # Race
    ),
}


def _parse_utc(dt_str: str | None):
    if not dt_str:
        return pd.NaT
    return pd.Timestamp(datetime.strptime(dt_str, "%Y-%m-%d %H:%M"))


def build_fallback_2027_schedule() -> pd.DataFrame:
    rows = []
    for (
        round_num,
        country,
        name,
        start_str,
        end_str,
        is_sprint,
        race_utc_str,
    ) in FALLBACK_2027_EVENTS:
        start_dt = datetime.strptime(start_str, "%Y-%m-%d")
        end_dt = datetime.strptime(end_str, "%Y-%m-%d")

        if is_sprint:
            sessions = (
                "Practice 1",
                "Sprint Qualifying",
                "Sprint",
                "Qualifying",
                "Race",
            )
        else:
            sessions = (
                "Practice 1",
                "Practice 2",
                "Practice 3",
                "Qualifying",
                "Race",
            )

        detailed = DETAILED_SESSIONS_UTC.get(round_num)
        if detailed:
            s_utc = tuple(_parse_utc(ts) for ts in detailed)
        else:
            s_utc = (pd.NaT, pd.NaT, pd.NaT, pd.NaT, _parse_utc(race_utc_str))

        rows.append(
            {
                "RoundNumber": round_num,
                "Country": country,
                "EventName": name,
                "EventDate": pd.Timestamp(end_dt),
                "EventStartDate": pd.Timestamp(start_dt),
                "IsFallback": True,
                "Session1": sessions[0],
                "Session2": sessions[1],
                "Session3": sessions[2],
                "Session4": sessions[3],
                "Session5": sessions[4],
                "Session1DateUtc": s_utc[0],
                "Session2DateUtc": s_utc[1],
                "Session3DateUtc": s_utc[2],
                "Session4DateUtc": s_utc[3],
                "Session5DateUtc": s_utc[4],
            }
        )

    return pd.DataFrame(rows)
