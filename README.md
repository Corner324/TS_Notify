# 🔔 Система уведомлений

Надежная система отправки уведомлений с автоматическим переключением между каналами доставки.

## Возможности

- **Множественные каналы**: Email, SMS, Telegram
- **Fallback механизм**: Автоматическое переключение при сбоях
- **REST API**: Простой HTTP интерфейс
- **Docker поддержка**: Готов к развертыванию
- **Полное тестирование**: Юнит и интеграционные тесты

## Быстрый старт

### Локальный запуск

```bash
# Клонировать репозиторий
git clone <repository-url>
cd notification-system

# Установить зависимости
pip install -r requirements.txt

# Запустить сервер
python notification_system.py
```

### Docker запуск

```bash
# Собрать и запустить
docker-compose up -d

# Проверить статус
curl http://localhost:8000/health
```

## API

### Отправка уведомления

```bash
curl -X POST 'http://localhost:8000/send' \
  -H 'Content-Type: application/json' \
  -d '{
    "email": "user@example.com",
    "phone": "+1234567890",
    "telegram": "123456789",
    "title": "Важное уведомление",
    "content": "Это тестовое сообщение"
  }'
```

### Проверка здоровья

```bash
curl http://localhost:8000/health
```

## Тестирование

![1754473617666](image/README/1754473617666.png)

### Автоматические тесты

```bash
# Установить pytest
pip install pytest pytest-asyncio

# Запустить все тесты
pytest test_notification_system.py -v

# Только тесты системы
pytest test_notification_system.py::TestNotificationSystem -v

# Только тесты API
pytest test_notification_system.py::TestAPI -v

# Ручные тесты
python test_notification_system.py
```

### Тесты живого API

```bash
# Запустить систему
docker-compose up -d

# Тесты живого API
pytest test_notification_system.py::TestLiveAPI -v
```

## Конфигурация

Система использует переменные окружения для настройки:

```bash
# Email (SMTP)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# SMS API
SMS_API_URL=https://api.sms-service.com/send
SMS_API_KEY=your-sms-api-key

# Telegram Bot
TELEGRAM_BOT_TOKEN=your-bot-token
```

## Архитектура

### Компоненты

- **NotificationSystem**: Основная логика с fallback
- **FastAPI**: REST API интерфейс
- **Провайдеры**: Email, SMS, Telegram отправители

### Порядок доставки

1. **Email** (основной канал)
2. **SMS** (резервный)
3. **Telegram** (последний резерв)

### Fallback логика

Если один канал не работает, система автоматически пробует следующий:

```
Email ❌ → SMS ✅ → Доставлено!
```

## Мониторинг

### Логи

Система ведет подробные логи всех операций:

```
INFO: Отправка уведомления: Важное сообщение
WARNING: ❌ Не удалось отправить через email: SMTP Error
INFO: ✅ Успешно отправлено через sms
```

### Health Check

```bash
GET /health
{
  "status": "healthy",
  "timestamp": "2025-01-08T10:30:00Z"
}
```

## Docker

### Сборка

```bash
docker build -t notification-system .
```

### Запуск

```bash
docker run -p 8000:8000 \
  -e SMTP_HOST=smtp.gmail.com \
  -e SMTP_USER=your-email@gmail.com \
  notification-system
```

## Примеры использования

### Python клиент

```python
import requests

response = requests.post('http://localhost:8000/send', json={
    'email': 'user@example.com',
    'title': 'Привет!',
    'content': 'Это тестовое уведомление'
})

print(response.json())
```

### JavaScript клиент

```javascript
fetch('http://localhost:8000/send', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    email: 'user@example.com',
    title: 'Привет!',
    content: 'Это тестовое уведомление'
  })
})
.then(response => response.json())
.then(data => console.log(data));
```

## Разработка

### Структура проекта

```
notification-system/
├── notification_system.py      # Основной код
├── test_notification_system.py # Тесты
├── docker-compose.yml          # Docker конфигурация
├── Dockerfile                  # Docker образ
├── requirements.txt            # Python зависимости
└── README.md                   # Документация
```

### Добавление нового канала

1. Создать метод `_send_newchannel()`
2. Добавить в `delivery_order`
3. Обновить логику в `send_notification()`
4. Написать тесты
