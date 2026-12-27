#!/bin/bash
# Push this job's log to the `logs` branch (logs/<run id>/<name>.log), so problems can be read without the Actions page.
NAME="$1"; RUN="${GITHUB_RUN_ID:-local}"; LOG=/tmp/job.log; [ -f "$LOG" ] || echo "(no log)" > "$LOG"
echo "status: ${JOB_STATUS:-unknown}" >> "$LOG"
cd /tmp && rm -rf logrepo && git clone -q --depth 1 --branch logs "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" logrepo 2>/dev/null || { mkdir logrepo && cd logrepo && git init -q && git checkout -q -b logs && git remote add origin "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"; cd /tmp; }
cd /tmp/logrepo && git config user.name "hscr-render-bot" && git config user.email "actions@users.noreply.github.com"
mkdir -p "logs/$RUN" && tail -c 60000 "$LOG" > "logs/$RUN/$NAME.log" && git add logs && git commit -qm "log $RUN $NAME" || exit 0
for i in 1 2 3 4 5 6; do git push origin HEAD:refs/heads/logs 2>&1 && exit 0; git pull --rebase origin logs 2>&1; sleep $((RANDOM % 5)); done
echo "::warning::could not push the log"
