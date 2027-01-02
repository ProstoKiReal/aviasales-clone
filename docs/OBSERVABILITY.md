# Наблюдаемость: трассировка и централизованные логи

Задача `AVIASALES-CLONE-10`: OpenTelemetry-трассировка сквозь gateway, backend-сервисы
и RabbitMQ, а также сбор всех логов в одном месте с поиском и переходом лог ↔ трейс.

## Стек

| Компонент | Назначение |
|---|---|
| OpenTelemetry SDK (Python, Go) | инструментирование сервисов, W3C Trace Context |
| OpenTelemetry Collector | единая точка приёма OTLP-трейсов и логов Docker-контейнеров, фильтрация, батчинг |
| Grafana Tempo | хранение и поиск трейсов |
| Grafana Loki | хранение и поиск логов (LogQL) |
| Grafana | единый UI: Explore, дашборд, переходы между логами и трейсами |

Все компоненты поднимаются в `platform/docker-compose.yaml` в сети `app_net`.
Порты публикуются только на `127.0.0.1`.

| Сервис | Адрес | Комментарий |
|---|---|---|
| Grafana | `http://localhost:3001` | `admin` / `admin` по умолчанию, меняется в `platform/.env` |
| KrakenD | `http://localhost:8080` | API gateway |
| Loki API | `http://localhost:3100` | для отладки запросов |
| Tempo API | `http://localhost:3200` | для отладки трейсов |
| OTel Collector | `localhost:4317` (gRPC), `localhost:4318` (HTTP) | приём OTLP от сервисов |

Пароли и порты задаются в `platform/.env`:

```env
GRAFANA_PORT=3001
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=admin
OTEL_COLLECTOR_HOST=otel-collector
OTEL_COLLECTOR_GRPC_PORT=4317
OTEL_COLLECTOR_HTTP_PORT=4318
TEMPO_PORT=3200
LOKI_PORT=3100
```

## Как устроен сбор данных

```mermaid
flowchart LR
    K[KrakenD] -->|OTLP traces| C[OTel Collector]
    U[user-service] -->|OTLP traces| C
    N[notification-service] -->|OTLP traces| C
    U -->|traceparent в outbox.headers| R[(RabbitMQ)]
    R -->|traceparent в AMQP headers| N
    D[Docker json-file логи] -->|filelog receiver| C
    C -->|OTLP gRPC| T[Tempo]
    C -->|OTLP HTTP /otlp| L[Loki]
    L --> G[Grafana]
    T --> G
```

### Трейсы

- W3C `traceparent` / `tracestate` + baggage.
- `KrakenD`: `telemetry/opentelemetry`, OTLP gRPC в Collector, слои `global`,
  `proxy`, `backend`. Входящий `traceparent` от клиента игнорируется
  (`disable_propagation: true`), заголовки `Authorization`, `Cookie`, `Set-Cookie`,
  `X-User-Id` не попадают в атрибуты спанов.
- `user-service`: `opentelemetry-instrumentation-fastapi`, SQLAlchemy, httpx, redis.
- `notification-service`: `otelhttp` для входящих HTTP и исходящих запросов в Telegram,
  ручные consumer-спаны для RabbitMQ.
- Асинхронная цепочка: при публикации события в outbox `traceparent` кладётся в
  `outbox.headers` (`jsonb`); relay извлекает контекст, создаёт producer-спан и
  пробрасывает новый `traceparent` в AMQP-заголовки; consumer в
  `notification-service` извлекает контекст и создаёт `SpanKind.CONSUMER`-спан.
  В итоге один HTTP-запрос регистрации виден в Tempo как цепочка
  `KrakenD → user-service POST /register → publish → relay → notification-service process`.

### Логи

- Сервисы пишут структурированный JSON в `stdout`.
- `KrakenD` пишет application-логи в JSON (`telemetry/logging`, `format: logstash`)
  и access-логи GIN в `stdout`.
- OTel Collector читает файлы Docker (`filelog` receiver,
  `/var/lib/docker/containers/*/*-json.log`), парсит обёртку Docker, определяет
  `service.name` по полям `service` / `module` / формату GIN и отправляет логи
  в Loki по OTLP HTTP (`/otlp`).
- В Loki `service_name` — индексный label; остальное — structured metadata.
  JSON внутри строки лога разбирается в Grafana запросом `| json`.

> Важно: сервисы, чьи логи должны попадать в Loki, должны использовать Docker
> logging driver `json-file`. В compose для `krakend`, `user-service` и
> `notification-service` это задано явно (`logging: driver: json-file`). Если
> добавите новый сервис — добавьте такой же блок и правило определения
> `service.name` в `platform/observability/otel-collector/config.yaml`.

#### Обязательные поля JSON-лога

```json
{
  "timestamp": "2027-01-02T12:59:56.817Z",
  "level": "INFO",
  "service": "user-service",
  "message": "http request",
  "trace_id": "6b7de6a21821997787b12f4a4ef10997",
  "span_id": "08b9f0ae5d0fc9ca",
  "request_id": "9527ef8a691a42ff944f7c4f84c365aa",
  "method": "GET",
  "path": "/api/v1/dev/ping",
  "status": 200,
  "duration_ms": 1.98
}
```

Python-сервис дополнительно маскирует поля с `authorization`, `cookie`, `password`,
`secret`, `token`, `otp` как `[REDACTED]`; тела запросов, cookies и заголовки
авторизации не логируются. Логи `httpx`/FastStream, которые могли бы содержать
query-параметры или payload сообщений (OTP/verification token), приглушены или
переведены на общий JSON-обработчик.

## Работа в Grafana

