from datetime import datetime, timedelta
import pandas as pd

# Полное расписание сезона Formula 1 2027 (временный fallback по МСК -> UTC).
# Как только fastf1.get_event_schedule(2027) вернёт данные, бот автоматически
# переключится на официальный источник FastF1.
_MSK_TO_UTC = timedelta(hours=3)

# Формат: (round, country, name, start_date, end_date, is_sprint, (s1..s5 в МСК))
FALLBACK_2027_EVENTS = [
    # --- Спринтерские уикенды (10 этапов) ---
    (
        1,
        "Bahrain",
        "Bahrain Grand Prix",
        "2027-03-12",
        "2027-03-14",
        True,
        (
            "2027-03-12 14:30",
            "2027-03-12 18:30",
            "2027-03-13 15:00",
            "2027-03-13 19:00",
            "2027-03-14 18:00",
        ),
    ),
    (
        3,
        "Australia",
        "Australian Grand Prix",
        "2027-04-02",
        "2027-04-04",
        True,
        (
            "2027-04-02 04:30",
            "2027-04-02 08:30",
            "2027-04-03 04:00",
            "2027-04-03 08:00",
            "2027-04-04 08:00",
        ),
    ),
    (
        4,
        "Japan",
        "Japanese Grand Prix",
        "2027-04-09",
        "2027-04-11",
        True,
        (
            "2027-04-09 05:30",
            "2027-04-09 09:00",
            "2027-04-10 05:00",
            "2027-04-10 09:00",
            "2027-04-11 09:00",
        ),
    ),
    (
        7,
        "Canada",
        "Canadian Grand Prix",
        "2027-05-21",
        "2027-05-23",
        True,
        (
            "2027-05-21 19:30",
            "2027-05-21 23:30",
            "2027-05-22 19:00",
            "2027-05-22 23:00",
            "2027-05-23 22:00",
        ),
    ),
    (
        8,
        "Monaco",
        "Monaco Grand Prix",
        "2027-06-04",
        "2027-06-06",
        True,
        (
            "2027-06-04 13:30",
            "2027-06-04 17:30",
            "2027-06-05 13:00",
            "2027-06-05 17:00",
            "2027-06-06 16:00",
        ),
    ),
    (
        10,
        "Great Britain",
        "British Grand Prix",
        "2027-07-02",
        "2027-07-04",
        True,
        (
            "2027-07-02 14:30",
            "2027-07-02 18:30",
            "2027-07-03 14:00",
            "2027-07-03 18:00",
            "2027-07-04 17:00",
        ),
    ),
    (
        14,
        "Italy",
        "Italian Grand Prix",
        "2027-09-03",
        "2027-09-05",
        True,
        (
            "2027-09-03 13:30",
            "2027-09-03 17:30",
            "2027-09-04 13:00",
            "2027-09-04 17:00",
            "2027-09-05 16:00",
        ),
    ),
    (
        21,
        "Brazil",
        "São Paulo Grand Prix",
        "2027-11-05",
        "2027-11-07",
        True,
        (
            "2027-11-05 17:30",
            "2027-11-05 21:30",
            "2027-11-06 17:00",
            "2027-11-06 21:00",
            "2027-11-07 20:00",
        ),
    ),
    (
        23,
        "Qatar",
        "Qatar Grand Prix",
        "2027-12-03",
        "2027-12-05",
        True,
        (
            "2027-12-03 16:30",
            "2027-12-03 20:30",
            "2027-12-04 17:00",
            "2027-12-04 21:00",
            "2027-12-05 19:00",
        ),
    ),
    (
        24,
        "Abu Dhabi",
        "Abu Dhabi Grand Prix",
        "2027-12-10",
        "2027-12-12",
        True,
        (
            "2027-12-10 12:30",
            "2027-12-10 16:30",
            "2027-12-11 13:00",
            "2027-12-11 17:00",
            "2027-12-12 16:00",
        ),
    ),
    # --- Обычные уикенды (14 этапов) ---
    (
        2,
        "Saudi Arabia",
        "Saudi Arabian Grand Prix",
        "2027-03-19",
        "2027-03-21",
        False,
        (
            "2027-03-19 16:30",
            "2027-03-19 20:00",
            "2027-03-20 16:30",
            "2027-03-20 20:00",
            "2027-03-21 21:00",
        ),
    ),
    (
        5,
        "China",
        "Chinese Grand Prix",
        "2027-04-16",
        "2027-04-18",
        False,
        (
            "2027-04-16 08:30",
            "2027-04-16 12:00",
            "2027-04-17 07:30",
            "2027-04-17 11:00",
            "2027-04-18 10:00",
        ),
    ),
    (
        6,
        "United States",
        "Miami Grand Prix",
        "2027-04-30",
        "2027-05-02",
        False,
        (
            "2027-04-30 20:30",
            "2027-05-01 00:00",
            "2027-05-01 19:30",
            "2027-05-01 23:00",
            "2027-05-02 23:00",
        ),
    ),
    (
        9,
        "Portugal",
        "Portuguese Grand Prix",
        "2027-06-18",
        "2027-06-20",
        False,
        (
            "2027-06-18 15:30",
            "2027-06-18 19:00",
            "2027-06-19 14:30",
            "2027-06-19 18:00",
            "2027-06-20 17:00",
        ),
    ),
    (
        11,
        "Austria",
        "Austrian Grand Prix",
        "2027-07-09",
        "2027-07-11",
        False,
        (
            "2027-07-09 14:30",
            "2027-07-09 18:00",
            "2027-07-10 13:30",
            "2027-07-10 17:00",
            "2027-07-11 16:00",
        ),
    ),
    (
        12,
        "Belgium",
        "Belgian Grand Prix",
        "2027-07-23",
        "2027-07-25",
        False,
        (
            "2027-07-23 14:30",
            "2027-07-23 18:00",
            "2027-07-24 13:30",
            "2027-07-24 17:00",
            "2027-07-25 16:00",
        ),
    ),
    (
        13,
        "Hungary",
        "Hungarian Grand Prix",
        "2027-07-30",
        "2027-08-01",
        False,
        (
            "2027-07-30 14:30",
            "2027-07-30 18:00",
            "2027-07-31 13:30",
            "2027-07-31 17:00",
            "2027-08-01 16:00",
        ),
    ),
    (
        15,
        "Spain",
        "Spanish Grand Prix",
        "2027-09-10",
        "2027-09-12",
        False,
        (
            "2027-09-10 14:30",
            "2027-09-10 18:00",
            "2027-09-11 13:30",
            "2027-09-11 17:00",
            "2027-09-12 16:00",
        ),
    ),
    (
        16,
        "Azerbaijan",
        "Azerbaijan Grand Prix",
        "2027-09-24",
        "2027-09-26",
        False,
        (
            "2027-09-24 11:30",
            "2027-09-24 15:00",
            "2027-09-25 11:30",
            "2027-09-25 15:00",
            "2027-09-26 14:00",
        ),
    ),
    (
        17,
        "Turkey",
        "Turkish Grand Prix",
        "2027-10-01",
        "2027-10-03",
        False,
        (
            "2027-10-01 12:30",
            "2027-10-01 16:00",
            "2027-10-02 12:30",
            "2027-10-02 16:00",
            "2027-10-03 15:00",
        ),
    ),
    (
        18,
        "Singapore",
        "Singapore Grand Prix",
        "2027-10-08",
        "2027-10-10",
        False,
        (
            "2027-10-08 12:30",
            "2027-10-08 16:00",
            "2027-10-09 12:30",
            "2027-10-09 16:00",
            "2027-10-10 15:00",
        ),
    ),
    (
        19,
        "United States",
        "United States Grand Prix",
        "2027-10-22",
        "2027-10-24",
        False,
        (
            "2027-10-22 20:30",
            "2027-10-23 00:00",
            "2027-10-23 20:30",
            "2027-10-24 00:00",
            "2027-10-24 23:00",
        ),
    ),
    (
        20,
        "Mexico",
        "Mexico City Grand Prix",
        "2027-10-29",
        "2027-10-31",
        False,
        (
            "2027-10-29 20:30",
            "2027-10-30 00:00",
            "2027-10-30 20:30",
            "2027-10-31 00:00",
            "2027-10-31 23:00",
        ),
    ),
    (
        22,
        "United States",
        "Las Vegas Grand Prix",
        "2027-11-19",
        "2027-11-21",
        False,
        (
            "2027-11-19 03:30",
            "2027-11-19 07:00",
            "2027-11-20 03:30",
            "2027-11-20 07:00",
            "2027-11-21 07:00",
        ),
    ),
]


def _msk_to_utc(dt_str: str) -> pd.Timestamp:
    return pd.Timestamp(datetime.strptime(dt_str, "%Y-%m-%d %H:%M") - _MSK_TO_UTC)


def build_fallback_2027_schedule() -> pd.DataFrame:
    rows = []
    for (
        round_num,
        country,
        name,
        start_str,
        end_str,
        is_sprint,
        sessions_msk,
    ) in sorted(FALLBACK_2027_EVENTS, key=lambda e: e[0]):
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

        s_utc = tuple(_msk_to_utc(ts) for ts in sessions_msk)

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
