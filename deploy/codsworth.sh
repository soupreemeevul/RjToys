#!/usr/bin/env bash
# Run as the existing site owner. Only Docker commands need sudo.
set -euo pipefail
cd "$(dirname "$0")/../.."
overlay=gallery/deploy/codsworth.yaml
[[ -f compose.yaml && -f site/index.html && -f "$overlay" ]] || {
  echo "Expected the original Compose stack, site/ and gallery/ under ~/rjtoys." >&2
  exit 1
}
base=(sudo docker compose -f compose.yaml)
candidate=("${base[@]}" -f "$overlay")

check_editor() {
  curl -q -fsS --max-time 5 -H "Host: rjcustomtoys.com" -H "X-Forwarded-Proto: https" \
    "http://127.0.0.1:$1/admin/login/" | grep -Fq 'name="username"'
}

rollback() {
  if [[ $(readlink compose.override.yaml) != "$overlay" ]]; then
    echo "No RJ Toys override to roll back." >&2
    return 1
  fi
  unlink compose.override.yaml
  "${base[@]}" up -d --no-deps website
  echo "Original website selected. Gallery data retained."
}

case "${1:-}" in
  stage)
    "${base[@]}" ps --status running --services | grep -Fxq website
    "${candidate[@]}" config --quiet
    "${candidate[@]}" build gallery
    "${candidate[@]}" run --rm --no-deps -T -e RJ_PUBLIC_HOST= -e RJ_DATA_DIR=/tmp/test-gallery \
      gallery python manage.py test --noinput
    "${candidate[@]}" up -d --no-deps --no-build --wait --wait-timeout 120 gallery
    check_editor 18080
    "${candidate[@]}" run --rm --no-deps -T website nginx -t
    echo "Gallery ready on loopback port 18080. The static site is still live."
    ;;
  account)
    "${candidate[@]}" exec gallery python manage.py createsuperuser
    ;;
  activate)
    check_editor 18080
    "${candidate[@]}" exec -T gallery python manage.py shell -c \
      'from django.contrib.auth import get_user_model; raise SystemExit(not get_user_model().objects.filter(is_staff=True, is_active=True).exists())'
    ln -sT "$overlay" compose.override.yaml
    if "${candidate[@]}" up -d --no-deps --no-build website; then
      for attempt in {1..10}; do
        if check_editor 8080; then
          echo "Gallery live at the Nginx origin. Check the public site next."
          exit 0
        fi
        sleep 1
      done
    fi
    echo "Origin check failed. Returning to the static site." >&2
    rollback
    exit 1
    ;;
  rollback)
    rollback
    ;;
  *)
    echo "Usage: bash gallery/deploy/codsworth.sh {stage|account|activate|rollback}" >&2
    exit 2
    ;;
esac
