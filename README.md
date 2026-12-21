# F1 Analytics Telegram Bot

Telegram-бот на Python (`aiogram` + `fastf1`) с расписанием Гран-при (по МСК), результатами сессий и турнирными таблицами Формулы-1.

## Возможности
- Выбор сезона (**2026 / 2027**) для всех разделов бота (как только расписание 2027 появится в FastF1, оно подхватится автоматически)
- **Уикенд** (`/weekend`) — результаты всех сессий выбранного Гран-при
- **Календарь** (`/calendar`) — точные даты и время сессий по Москве (UTC+3)
- **Пилоты** (`/drivers`) — личный зачёт пилотов
- **Конструкторы** (`/constructors`) — кубок конструкторов
- Кроссплатформенная защита от повторного запуска (`msvcrt` на Windows, `fcntl` на Linux/macOS)
- Встроенный health-check сервер (`/` и `/health`) для деплоя на Render Web Service

## Структура проекта
```text
├── f1.py              # Точка входа (lock, health-check, запуск polling)
├── bot/
│   ├── config.py      # Настройки, переменные окружения, сезоны, флаги
│   ├── keyboards.py   # Все Reply- и Inline-клавиатуры
│   ├── services.py    # Работа с FastF1/Ergast, кэширование и форматирование
│   └── handlers.py    # Роутер aiogram, команды и callback-обработчики
├── requirements.txt   # Зависимости
├── .python-version    # Версия Python для Render (3.12.10)
└── .env.example       # Пример файла с переменными окружения
```

## Локальный запуск
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env  # впиши свой BOT_TOKEN
python f1.py
```

## Деплой на Render.com
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `python f1.py`
- **Environment Variables**: `BOT_TOKEN=<токен от @BotFather>`
