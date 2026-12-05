#!/usr/bin/env bash
# Assemble the Hugging Face Space (free pilot) in .pilot-space/: the Dockerfile and container config from
# deploy/hf-space/ plus only the project files the container needs (no .env, no documents, no data dumps).
#   scripts/pilot/build-space.sh              assemble only
#   scripts/pilot/build-space.sh --push USER/SPACE   assemble and push to https://huggingface.co/spaces/USER/SPACE
#                                            (sign in first in your own terminal: hf auth login)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="$ROOT/.pilot-space"

rm -rf "$OUT"
mkdir -p "$OUT/ai-service" "$OUT/admin-portal" "$OUT/case-service" "$OUT/web" "$OUT/db" "$OUT/data" "$OUT/deploy"

cp "$ROOT/deploy/hf-space/Dockerfile" "$OUT/Dockerfile"
cp "$ROOT"/deploy/hf-space/{derive_env.py,migrate.py,entrypoint.sh,supervisord.conf,scheduler.sh,php-fpm.conf,nginx.conf,demo.html} "$OUT/deploy/"
cp -r "$ROOT/ai-service/app" "$ROOT/ai-service/requirements.lock" "$ROOT/ai-service/pyproject.toml" "$OUT/ai-service/"
cp -r "$ROOT"/admin-portal/{src,templates,public,bin} "$OUT/admin-portal/"
cp -r "$ROOT"/case-service/{src,public} "$OUT/case-service/"
cp -r "$ROOT/web/widget" "$OUT/web/"
cp -r "$ROOT/db/init" "$OUT/db/"
cp "$ROOT/data/sources.yaml" "$OUT/data/"
find "$OUT" -name "__pycache__" -type d -prune -exec rm -rf {} +
# Shell scripts must keep Unix line endings inside the Linux container.
sed -i 's/\r$//' "$OUT"/deploy/*.sh "$OUT"/deploy/*.conf "$OUT/Dockerfile"

cat > "$OUT/README.md" <<'EOF'
---
title: Baza-RMB pilot
emoji: 💬
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
pinned: false
short_description: Pilot of the RMB mining, petroleum and gas assistant
---

# Baza-RMB pilot

Pilot deployment of the Baza-RMB assistant (Rwanda Mines, Petroleum and Gas Board).

- Demo page: `/demo/`
- Chat API used by the website widget: `/api/v1/chat`
- Staff dashboard: `/` (RMB staff only, password and authenticator app)

Source code and documentation: https://github.com/RMB-AI-chatbot/Baza-RMB (see docs/PILOT_HUGGINGFACE.md).
EOF

cat > "$OUT/.gitignore" <<'EOF'
__pycache__/
.env*
EOF

echo "Space assembled in $OUT ($(find "$OUT" -type f | wc -l) files)"

if [ "${1:-}" = "--push" ]; then
    SPACE="${2:?usage: $0 --push USER/SPACE}"
    cd "$OUT"
    git init -q -b main
    git add -A
    git -c user.name="baza-rmb" -c user.email="baza-rmb@users.noreply.huggingface.co" commit -q -m "Baza-RMB pilot $(date +%Y-%m-%d)"
    git push --force "https://huggingface.co/spaces/$SPACE" main
    echo "Pushed. Hugging Face now builds the image (about 15 minutes): https://huggingface.co/spaces/$SPACE"
fi
