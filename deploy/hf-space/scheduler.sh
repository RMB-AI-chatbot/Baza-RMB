#!/usr/bin/env bash
# Daily jobs of the pilot (on the RMB server these are cron jobs, see scripts/crontab.example):
#   - delete conversations older than CHAT_RETENTION_DAYS
#   - weekly: re-read the rmb.gov.rw pages used as sources
sleep 600   # let the services start first
day=0
while true; do
    python -m app.cli purge || echo "scheduler: purge failed" >&2
    if [ $((day % 7)) -eq 0 ]; then
        python -m app.cli refresh-web || echo "scheduler: refresh-web failed" >&2
    fi
    day=$((day + 1))
    sleep 86400
done
