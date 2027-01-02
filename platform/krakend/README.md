# Конфигурация KrakenD

Конфигурация собрана через [Flexible Configuration](https://www.krakend.io/docs/configuration/flexible-config/)
и разбита на небольшие файлы.

```
platform/krakend/
├── krakend.tmpl                    # собирательный шаблон: подключает инфраструктуру и сервисы
├── blacklist_check.lua             # Lua-проверка отозванных JWT (internal endpoint user-service)
└── templates/
    ├── infrastructure.tmpl         # общие параметры сервиса и extra_config (router, telemetry)
    ├── user-service.tmpl           # endpoints /api/v1/user-service/*
    └── notification-service.tmpl   # endpoints /api/v1/notification-service/*
```

## Как это работает

- `krakend.tmpl` — точка входа для `krakend run -c /etc/krakend/krakend.tmpl`.
  Он подставляет `templates/infrastructure.tmpl` и списки endpoints сервисов.
- `infrastructure.tmpl` содержит `version`, `name`, `port`, `timeout`, `cache_ttl`
  и `extra_config` (router, JSON-логи, OpenTelemetry). Переменные окружения
  подставляются через `{{ env "..." }}`.
- Файлы сервисов содержат endpoint-объекты, разделённые запятыми, без внешних
  квадратных скобок — их вставляет собирательный шаблон. Внутри доступны
  `{{ env "USER_SERVICE_URL" }}` и `{{ env "NOTIFICATION_SERVICE_URL" }}`.
- Файлы шаблонов читаются из `FC_TEMPLATES`; в `platform/docker-compose.yaml`
  каталог `platform/krakend` монтируется целиком в `/etc/krakend`.

## Добавить новый сервис

1. Создайте `templates/<service>.tmpl` с endpoint-объектами через запятую
   (последний объект — без запятой).
2. Добавьте его в массив `endpoints` в `krakend.tmpl`:
   ```gotemplate
   {{ template "<service>.tmpl" . }}
   ```
   Между вызовами шаблонов оставляйте запятую.
3. Если сервису нужен свой URL, добавьте переменную в `platform/docker-compose.yaml`
   (`environment` сервиса `krakend`) и используйте `{{ env "MY_SERVICE_URL" }}`.
4. Проверьте конфигурацию.

## Проверка

```bash
docker run --rm -v "$PWD/platform/krakend:/etc/krakend:ro" \
  -e FC_ENABLE=1 -e FC_TEMPLATES=/etc/krakend/templates \
  -e USER_SERVICE_URL=http://user-service:8001 \
  -e NOTIFICATION_SERVICE_URL=http://notification-service:8002 \
  -e KRAKEND_JWKS_URL=http://user-service:8001/api/v1/users/.well-known/jwks.json \
  -e OTEL_COLLECTOR_HOST=otel-collector \
  krakend:3.0.8 check -c /etc/krakend/krakend.tmpl
```

Для отладки итогового JSON можно добавить `-e FC_OUT=/tmp/krakend.json` и
примонтировать каталог для вывода.
