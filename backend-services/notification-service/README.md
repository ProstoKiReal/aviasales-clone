# notification-service

Мини-сервис на Go для отправки уведомлений пользователям по email и Telegram.
Работает event-driven: потребляет события из RabbitMQ и складывает все отправки в лог в PostgreSQL.

## Что делает

- `user.registered` (публикует user-service) →
  - создаёт дефолтные настройки уведомлений пользователя (email вкл., telegram выкл.);
  - всегда отправляет письмо подтверждения почты (`verification_token` из события), даже если Telegram привязан и включён.
- `auth.otp_requested` (публикует user-service) →
  - отправляет OTP-код: telegram, если канал включён и чат привязан, иначе email.
- Категория `auth` отключить нельзя: попытка вернуть `categories.auth=false` → `422`.
  Даже если пользователь выключил email-канал, auth-уведомления всё равно уйдут на email,
  если Telegram не включён/не привязан.
- Лог всех отправок хранится в таблице `sent_notifications` (статусы `sent` / `failed` / `skipped`).
- Inbox-паттерн: каждое сообщение дедуплицируется по `message_id` в таблице `inbox_messages`
  в одной транзакции с обработкой. Дубликат просто подтверждается (ack) без повторной отправки.
- Невалидный payload → `nack` в очередь `<queue>.dlq`; ошибки инфраструктуры → requeue.

## Архитектура

Минимальная clean architecture:

```
cmd/notification/          — entrypoint
internal/
├── config/                — env-конфиг (+ .env для локального запуска)
├── domain/notifications/  — сущности Settings/Notification, правила каналов и категорий
├── application/
│   ├── ports/             — интерфейсы репозиториев, каналов, TxManager
│   └── usecases/          — сценарии: обработка событий, отправка, настройки, привязка Telegram
└── infrastructure/
    ├── postgres/          — pgx-репозитории, миграции goose (встроены в бинарь)
    ├── rabbitmq/          — consumer с manual ack, inbox, DLQ, reconnect
    ├── email/             — SMTP-отправитель (go-mail)
    ├── telegram/          — Bot API клиент + long polling привязки чатов
    └── httpapi/           — HTTP API (stdlib net/http) + middleware
tests/                     — отдельный Go-модуль: unit/integration тесты и testutil
```

## HTTP API

Все ручки (кроме `/dev/ping`) ожидают `X-User-Id`, который KrakenD пробрасывает из JWT `sub`.
Через гейтвей: `/api/v1/notification-service/...`.

| Метод | Путь | Описание |
|---|---|---|
| GET | `/api/v1/notifications/settings` | настройки уведомлений (создаёт дефолтные, если их нет) |
| PATCH | `/api/v1/notifications/settings` | частичное обновление: `email_enabled`, `telegram_enabled`, `categories` |
| POST | `/api/v1/notifications/telegram/link` | одноразовая ссылка привязки Telegram (`t.me/<bot>?start=<code>`) |
| GET | `/api/v1/notifications?limit=&offset=` | лог отправленных уведомлений пользователя |
| GET | `/api/v1/dev/ping` | healthcheck |

Примеры:

```bash
curl -H "X-User-Id: <uuid>" http://127.0.0.1:8080/api/v1/notification-service/notifications/settings

curl -X PATCH -H "X-User-Id: <uuid>" -H "Content-Type: application/json" \
  -d '{"telegram_enabled": true}' \
  http://127.0.0.1:8080/api/v1/notification-service/notifications/settings

curl -X POST -H "X-User-Id: <uuid>" \
  http://127.0.0.1:8080/api/v1/notification-service/notifications/telegram/link
```

## Привязка Telegram

1. Пользователь вызывает `POST /telegram/link` → получает код (TTL 15 минут по умолчанию) и ссылку `https://t.me/<bot>?start=<code>`.
2. Переходит по ссылке — Telegram отправляет боту `/start <code>`.
3. Сервис (long polling `getUpdates`) находит код, сохраняет `chat_id` и включает telegram-канал.

## Запуск

Из корня репозитория:

```bash
cp backend-services/notification-service/.env.example backend-services/notification-service/.env
# заполнить SMTP_* (и при желании TELEGRAM_*) в .env
docker compose up --build -d
```

Сервис поднимает собственный PostgreSQL (`notification-postgres`) только внутри docker-сети
и использует общий RabbitMQ из `platform/docker-compose.yaml`. Хостовый порт 5432 остаётся
за БД user-service, наружу БД уведомлений не публикуется.

Локальный запуск без Docker:

```bash
cd backend-services/notification-service
go run ./cmd/notification
```

## Тесты

Тесты вынесены в отдельный Go-модуль `tests/` и не лежат рядом с прод-кодом.

```bash
cd backend-services/notification-service/tests
go test ./...
```

- Unit-тесты написаны на `testify` (`assert`, `require`, `mock`): домен, use cases, конфиг, HTTP API,
  Telegram/SMTP-клиенты.
- Интеграционные тесты используют `testcontainers-go`: поднимают PostgreSQL и RabbitMQ,
  проверяют миграции, репозитории, транзакции, inbox-дедупликацию, DLQ и полный сценарий обработки событий.
  Для них нужен запущенный Docker.
- Запуск только unit-тестов (без Docker):

```bash
cd backend-services/notification-service/tests
go test -short ./...
```
