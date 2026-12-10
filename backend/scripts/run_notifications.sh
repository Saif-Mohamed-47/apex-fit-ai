#!/usr/bin/env bash
# Asks the API to send whatever the coach owes right now.
#
# For a cron on the server or on your own machine:
#   */15 * * * * /path/to/apex-fit-ai/backend/scripts/run_notifications.sh >> /var/log/apex-notifications.log 2>&1
#
# Needs two environment variables, set in the crontab or exported before the run:
#   API_BASE_URL              the deployed API, e.g. https://api.apexfit.app
#   NOTIFICATIONS_RUN_TOKEN   the same value the API has in its own environment
#
# Safe to run as often as you like: the API decides what is due, and a second
# call the same day sends nothing.
set -euo pipefail

: "${API_BASE_URL:?set API_BASE_URL to the deployed API}"
: "${NOTIFICATIONS_RUN_TOKEN:?set NOTIFICATIONS_RUN_TOKEN to the runner token the API was given}"

curl --fail-with-body --silent --show-error --max-time 60 \
  -X POST "${API_BASE_URL%/}/notifications/run" \
  -H "X-Notifications-Token: ${NOTIFICATIONS_RUN_TOKEN}"
echo
