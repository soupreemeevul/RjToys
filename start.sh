#!/bin/sh
set -eu

python manage.py migrate --noinput
exec gunicorn --bind 0.0.0.0:8000 --workers 1 --threads 4 --timeout 90 \
  --no-control-socket gallery.wsgi:application
