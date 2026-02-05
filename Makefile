.PHONY: help install dev test lint migrate docker-up docker-down clean

help:  ## Показать это сообщение помощи
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "\033[36m%-30s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install:  ## Установить зависимости
	pip install -r requirements.txt

dev:  ## Запустить сервер для разработки
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:  ## Запустить тесты
	pytest tests/ -v

lint:  ## Проверить код линтерами
	flake8 app/
	black app/ --check
	isort app/ --check-only

format:  ## Форматировать код
	black app/
	isort app/

migrate:  ## Создать миграцию
	alembic revision --autogenerate -m "$(message)"

upgrade:  ## Применить миграции
	alembic upgrade head

downgrade:  ## Откатить миграцию
	alembic downgrade -1

docker-up:  ## Запустить все сервисы через Docker Compose
	docker-compose -f docker-compose.full.yml up -d

docker-down:  ## Остановить все сервисы
	docker-compose -f docker-compose.full.yml down

docker-logs:  ## Показать логи Docker
	docker-compose -f docker-compose.full.yml logs -f

clean:  ## Очистить кэш и временные файлы
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name ".coverage" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +

seed:  ## Заполнить базу тестовыми данными
	python scripts/seed_data.py

celery-worker:  ## Запустить Celery worker
	celery -A app.workers.tasks.celery_app worker --loglevel=info

rabbitmq-consumer:  ## Запустить RabbitMQ consumer
	python -m app.workers.consumer

flower:  ## Запустить Flower для мониторинга Celery
	celery -A app.workers.tasks.celery_app flower --port=5555

health:  ## Проверить здоровье сервисов
	curl http://localhost:8000/health | jq .

metrics:  ## Получить метрики Prometheus
	curl http://localhost:8000/metrics

docs:  ## Открыть документацию Swagger
	open http://localhost:8000/docs

all: install docker-up  ## Полная установка и запуск
	@echo "Сервис запущен на http://localhost:8000"