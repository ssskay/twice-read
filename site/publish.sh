#!/bin/bash
# Builds, checks and publishes the website. For the library's owner.
# usage: CLOUDFLARE_ACCOUNT_ID=... site/publish.sh          the account is named here so it can never go to another one
# Any step that fails stops it, so a broken build is never published.
set -e
: "${CLOUDFLARE_ACCOUNT_ID:?Say which Cloudflare account to publish to}"
cd "$(dirname "$0")/.."
python3 site/build.py
python3 check.py
python3 site/load_pages.py --remote
cd site
wrangler pages deploy --branch main --commit-dirty=true
sleep 5
python3 check_live.py
