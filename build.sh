#!/usr/bin/env bash
set -euo pipefail
python -m pip install -r requirements.txt
mkdir -p staticfiles
python manage.py check
python manage.py collectstatic --noinput
python manage.py migrate --noinput
