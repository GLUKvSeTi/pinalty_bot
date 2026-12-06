# pinalty_bot

Telegram-бот напоминаний о задачах контент-плана (Angelos 2027).

## Возможности
- Регистрация пользователей (`/start`): имя → Telegram ID
- Задачи: дата, тип, платформа, описание, ответственный, статус, комментарий
- CRUD задач для админов: `/add`, `/edit`, `/delete` (+ кнопки ✏️/🗑 в списке)
- `/mytasks` — свои задачи, смена своего статуса
- `/alltasks` — все задачи
- Напоминания за 14, 7 и 1 день до даты задачи: лично исполнителю + копия статуса в общий чат. По статусу «Сделано» не напоминается.
- `/cancel` — отмена текущего сценария

## Локальный запуск
```bash
python -m venv venv
venv\Scripts\pip install -r requirements.txt   # Linux: venv/bin/pip install -r requirements.txt
cp .env.example .env                           # заполнить значения
python scripts/seed.py                         # импорт 7 задач (один раз)
python bot.py
```

## Деплой на VPS (Linux + systemd)
Полная пошаговая инструкция: [DEPLOY.md](DEPLOY.md)

Кратко:
```bash
sudo apt update && sudo apt install -y python3-venv git
sudo mkdir -p /opt/pinalty_bot && sudo chown $USER /opt/pinalty_bot
git clone <repo_url> /opt/pinalty_bot && cd /opt/pinalty_bot
python3 -m venv venv
venv/bin/pip install --upgrade pip setuptools wheel   # обязательно: без этого старый pip собирает пакеты из исходников
venv/bin/pip install -r requirements.txt
cp .env.example .env && nano .env              # заполнить токен, админов, чат
venv/bin/python scripts/seed.py
sudo cp deploy/pinalty.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now pinalty
journalctl -u pinalty -f                       # просмотр логов
```

## Переменные окружения (.env)
| Переменная | Описание |
|---|---|
| `BOT_TOKEN` | токен бота от @BotFather |
| `ADMIN_IDS` | Telegram ID админов через запятую |
| `CHAT_ID` | ID общего чата (или 0 — отключить копии в чат) |
| `REMINDER_TIME` | время напоминаний (МСК), по умолчанию `10:00` |