Дашборды и источники данных провижинятся из
`platform/observability/grafana/` (`provisioning/` и `dashboards/`), поэтому
поднимаются вместе с compose без ручной настройки. Домашний дашборд —
**AeroTrip · Обзор** (`/d/aerotrip-observability`).

1. Откройте `http://localhost:3001`, войдите `admin / admin`.
2. **AeroTrip · Обзор** — сводка: количество логов, ошибки и предупреждения,
   HTTP 5xx и p95 latency `user-service`, активные сервисы, график объёма логов,
   распределение уровней, интенсивность и латентность HTTP по маршрутам,
   топ маршрутов, HTTP-статусы, последние трейсы и логи, ошибки и 5xx.
   Переменная `Сервис` фильтрует все панели.
3. **AeroTrip · Логи** — поиск и разбор логов: фильтры `Сервис`, `Уровень` и
   `Поиск` (подстрока/regex), объём логов по сервисам и уровням, отдельные
   панели структурированных JSON-логов, access-логов KrakenD (GIN) и ошибок/5xx.
4. **AeroTrip · Трейсы** — последние трейсы, самые долгие из последних и трейсы
   со статусом `error`; фильтры `Сервис` и `Мин. длительность`. Клик по
   `Trace ID` открывает трейс, из спана можно перейти к его логам в Loki.
5. Между дашбордами есть ссылки в шапке с сохранением времени и переменных.
   Свободный поиск и граф спанов — в **Explore → Tempo**, приложении
   **Explore Traces** и **Explore → Loki**.

Примеры запросов Loki для Explore:
```logql
{service_name="user-service"} | json
{service_name=~"user-service|notification-service"} |= "trace_id"
{service_name="krakend"} |= "ERROR"
{service_name="notification-service"} | json | level="ERROR"
```
Примеры TraceQL: `{resource.service.name="user-service"}`,
`{span.messaging.system="rabbitmq"}`, `{status = error}`, `{duration > 500ms}`.
В строке лога поле `TraceID` — ссылка, открывающая трейс в Tempo (derived field
настроен в источнике данных Loki).

## Конфигурация KrakenD

Конфигурация gateway разбита на файлы (подробнее —
[`platform/krakend/README.md`](../platform/krakend/README.md)):

```
platform/krakend/
├── krakend.tmpl                       # собирательный: endpoints + include шаблонов
├── blacklist_check.lua
└── templates/
    ├── infrastructure.tmpl            # общие параметры сервиса + extra_config (router, telemetry)
    ├── user-service.tmpl              # endpoints user-service
    └── notification-service.tmpl      # endpoints notification-service
```

Compose монтирует каталог `platform/krakend` в `/etc/krakend` и задаёт
`FC_TEMPLATES=/etc/krakend/templates`. Шаблоны используют flexible configuration:
`{{ template "..." . }}` и `{{ env "..." }}`.

Проверка конфигурации:

```bash
docker run --rm -v "$PWD/platform/krakend:/etc/krakend:ro" \
  -e FC_ENABLE=1 -e FC_TEMPLATES=/etc/krakend/templates \
  -e USER_SERVICE_URL=http://user-service:8001 \
  -e NOTIFICATION_SERVICE_URL=http://notification-service:8002 \
  -e KRAKEND_JWKS_URL=http://user-service:8001/api/v1/users/.well-known/jwks.json \
  -e OTEL_COLLECTOR_HOST=otel-collector \
  krakend:3.0.8 check -c /etc/krakend/krakend.tmpl
```

## Переменные окружения сервисов

`user-service` (`.env.example`):

```env
OTEL_EXPORTER_OTLP_ENDPOINT=      # compose по умолчанию задаёт http://otel-collector:4317
OTEL_TRACES_SAMPLE_RATIO=1.0
LOG_LEVEL=INFO
```

`notification-service`:

```env
OTEL_EXPORTER_OTLP_ENDPOINT=      # compose по умолчанию задаёт http://otel-collector:4317
OTEL_SERVICE_NAME=notification-service
OTEL_TRACES_SAMPLE_RATIO=1.0
APP_ENV=development
```

Пустой `OTEL_EXPORTER_OTLP_ENDPOINT` отключает экспорт (удобно для тестов вне
compose); в compose подставляется адрес Collector-а.

## Эксплуатация и ограничения

- Retention: Loki — 7 дней (`retention_period: 168h`), Tempo — 72 часа
  (`block_retention: 72h`).
- В dev сэмплирование 100%; в prod уменьшите `OTEL_TRACES_SAMPLE_RATIO` и
  `trace_sample_rate` у KrakenD (ошибки при этом лучше оставлять sampled).
- `user-service` работает под `uvicorn --reload`, поэтому фоновые `connect`-спаны
  от переподключений к БД могут появляться отдельными короткими трейсами — это
  нормально для dev.
- Сбор логов через `filelog` рассчитан на локальный Docker Compose (Linux,
  `/var/lib/docker/containers`). В Kubernetes/проде используйте filelog DaemonSet
  или OTLP-экспорт логов, не меняя контракт JSON-логов.
- Collector хранит только логи сервисов `user-service`, `notification-service`,
  `krakend`; инфраструктурные контейнеры (PostgreSQL, Redis, RabbitMQ) в Loki не
  отправляются. Для нового сервиса добавьте правило в `transform/service_name`.
- Grafana/Loki/Tempo/Collector не предназначены для публикации наружу; меняйте
  dev-пароль Grafana и не открывайте порты в интернет.
- Метрики (Prometheus, дашборды, алерты) — отдельная задача `AVIASALES-CLONE-11`.
