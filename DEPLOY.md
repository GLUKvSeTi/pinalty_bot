# Пошаговая инструкция: деплой бота на VPS

## Шаг 1 — Установить системные пакеты

```bash
sudo apt update && sudo apt install -y python3-venv git
```

## Шаг 2 — Скачать код бота

```bash
sudo mkdir -p /opt/pinalty_bot && sudo chown $USER /opt/pinalty_bot
git clone <адрес_репозитория> /opt/pinalty_bot && cd /opt/pinalty_bot
```

Вместо `<адрес_репозитория>` — URL вашего git-репозитория. Если репо приватное, git спросит логин/токен.

## Шаг 3 — Создать venv и поставить зависимости

```bash
python3 -m venv venv
venv/bin/pip install --upgrade pip setuptools wheel
venv/bin/pip install -r requirements.txt
```

**ВАЖНО:** вторая строка обязательна. Без обновлённого pip старый пакетный менеджер пытается собирать pydantic-core/aiohttp из исходников и падает с ошибкой `Failed building wheel for pydantic-core`.

Если ошибки повторяются — проверьте версию Python: нужна 3.9+, лучше 3.11.

```bash
python3 --version
```

Если старая (например 3.8 на Ubuntu 20.04):

```bash
sudo apt install -y software-properties-common
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt update && sudo apt install -y python3.11 python3.11-venv
rm -rf venv && python3.11 -m venv venv
venv/bin/pip install --upgrade pip && venv/bin/pip install -r requirements.txt
```

**Если Python слишком новый (3.13/3.14)** — у pinned-версий пакетов ещё нет wheel-пакетов под него, и pip начинает сборку из исходников (`linker 'cc' not found`). Нужно использовать Python 3.12:

```bash
sudo apt install -y software-properties-common
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt update && sudo apt install -y python3.12 python3.12-venv
rm -rf venv && python3.12 -m venv venv
venv/bin/pip install --upgrade pip setuptools wheel
venv/bin/pip install -r requirements.txt
```

**Ubuntu 26.04 (Python 3.14):** deadsnakes для 26.04 ещё не готов, поэтому ставим компилятор — сборка из исходников пройдёт успешно:

```bash
sudo apt install -y build-essential python3-dev
rm -rf venv && python3 -m venv venv
venv/bin/pip install --upgrade pip setuptools wheel
venv/bin/pip install -r requirements.txt
```

Если deadsnakes недоступен (Debian), можно вместо этого поставить компилятор:

```bash
sudo apt install -y build-essential python3-dev
venv/bin/pip install -r requirements.txt
```

## Шаг 4 — Создать конфиг

```bash
cp .env.example .env && nano .env
```

Заполнить:

```
BOT_TOKEN=новый_токен
ADMIN_IDS=850704388
CHAT_ID=-4539115567
REMINDER_TIME=10:00
```

- Токен брать **новый** после revoke старого в @BotFather (API Token → Revoke).
- Сохранить: `Ctrl+O`, `Enter`. Выйти: `Ctrl+X`.

## Шаг 5 — Импортировать 7 задач (один раз)

```bash
venv/bin/python scripts/seed.py
```

Ожидаемый вывод: `Добавлено 7 задач.`

Альтернатива: скопировать готовую БД с локальной машины:

```bash
scp pinalty.db user@vps_ip:/opt/pinalty_bot/
```

## Шаг 6 — Поставить сервис в systemd (автозапуск 24/7)

```bash
sudo cp deploy/pinalty.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now pinalty
```

Сервис настроен так: рабочая директория `/opt/pinalty_bot`, автоперезапуск через 5 секунд при падении (`Restart=always`), автостарт при перезагрузке сервера.

Если деплой в другой путь — поправьте `WorkingDirectory` и `ExecStart` в `deploy/pinalty.service`.

## Шаг 7 — Проверить

```bash
systemctl status pinalty        # должно быть active (running)
journalctl -u pinalty -f        # живые логи, Ctrl+C — выход
```

Затем в Telegram:
1. `/start` у бота → ответит приветствием
2. Ввести имя `Вася`
3. `/alltasks` → покажет все 7 задач

## Шпаргалка команд

| Действие | Команда |
|---|---|
| Перезапустить бота | `sudo systemctl restart pinalty` |
| Остановить бота | `sudo systemctl stop pinalty` |
| Посмотреть логи | `journalctl -u pinalty -f` |
| Последние 50 строк логов | `journalctl -u pinalty -n 50` |
| Статус сервиса | `systemctl status pinalty` |

## Типовые проблемы

| Симптом | Причина | Решение |
|---|---|---|
| `Failed building wheel for pydantic-core` | Старый pip | Шаг 3: `pip install --upgrade pip setuptools wheel` |
| Сборка из исходников повторяется | Python < 3.9 | См. блок в Шаге 3 (deadsnakes + python3.11) |
| `status pinalty` → failed | Чаще опечатка в `.env` (неверный токен) | `journalctl -u pinalty -n 50`, проверить `.env` |
| Бот не отвечает в группе | Включён Group Privacy в BotFather | `/mybots` → бот → Bot Settings → Group Privacy → off |
| Напоминания не приходят исполнителю | Он не сделал `/start` и не зарегистрирован | Попросить его написать `/start` боту |
