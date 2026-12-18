#!/bin/sh
# Bring the live site up to date with GitHub. Run on a timer (launchd / cron).
# Fast-forward only, so a local edit is never overwritten. Pages are read on every request;
# the server is restarted only when serve.py itself changed.
cd "$(dirname "$0")/.." || exit 1
before=$(git rev-parse HEAD:serve.py 2>/dev/null)
git fetch --quiet origin main && git merge --quiet --ff-only origin/main || exit 1
after=$(git rev-parse HEAD:serve.py 2>/dev/null)
if [ "$before" != "$after" ] && [ -n "${SITE_SERVICE:-}" ]; then
  launchctl kickstart -k "gui/$(id -u)/$SITE_SERVICE"
fi
