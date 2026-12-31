#!/usr/bin/env bash
# Migrates, seeds and deploys to Vercel. Safe to run again for later releases.
#   SITE_URL=https://your-project.vercel.app ./scripts/deploy_vercel.sh
# SITE_URL can also be a line in .env.deploy. Before the first run, accept Neon's terms in the Vercel
# marketplace (https://vercel.com/marketplace/neon).
set -euo pipefail
cd "$(dirname "$0")/.."
V="npx -y vercel@latest"
site=${SITE_URL:-$(sed -n 's/^SITE_URL=//p' .env.deploy 2>/dev/null | head -n1)}
[ -n "$site" ] || { echo "Set SITE_URL (environment or .env.deploy) to your site address." >&2; exit 1; }
tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT

pull() { $V env pull "$tmp" --environment=production --yes >/dev/null; }
value() { sed -n "s/^$1=//p" "$tmp" | tr -d '"' | head -n1; }

pull
if [ -z "$(value DATABASE_URL)" ]; then
  echo "Creating a free Neon database in Singapore..."
  $V integration add neon --name placement-prep-db --meta region=sin1 --billing-plan free_v3 -e production --no-env-pull
  pull
fi
url=$(value DATABASE_URL_UNPOOLED); url=${url:-$(value DATABASE_URL)}
[ -n "$url" ] || { echo "No DATABASE_URL on the project. Did the database get created?" >&2; exit 1; }

echo "Migrating and seeding the database..."
[ -x backend/.venv/bin/python ] || { python3 -m venv backend/.venv && backend/.venv/bin/pip install -q -r backend/requirements.txt; }
( cd backend && DATABASE_URL="$url" .venv/bin/alembic upgrade head && DATABASE_URL="$url" .venv/bin/python -m app.seed.loader )

echo "Deploying..."
$V deploy --prod --yes
sleep 5
curl -fsS "$site/api/health" && echo && echo "Live at $site"
