#!/bin/sh
# Open one issue for Rohin when a workflow fails. $1 is the log to quote.
title="The podcast pipeline needs a look"
[ -n "$(gh issue list --state open --search "\"$title\" in:title" --json number --jq '.[].number')" ] && exit 0
{
  echo "@$GITHUB_REPOSITORY_OWNER the last lines of [this run]($GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID):"
  echo
  echo '```'
  tail -n 20 "$1" 2>/dev/null || echo "No log. It stopped before the main step."
  echo '```'
  echo "It tries again by itself. Close this once it is sorted."
} > /tmp/notice.md
gh issue create --title "$title" --body-file /tmp/notice.md --assignee "$GITHUB_REPOSITORY_OWNER"
