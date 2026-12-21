from datetime import datetime
import pandas as pd

# Официальный календарь Formula 1 на сезон 2027 (временный fallback,
# пока FastF1 не опубликует расписание с точным временем сессий в UTC).
# Как только fastf1.get_event_schedule(2027) вернёт данные, этот модуль
# автоматически перестанет использоваться.
FALLBACK_2027_EVENTS = [
    (1, "Bahrain", "Bahrain Grand Prix", "2027-03-12", "2027-03-14", True),
    (2, "Saudi Arabia", "Saudi Arabian Grand Prix", "2027-03-19", "2027-03-21", False),
    (3, "Australia", "Australian Grand Prix", "2027-04-02", "2027-04-04", True),
    (4, "Japan", "Japanese Grand Prix", "2027-04-09", "2027-04-11", True),
    (5, "China", "Chinese Grand Prix", "2027-04-16", "2027-04-18", False),
    (6, "United States", "Miami Grand Prix", "2027-04-30", "2027-05-02", False),
    (7, "Canada", "Canadian Grand Prix", "2027-05-21", "2027-05-23", False),
    (8, "Monaco", "Monaco Grand Prix", "2027-06-04", "2027-06-06", True),
    (9, "Portugal", "Portuguese Grand Prix", "2027-06-18", "2027-06-20", False),
    (10, "Great Britain", "British Grand Prix", "2027-07-02", "2027-07-04", False),
    (11, "Austria", "Austrian Grand Prix", "2027-07-09", "2027-07-11", False),
    (12, "Belgium", "Belgian Grand Prix", "2027-07-23", "2027-07-25", False),
    (13, "Hungary", "Hungarian Grand Prix", "2027-07-30", "2027-08-01", False),
    (14, "Italy", "Italian Grand Prix", "2027-09-03", "2027-09-05", False),
    (15, "Spain", "Spanish Grand Prix", "2027-09-10", "2027-09-12", False),
    (16, "Azerbaijan", "Azerbaijan Grand Prix", "2027-09-24", "2027-09-26", False),
    (17, "Turkey", "Turkish Grand Prix", "2027-10-01", "2027-10-03", False),
    (18, "Singapore", "Singapore Grand Prix", "2027-10-08", "2027-10-10", False),
    (19, "United States", "United States Grand Prix", "2027-10-22", "2027-10-24", False),
    (20, "Mexico", "Mexico City Grand Prix", "2027-10-29", "2027-10-31", False),
    (21, "Brazil", "São Paulo Grand Prix", "2027-11-05", "2027-11-07", False),
    (22, "United States", "Las Vegas Grand Prix", "2027-11-19", "2027-11-21", False),
    (23, "Qatar", "Qatar Grand Prix", "2027-12-03", "2027-12-05", False),
    (24, "Abu Dhabi", "Abu Dhabi Grand Prix", "2027-12-10", "2027-12-12", True),
]


def build_fallback_2027_schedule() -> pd.DataFrame:
    rows = []
    for round_num, country, name, start_str, end_str, is_sprint in FALLBACK_2027_EVENTS:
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
                "Session1DateUtc": pd.NaT,
                "Session2DateUtc": pd.NaT,
                "Session3DateUtc": pd.NaT,
                "Session4DateUtc": pd.NaT,
                "Session5DateUtc": pd.NaT,
            }
        )

    return pd.DataFrame(rows)
