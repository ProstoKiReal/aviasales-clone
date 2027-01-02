# aviasales-clone

Учебный проект — клон агрегатора продажи авиабилетов.

## Сервисы

### Платформа (`platform/`)

Инфраструктура платформы: API Gateway KrakenD, брокер сообщений RabbitMQ и общее S3-совместимое объектное хранилище (SeaweedFS) с разбиением по бакетам (`user-profiles` для аватаров, `documents` — задел под паспорта и другие документы). Redis и PostgreSQL в платформенный compose не входят — их поднимают compose-файлы самих сервисов.

#### Технологии

| Технология | Применение |
|---|---|
| Docker Compose | Описание сервисов платформы и подключение к общей сети `app_net` |
| KrakenD 3.0.8 | API Gateway: маршрутизация, JWT-проверка через JWKS, rate limit, Lua-проверка blacklist |
| RabbitMQ 4.3 | События между сервисами |
| SeaweedFS (S3 API) | Общее объектное хранилище: бакеты `user-profiles` и `documents` |
| OpenTelemetry Collector, Tempo, Loki, Grafana | Трассировка между сервисами, централизованные логи и поиск по ним |

### Frontend (`frontend/`)

Личный кабинет: регистрация, подтверждение почты, вход по OTP, профиль, смена пароля, уведомления, привязка Telegram и админка пользователей. Подробнее — [`frontend/README.md`](frontend/README.md).

#### Технологии

| Технология | Применение |
|---|---|
| Vue 3, TypeScript, Vite | SPA-приложение |
| Vue Router, Pinia | Маршрутизация и состояние сессии |
| TanStack Query, Axios | Серверные данные, кеш, обновление токенов |
| Nuxt UI 4, Tailwind CSS 4 | Компоненты, темы, адаптивная вёрстка |
| Zod | Валидация форм |
| Nginx | Раздача SPA и проксирование `/api` на KrakenD |
| Vitest, MSW, Playwright | Unit- и E2E-тесты |

### User Service (`backend-services/user-service/`)

Аккаунты и профили: регистрация, вход, OTP, refresh/logout, подтверждение почты, изменение данных, профиль (юзернейм, био, город с проверкой через Photon/OpenStreetMap и подсказками, аватар в общем S3), роли и админский список пользователей. JWT передаётся в HttpOnly cookies.

#### База данных

```mermaid
erDiagram
    USERS {
        uuid id PK
        varchar username "NOT NULL, до 255 символов"
        varchar email UK "NOT NULL, до 255 символов"
        varchar password_hash "NOT NULL, bcrypt"
        userroleenum role "NOT NULL, USER или ADMIN"
        boolean email_verified "NOT NULL, по умолчанию false"
        uuid token UK "NOT NULL, токен подтверждения email"
        timestamptz token_issued_at "NOT NULL, время выпуска token"
        varchar otp_secret "NULL, TOTP-секрет"
        timestamptz created_at "NOT NULL"
        timestamptz updated_at "NOT NULL"
    }

    PROFILES {
        uuid user_id PK "FK users.id, ON DELETE CASCADE"
        text bio "NOT NULL, по умолчанию пустая строка"
        varchar location "NULL, до 100 символов"
        varchar avatar_key "NULL, ключ объекта в S3-бакете user-profiles"
        timestamptz created_at "NOT NULL"
        timestamptz updated_at "NOT NULL"
    }

    OUTBOX {
        bigint id PK "autoincrement"
        varchar queue "NOT NULL, имя очереди или события"
        bytea payload "NOT NULL, сериализованное событие"
        jsonb headers "NULL"
        bigint attempts_count "NOT NULL, по умолчанию 0"
        bigint deliveries_count "NOT NULL, по умолчанию 0"
        timestamptz created_at "NOT NULL"
        timestamptz next_attempt_at "NOT NULL"
        timestamptz first_attempt_at "NULL"
        timestamptz last_attempt_at "NULL"
        timestamptz acquired_at "NULL"
        uuid acquired_token "NULL, lease-токен воркера"
        varchar timer_id "NULL, уникален в рамках queue"
    }

    USERS ||--|| PROFILES : "один пользователь — один профиль"
    USERS ||..o{ OUTBOX : "события пользователя, user_id внутри payload, без FK"
```

