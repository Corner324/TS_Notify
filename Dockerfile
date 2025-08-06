# Dockerfile для системы уведомлений
FROM python:3.11-slim

# Устанавливаем рабочую директорию
WORKDIR /app

# Устанавливаем зависимости
RUN pip install --no-cache-dir fastapi uvicorn requests

# Копируем код приложения
COPY notification_system.py .

# Открываем порт
EXPOSE 8000

# Запускаем приложение
CMD ["python", "notification_system.py"]