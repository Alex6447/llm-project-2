FROM python:3.11-slim

WORKDIR /app

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Копируем файлы зависимостей
COPY requirements.txt .
COPY pyproject.toml .
COPY uv.lock .

# Устанавливаем uv и зависимости
RUN pip install --no-cache-dir -U pip \
    && pip install uv \
    && uv pip install --system -r requirements.txt

# Копируем код приложения
COPY app/ ./app/
COPY main.py .

# Создаём каталоги для данных и логов
RUN mkdir -p /app/chroma_db /app/logs

# Устанавливаем переменные окружения
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Запускаем приложение
CMD ["python", "-m", "app.main"]
