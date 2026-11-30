#!/usr/bin/env bash
set -euo pipefail
[[ "$APPROVAL_COMMENT_ID" =~ ^[1-9][0-9]*$ ]] || exit 42
gh api "repos/$GITHUB_REPOSITORY/issues/comments/$APPROVAL_COMMENT_ID" | python3 .release/verify-promotion-approval.py
