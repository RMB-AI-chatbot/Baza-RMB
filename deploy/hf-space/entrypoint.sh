#!/usr/bin/env bash
# Pilot container start-up: derive settings from the secrets, update the database, check the
# configuration, then run nginx + PHP-FPM + AI service + scheduler under supervisord.
set -euo pipefail

derived="$(python /app/deploy/derive_env.py)" || exit 1
eval "$derived"
unset derived

# Visitor addresses: trust X-Forwarded-For only from the proxies in front of the Space.
{
    for cidr in ${TRUSTED_PROXY_CIDRS:-10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 100.64.0.0/10}; do
        echo "set_real_ip_from ${cidr};"
    done
} > /tmp/realip.conf

python /app/deploy/migrate.py --sql-dir /app/db/init

cd /app/ai-service
if ! python -m app.cli check-config; then
    echo "Refusing to start: fix the settings listed above (Space settings -> Variables and secrets)." >&2
    exit 1
fi

exec /usr/bin/supervisord -c /app/deploy/supervisord.conf
