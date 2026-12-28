#!/bin/bash
# Push a check job's still, clash report and log to the `checks` branch (checks/<run id>/...).
SRC="$(realpath "$1" 2>/dev/null)"; RUN="${GITHUB_RUN_ID:-local}"; [ -d "$SRC" ] || exit 0
cd /tmp && rm -rf chkrepo && git clone -q --depth 1 --branch checks "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" chkrepo 2>/dev/null || { mkdir chkrepo && cd chkrepo && git init -q && git checkout -q -b checks && git remote add origin "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"; cd /tmp; }
cd /tmp/chkrepo && git config user.name "hscr-render-bot" && git config user.email "actions@users.noreply.github.com"
mkdir -p "checks/$RUN" && cp "$SRC"/* "checks/$RUN/" && git add checks && git commit -qm "check $RUN" || exit 0
for i in 1 2 3 4 5 6 7 8; do git push origin HEAD:refs/heads/checks 2>&1 && exit 0; git pull --rebase origin checks 2>&1; sleep $((RANDOM % 7)); done
echo "::warning::could not push the check"
