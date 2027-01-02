#!/usr/bin/env bash
# Быстрый сетап и запуск проекта на Linux.
# Требования: Docker + плагин Docker Compose (демон запущен), just, openssl.
# Скрипт идемпотентен: существующие .env и JWT-ключи не перезаписывает.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

info() {
    printf '==> %s\n' "$*"
}

fail() {
    printf 'Ошибка: %s\n' "$*" >&2
    exit 1
}

require_command() {
    local command_name="$1"
    local hint="$2"
    command -v "$command_name" >/dev/null 2>&1 || fail "не найдена команда '${command_name}'. ${hint}"
}

copy_env_if_missing() {
    local target="$1"
    local example="$2"

    [[ -f "$example" ]] || fail "не найден шаблон ${example}"
    if [[ -f "$target" ]]; then
        info "${target} уже существует — оставляю без изменений"
    else
        cp "$example" "$target"
        info "создан ${target} из ${example}"
    fi
}

wait_for_url() {
    local url="$1"
    local name="$2"
    local attempts="${3:-120}"

    for ((attempt = 1; attempt <= attempts; attempt++)); do
        if curl -fsS --max-time 2 "$url" >/dev/null 2>&1; then
            info "${name} готов"
            return 0
        fi
        sleep 1
    done
    return 1
}

if [[ "$(uname -s)" != "Linux" ]]; then
    printf 'Предупреждение: скрипт рассчитан на Linux, текущая ОС — %s.\n' "$(uname -s)" >&2
fi

info "Проверяю окружение"
require_command docker "Установите Docker Engine или Docker Desktop."
require_command just "Установите just: https://just.systems/man/en/."
docker compose version >/dev/null 2>&1 || fail "не найден плагин Docker Compose (команда 'docker compose')."
docker info >/dev/null 2>&1 || fail "Docker daemon недоступен. Запустите Docker и проверьте права пользователя."

info "Готовлю файлы окружения"
copy_env_if_missing "platform/.env" "platform/.env.example"
copy_env_if_missing "backend-services/user-service/.env" "backend-services/user-service/.env.example"
copy_env_if_missing "backend-services/notification-service/.env" "backend-services/notification-service/.env.example"

CERTS_DIR="${ROOT_DIR}/backend-services/user-service/certs"
PRIVATE_KEY="${CERTS_DIR}/jwt-private.pem"
PUBLIC_KEY="${CERTS_DIR}/jwt-public.pem"

info "Проверяю JWT-ключи"
if [[ -f "$PRIVATE_KEY" && -f "$PUBLIC_KEY" ]]; then
    info "JWT-ключи уже существуют — оставляю без изменений"
elif [[ -f "$PRIVATE_KEY" || -f "$PUBLIC_KEY" ]]; then
    fail "найдена только часть JWT-ключей в ${CERTS_DIR}. Восстановите пару или удалите оставшийся файл и запустите скрипт снова."
else
    require_command openssl "OpenSSL нужен для генерации dev JWT-ключей."
    info "Генерирую dev JWT-ключи"
    bash "${ROOT_DIR}/backend-services/user-service/scripts/generate-dev-keys.sh"
fi

info "Собираю и запускаю контейнеры через 'just up' (первый запуск может занять несколько минут)"
if ! just up; then
    fail "команда 'just up' завершилась с ошибкой. Проверьте вывод выше и 'docker compose logs'."
fi

if command -v curl >/dev/null 2>&1; then
    info "Ожидаю готовность frontend и API"
    if ! wait_for_url "http://127.0.0.1:3000/healthz" "Frontend"; then
        docker compose ps || true
        fail "frontend не ответил за отведённое время. Проверьте 'docker compose logs frontend'."
    fi
    if ! wait_for_url "http://127.0.0.1:3000/api/v1/user-service/dev/ping" "API через gateway"; then
        docker compose ps || true
        fail "API не ответил за отведённое время. Проверьте 'docker compose logs user-service krakend'."
    fi
else
    info "curl не найден — пропускаю проверку готовности, смотрите 'docker compose ps'"
fi

printf '\nПроект запущен:\n'
printf '  Frontend:    http://localhost:3000\n'
printf '  Gateway:     http://localhost:8080\n'
printf '  RabbitMQ UI: http://localhost:15672\n'
printf '  Grafana:     http://localhost:3001 (admin/admin, см. platform/.env)\n'
printf '\nПолезные команды:\n'
printf '  docker compose ps          — статус контейнеров\n'
printf '  docker compose logs -f     — логи\n'
printf '  docker compose down        — остановить\n'
printf '  docker compose down -v     — остановить и удалить данные\n'
printf '\nДля реальной отправки писем и Telegram заполните SMTP_* и TELEGRAM_* в\n'
printf 'backend-services/notification-service/.env и перезапустите сервис:\n'
printf '  docker compose up -d --force-recreate notification-service\n'
