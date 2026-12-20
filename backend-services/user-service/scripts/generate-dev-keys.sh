#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CERTS_DIR="${SCRIPT_DIR}/../src/certs"
PRIVATE_KEY="${CERTS_DIR}/jwt-private.pem"
PUBLIC_KEY="${CERTS_DIR}/jwt-public.pem"

if [[ -f "${PRIVATE_KEY}" || -f "${PUBLIC_KEY}" ]]; then
    echo "JWT keys already exist in ${CERTS_DIR}; remove them first to regenerate." >&2
    exit 1
fi

mkdir -p "${CERTS_DIR}"
umask 077

openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out "${PRIVATE_KEY}"
openssl pkey -in "${PRIVATE_KEY}" -pubout -out "${PUBLIC_KEY}"

chmod 600 "${PRIVATE_KEY}"
chmod 644 "${PUBLIC_KEY}"

echo "Generated dev JWT keys in ${CERTS_DIR}"