#### Технологии

| Технология | Применение |
|---|---|
| Python 3.13, FastAPI | HTTP API |
| SQLAlchemy 2 (async), PostgreSQL, Alembic | Работа с данными и миграции |
| Redis | Blacklist токенов |
| RabbitMQ, FastStream Outbox | События регистрации и OTP |
| aiobotocore, S3 (SeaweedFS) | Хранение аватаров в общем S3-хранилище по бакетам |
| Photon (Komoot), httpx | Бесплатный геокодер: проверка существования города и подсказки при вводе |
| JWT RS256, bcrypt, PyOTP | Аутентификация, пароли и одноразовые коды |
| pytest, testcontainers | Тесты |

### Notification Service (`backend-services/notification-service/`)

Доставка уведомлений по email и в Telegram: подтверждение почты, OTP-коды, настройки каналов, привязка Telegram и история отправок. Использует inbox-паттерн и дедупликацию сообщений.

#### База данных

```mermaid
erDiagram
    USER_NOTIFICATION_SETTINGS {
        uuid user_id PK "логическая ссылка на users.id из user-service"
        boolean email_enabled "NOT NULL, по умолчанию true"
        boolean telegram_enabled "NOT NULL, по умолчанию false"
        bigint telegram_chat_id "NULL"
        jsonb categories "NOT NULL, по умолчанию auth=true"
        timestamptz created_at "NOT NULL"
        timestamptz updated_at "NOT NULL"
    }

    SENT_NOTIFICATIONS {
        uuid id PK
        uuid user_id "NOT NULL, индекс вместе с created_at"
        text type "email_verification или otp"
        text category "auth"
        text channel "email или telegram"
        text recipient "email или chat_id"
        jsonb payload "NOT NULL, может содержать OTP"
        text status "sent, failed или skipped"
        text error "NOT NULL, по умолчанию пустая строка"
        timestamptz created_at "NOT NULL"
    }

    TELEGRAM_LINK_CODES {
        text code PK
        uuid user_id "NOT NULL, индекс"
        timestamptz expires_at "NOT NULL"
        timestamptz used_at "NULL"
    }

    INBOX_MESSAGES {
        text message_id PK "часть составного PK"
        text consumer PK "часть составного PK"
        timestamptz processed_at "NOT NULL"
    }

    USER_NOTIFICATION_SETTINGS ||..o{ SENT_NOTIFICATIONS : "user_id, один пользователь — много отправок"
    USER_NOTIFICATION_SETTINGS ||..o{ TELEGRAM_LINK_CODES : "user_id, один пользователь — много кодов"
```

#### Технологии

| Технология | Применение |
|---|---|
| Go 1.27, `net/http` | HTTP-сервис |
| PostgreSQL, pgx, goose | Хранение данных и миграции |
| RabbitMQ, `amqp091-go` | Получение событий из очередей |
| SMTP, `go-mail` | Отправка писем |
| Telegram Bot API | Отправка сообщений и привязка чата |
| testify, testcontainers | Тесты |

### Catalog Service (`backend-services/catalog-service/`)

Поиск подходящих рейсов по датам и параметрам, B2C-каталог. Сервис ещё не реализован, стек и схема БД не выбраны.

### Inventory Service (`backend-services/inventory-service/`)

CRUD билетов и интеграция с внешними API авиакомпаний и поставщиков, B2B-модуль. Сервис ещё не реализован, стек и схема БД не выбраны.

### Booking Service (`backend-services/booking-service/`)

Оформление и бронирование билетов. Сервис ещё не реализован, стек и схема БД не выбраны.

### Payment Service (`backend-services/payment-service/`)

Оплата заказанных билетов. Сервис ещё не реализован, стек и схема БД не выбраны.

### MCP Service (`backend-services/mcp-service/`)

MCP-инструменты для AI-агентов: поиск и заказ билетов. Сервис ещё не реализован, стек и схема БД не выбраны.

## Быстрый старт для ленивых

Нужны **Docker** с плагином Docker Compose (демон должен быть запущен), **just** и `openssl` для генерации dev JWT-ключей. Скрипт рассчитан на Linux.

