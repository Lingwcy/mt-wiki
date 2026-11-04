#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
exec python3 scripts/chat_review.py --open
