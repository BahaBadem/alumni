#!/usr/bin/env bash
set -euo pipefail

# Free planda pre-deploy komutu bulunmadığından migration başlangıçta uygulanır.
# Migration başarısız olursa yeni uygulama süreci başlatılmaz.
python manage.py migrate --noinput
exec gunicorn core.wsgi:application \
    --bind "0.0.0.0:${PORT:-10000}" \
    --workers 1 \
    --threads 2 \
    --timeout 120 \
    --error-logfile -