```bash
./scripts/setup.sh
```

Скрипт сам:

- проверит окружение;
- создаст `.env` из `.env.example` для platform, user-service и notification-service, если их ещё нет (существующие файлы не перезаписывает);
- сгенерирует dev JWT-ключи, если их ещё нет;
- соберёт и запустит контейнеры через `just up`;
- дождётся готовности frontend и API и выведет адреса.

После запуска:

- Frontend (AeroTrip): `http://localhost:3000`
- KrakenD gateway: `http://localhost:8080`
- RabbitMQ management UI: `http://localhost:15672`
- Grafana (дашборды «Обзор», «Логи», «Трейсы»): `http://localhost:3001`, логин/пароль по умолчанию `admin`/`admin` (меняются в `platform/.env`)

Подробнее о трассировке, логах, OTel Collector и разбиении конфигурации KrakenD:
[`docs/OBSERVABILITY.md`](docs/OBSERVABILITY.md).

## Что заполнить в `.env`

Контейнеры запустятся и с пустыми внешними ключами, но для рабочего сценария — письма с подтверждением почты, OTP для входа и Telegram — обязательно заполнить `backend-services/notification-service/.env`. Файлы `.env` для `platform` и `user-service` уже содержат рабочие dev-значения, а JWT-ключи создаются скриптом. Секреты из `.env` не коммитятся.

### Почта (SMTP)

Без почты пользователь не получит ссылку подтверждения и OTP-код для входа.

| Переменная | Что указать | Где взять |
|---|---|---|
| `SMTP_HOST` | `smtp.yandex.ru` для Яндекса; для другого провайдера — его SMTP-хост | Настройки почтового провайдера |
| `SMTP_PORT` | `465` для SSL (Яндекс); `587` для STARTTLS | Настройки SMTP провайдера |
| `SMTP_TLS_MODE` | `auto`, `ssl`, `starttls` или `none`; для Яндекса на 465 — `auto` | Настройки SMTP провайдера |
| `SMTP_USERNAME` | Полный адрес почты, например `name@yandex.ru` | Ваш почтовый ящик |
| `SMTP_FROM` | Адрес отправителя, обычно совпадает с `SMTP_USERNAME` | Ваш почтовый ящик |
| `SMTP_PASSWORD` | Пароль приложения, а не обычный пароль от почты | Яндекс: «Яндекс ID → Безопасность → Пароли приложений» → создать пароль для «Почты». У других провайдеров — пароль приложения/SMTP в настройках почты |

Для примера в `.env.example` уже стоят параметры Яндекса. Ссылка из письма по умолчанию ведёт на `http://localhost:3000/verify-email?token={token}`; если frontend открывается на другом адресе, поменяйте `EMAIL_VERIFICATION_LINK_TEMPLATE`.

### Telegram

Без токена бота не будет работать привязка Telegram и отправка кодов в Telegram. Вход по email при этом продолжит работать.

| Переменная | Что указать | Где взять |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Токен вида `123456789:AA...` | В Telegram открыть [@BotFather](https://t.me/BotFather): `/newbot` для нового бота или `/mybots` → выбрать бота → `API Token` |
| `TELEGRAM_BOT_USERNAME` | Username бота без `@`, например `my_trip_bot` | Его сообщает BotFather; также можно открыть `https://api.telegram.org/bot<TOKEN>/getMe` и взять поле `username` |
| `TELEGRAM_LINK_CODE_TTL_MINUTES` | Время жизни кода привязки, по умолчанию `15` | Необязательно |

После заполнения `.env` перезапустите notification-service:

```bash
docker compose up -d --force-recreate notification-service
```

Нужна пошаговая инструкция без скрипта, с JWT-ключами, адресами, остановкой и тестами? Она здесь: [`MANUAL_SETUP.md`](docs/MANUAL_SETUP.md).

## Дополнительно

- [Ручная установка и запуск](docs/MANUAL_SETUP.md)
- [Наблюдаемость: трейсинг и логи](docs/OBSERVABILITY.md)
- [Задачи](docs/TASKS.md)
- [Поток GIT разработки](docs/GIT_FLOW.md)
- [Frontend](frontend/README.md)
