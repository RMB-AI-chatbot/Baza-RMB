#!/usr/bin/env bash
# Fill APP_SECRET in .env.pilot with a random 64-character value (only if it is empty). Prints nothing secret.
set -euo pipefail
cd "$(dirname "$0")/../.."
[ -f .env.pilot ] || cp .env.pilot.example .env.pilot
if grep -qE '^APP_SECRET=.+' .env.pilot; then
    echo "APP_SECRET is already set in .env.pilot"
    exit 0
fi
secret="$(openssl rand -hex 32)"
sed -i "s/^APP_SECRET=.*/APP_SECRET=${secret}/" .env.pilot
echo "APP_SECRET written to .env.pilot (copy it into the Space secrets)"
