# Ручная установка и запуск

Подробная инструкция для ручного сетапа. Если хочется запустить всё одной командой, используйте [`scripts/setup.sh`](../scripts/setup.sh) — ему нужны Docker, `just` и `openssl`. Краткое описание есть в корневом [`README.md`](../README.md).

## Требования

На компьютере должны быть установлены:

- Docker Engine или Docker Desktop;
- Docker Compose plugin (поддерживающий `include` в compose-файле);
- `just` — для запуска через `just up` (можно заменить на `docker compose`);
- `openssl` — для генерации dev JWT-ключей.

Для запуска тестов дополнительно понадобятся:

- Python 3.13 и `uv` — для `user-service`;
- Go 1.27 — для `notification-service`;
- Node.js LTS и `npm` — для frontend.

Docker-демон должен быть запущен.

## 1. Переменные окружения

Из корня репозитория скопируй примеры `.env`:

```bash
cp platform/.env.example platform/.env
cp backend-services/user-service/.env.example backend-services/user-service/.env
cp backend-services/notification-service/.env.example backend-services/notification-service/.env
```

Файлы `.env` содержат локальные настройки и не должны коммититься в git.

Основные параметры:

- `platform/.env` — RabbitMQ, порты KrakenD, адреса `user-service`, `notification-service` и JWKS для шлюза, общий S3/SeaweedFS (порт и бакеты `user-profiles`, `documents`);
- `backend-services/user-service/.env` — PostgreSQL, RabbitMQ, Redis, JWT, S3-хранилище (`S3_ENDPOINT`, `S3_PUBLIC_ENDPOINT`, ключи и бакеты), геокодер (`GEOCODING_BASE_URL` по умолчанию Photon), порт приложения и TTL подтверждения email;
- `backend-services/notification-service/.env` — PostgreSQL, RabbitMQ, SMTP, Telegram-бот и ссылка подтверждения почты.

Для реальной отправки писем заполни `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM` и `SMTP_TLS_MODE`. Для Telegram — `TELEGRAM_BOT_TOKEN` и `TELEGRAM_BOT_USERNAME`. Без этих данных проект запустится, но письма и Telegram-уведомления работать не будут.

Ссылка из письма по умолчанию ведёт на frontend:

```env
EMAIL_VERIFICATION_LINK_TEMPLATE=http://localhost:3000/verify-email?token={token}
```

Если frontend открывается на другом адресе или порту, поменяй шаблон.

Frontend не требует обязательных переменных: значения по умолчанию лежат в `frontend/.env.example`, при необходимости можно скопировать его в `frontend/.env.local`.

## 2. JWT-ключи

Для `user-service` нужны RSA-ключи подписи JWT в `backend-services/user-service/certs/`:

```bash
cd backend-services/user-service
./scripts/generate-dev-keys.sh
cd ../..
```

Скрипт создаст:

```text
backend-services/user-service/certs/jwt-private.pem
backend-services/user-service/certs/jwt-public.pem
```

Ключи добавлены в `.gitignore`, их не нужно коммитить.

## 3. Запуск

Из корня репозитория:

```bash
just up
```

Или без `just`:

```bash
docker compose up --build -d
```

Будут подняты:

- PostgreSQL для user-service (порт 5432 на хосте);
- PostgreSQL для notification-service (только внутри docker-сети);
- RabbitMQ;
- SeaweedFS S3 API (бакеты `user-profiles` и `documents`, порт 8333 на хосте);
- Redis;
- KrakenD API Gateway;
- user-service;
- notification-service;
- frontend (Nginx: SPA и прокси `/api` на KrakenD).

Проверить состояние контейнеров:

```bash
docker compose ps
```

## Адреса

- Frontend (AeroTrip): `http://localhost:3000`
- KrakenD gateway: `http://localhost:8080`
- Проверка gateway:

  ```bash
  curl http://127.0.0.1:8080/api/v1/user-service/dev/ping
  ```

- RabbitMQ management UI: `http://localhost:15672`
- PostgreSQL: `localhost:5432`

Публичные API-ручки доступны через KrakenD с префиксом сервиса:

```text
POST   http://127.0.0.1:8080/api/v1/user-service/users/register
POST   http://127.0.0.1:8080/api/v1/user-service/users/login
POST   http://127.0.0.1:8080/api/v1/user-service/users/resend-verification
GET    http://127.0.0.1:8080/api/v1/user-service/users/me
GET    http://127.0.0.1:8080/api/v1/user-service/users/me/profile
GET    http://127.0.0.1:8080/api/v1/user-service/users/locations/suggestions?query=Моск
PUT    http://127.0.0.1:8080/api/v1/user-service/users/me/profile
POST   http://127.0.0.1:8080/api/v1/user-service/users/me/avatar
DELETE http://127.0.0.1:8080/api/v1/user-service/users/me/avatar
GET    http://127.0.0.1:8080/api/v1/notification-service/notifications/settings
PATCH  http://127.0.0.1:8080/api/v1/notification-service/notifications/settings
POST   http://127.0.0.1:8080/api/v1/notification-service/notifications/telegram/link
GET    http://127.0.0.1:8080/api/v1/notification-service/notifications
```

Подробнее о notification-service — в [`backend-services/notification-service/README.md`](../backend-services/notification-service/README.md). О frontend — в [`frontend/README.md`](../frontend/README.md).

## Остановка

```bash
docker compose down
```

Остановить и удалить volumes с данными БД и брокеров:

```bash
docker compose down -v
```

## Тесты

### user-service

Тесты находятся в `backend-services/user-service/tests`:

- `tests/unit` — unit-тесты по слоям;
- `tests/integration` — интеграционные тесты с testcontainers PostgreSQL, Redis и RabbitMQ;
- `tests/integration/users` — тесты ручек пользователя;
- `tests/integration/dev` — dev-ручки.

Для тестов не нужно вручную запускать PostgreSQL, Redis и RabbitMQ: testcontainers поднимет контейнеры сам, но Docker-демон должен быть запущен.

```bash
cd backend-services/user-service
uv sync --locked
uv run pytest
```

Только unit-тесты:

```bash
uv run pytest tests/unit
```

С расчётом branch coverage:

```bash
uv run pytest tests/
```

По умолчанию отчёт coverage выводится в консоль; миграции исключены из расчёта в `pyproject.toml`.

### notification-service

```bash
cd backend-services/notification-service/tests
go test ./...
```

Только unit-тесты без Docker:

```bash
go test -short ./...
```

### frontend

```bash
cd frontend
npm ci
npm test
npm run test:e2e
```

Перед первым E2E-запуском установи браузер: `npx playwright install chromium`.

## Дополнительно

- [Задачи](TASKS.md)
- [Поток GIT разработки](GIT_FLOW.md)
- [Frontend](../frontend/README.md)
