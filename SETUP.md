# Инструкция по настройке проекта

## Проблема
При добавлении локации через Telegram с тегами получаете ошибку:
```
⚠️ Что-то пошло не так. Попробуйте позже.
/main - Главное меню
```

## Причина
Отсутствует файл `.env` с необходимыми переменными окружения, в частности `API_URL`.

## Решение

### 1. Создайте файл .env
В корневой папке проекта создайте файл `.env` со следующим содержимым:

```bash
# Bot Configuration
BOT_TOKEN=your_bot_token_here
BOT_NAME=your_bot_name_here
HELP_USERNAMES=help_username1,help_username2

# API Configuration
API_URL=http://app:5000
MAP_URL=http://localhost:5001

# Database Configuration
DB_URI=sqlite:///./data.db

# Timeout settings
TIMEOUT=10

# Storage path
SHARED_STORAGE_PATH=./storage
```

### 2. Замените значения
- `your_bot_token_here` - токен вашего Telegram бота от @BotFather
- `your_bot_name_here` - имя вашего бота
- `help_username1,help_username2` - юзернеймы для помощи (через запятую)

### 3. Перезапустите контейнеры
```bash
docker-compose down
docker-compose up -d
```

### 4. Проверьте логи
```bash
docker-compose logs bot
docker-compose logs app
```

## Структура проекта
- `app/` - веб-приложение (Flask API)
- `bot/` - Telegram бот
- `caddy/` - веб-сервер
- `infra/` - инфраструктура

## API Endpoints
- `POST /api/location/add` - добавление локации
- `GET /api/tags` - получение тегов
- `GET /api/user/{id}/locations` - локации пользователя

## Отладка
Если проблема остается, проверьте:
1. Доступность API: `curl http://localhost:5001/api/tags`
2. Логи бота: `docker-compose logs bot`
3. Логи приложения: `docker-compose logs app`
4. Конфигурацию: `python3 check_config.py`
