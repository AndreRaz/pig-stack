#!/usr/bin/env bash
set -euo pipefail

for ref in origin/HEAD origin/main origin/master main master; do
  if git rev-parse --verify --quiet "${ref}^{commit}" >/dev/null; then
    if base="$(git merge-base HEAD "$ref")"; then
      printf '%s\n' "$base"
      exit 0
    fi
  fi
done

git rev-parse HEAD
