# aviasales-clone

Учебный проект — клон агрегатора продажи авиабилетов.

## Сервисы

### Платформа

Инфраструктура, развёртывание проекта: Docker, KrakenD, RabbitMQ, Redis, PostgreSQL.

### Frontend

Личный кабинет и администрирование пользователей: Vue 3, TypeScript, Vite, Nuxt UI.
Реализован в `frontend/`, подробности — в [`frontend/README.md`](frontend/README.md).

### Пользователь

Аккаунт и профиль пользователя. Реализован в `backend-services/user-service`.

### Каталог

Поиск подходящего рейса по подходящим датам. Модуль B2C.

### Бронирование

Бронирование билета.

### Инвентарь

Интеграция с поставщиками билетов. Модуль B2B.

### Уведомления

Доставка уведомлений пользователю: подтверждение почты, OTP-коды (и в будущем — бронь, успешная оплата и т. д.).
Реализовано в `backend-services/notification-service` (Go): email и Telegram, inbox-паттерн, лог отправок в БД.

### Оплата

Оплата заказанных билетов.

### MCP

Набор инструментов для нейронок для заказа билетов через AI-агентов.

## Требования для запуска

На компьютере должны быть установлены:

- Docker Engine или Docker Desktop;
- Docker Compose plugin (поддерживающий `include` в compose-файле);
- `openssl` — для генерации dev JWT-ключей;
- опционально `just` — для удобного запуска через `just up`.

Для запуска тестов дополнительно понадобятся:

- Python 3.13;
- `uv` — менеджер зависимостей и виртуальных окружений.

## Первичная настройка

### 1. Переменные окружения

Скопируй примеры `.env`:

```bash
cp backend-services/user-service/.env.example backend-services/user-service/.env
cp backend-services/notification-service/.env.example backend-services/notification-service/.env
cp platform/.env.example platform/.env
```

Файлы `.env` содержат локальные настройки сервисов и не должны коммититься в git.

Основные параметры:

- `backend-services/user-service/.env` — PostgreSQL, RabbitMQ, Redis, JWT, порт приложения и TTL подтверждения email;
- `backend-services/notification-service/.env` — PostgreSQL, RabbitMQ, SMTP (логин/пароль приложения почты), Telegram-бот, ссылка подтверждения почты;
- `platform/.env` — RabbitMQ, порты KrakenD, адреса user-service, notification-service и JWKS для шлюза.

При необходимости поменяй порты и dev-пароли в скопированных `.env` под своё окружение.

### 2. JWT-ключи

Для user-service нужны RSA-ключи подписи JWT в `backend-services/user-service/certs/`:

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

## Запуск

Из корня репозитория:

```bash
docker compose up --build -d
```

Или, если установлен `just`:

```bash
just up
```

Будут подняты:

- PostgreSQL для user-service (порт 5432 на хосте);
- PostgreSQL для notification-service (только внутри docker-сети);
- RabbitMQ;
- Redis;
- KrakenD API Gateway;
- user-service;
- notification-service;
- frontend (Nginx: SPA и прокси `/api` на KrakenD).

Проверить состояние контейнеров:

```bash
docker compose ps
```

### Адреса

- Frontend (AeroTrip): `http://127.0.0.1:3000`
- KrakenD gateway: `http://127.0.0.1:8080`
- Проверка gateway:
  ```bash
  curl http://127.0.0.1:8080/api/v1/user-service/dev/ping
  ```
- RabbitMQ management UI: `http://localhost:15672`
- PostgreSQL: `localhost:5432`

Публичные API-ручки доступны через KrakenD с префиксом сервиса, например:

```text
POST   http://127.0.0.1:8080/api/v1/user-service/users/register
POST   http://127.0.0.1:8080/api/v1/user-service/users/login
POST   http://127.0.0.1:8080/api/v1/user-service/users/resend-verification
GET    http://127.0.0.1:8080/api/v1/user-service/users/me
GET    http://127.0.0.1:8080/api/v1/notification-service/notifications/settings
PATCH  http://127.0.0.1:8080/api/v1/notification-service/notifications/settings
POST   http://127.0.0.1:8080/api/v1/notification-service/notifications/telegram/link
GET    http://127.0.0.1:8080/api/v1/notification-service/notifications
```

Подробнее о notification-service — в `backend-services/notification-service/README.md`.

### Остановка

```bash
docker compose down
```

Остановить и удалить volumes с данными БД/брокеров:

```bash
docker compose down -v
```

## Тесты

Тесты находятся в `backend-services/user-service/tests`:

- `tests/unit` — unit-тесты по слоям;
- `tests/integration` — интеграционные тесты с testcontainers PostgreSQL, Redis и RabbitMQ;
- `tests/integration/users` — тесты ручек пользователя;
- `tests/integration/dev` — dev-ручки.

Для тестов не нужно вручную запускать PostgreSQL/Redis/RabbitMQ: testcontainers поднимет контейнеры сам, но Docker-демон должен быть запущен.

```bash
cd backend-services/user-service
uv sync --locked
uv run pytest
```

Запуск только unit-тестов:

```bash
uv run pytest tests/unit
```

Запуск с расчётом branch coverage:

```bash
uv run pytest tests/
```

По умолчанию отчёт coverage выводится в консоль; миграции исключены из расчёта в `pyproject.toml`.

Тесты notification-service (Go) вынесены в отдельный модуль `backend-services/notification-service/tests`:

```bash
cd backend-services/notification-service/tests
go test ./...
```

## Дополнительно

- [Задачи](TASKS.md)
- [Поток GIT разработки](GIT_FLOW.md)
- [Frontend](frontend/README.md)
