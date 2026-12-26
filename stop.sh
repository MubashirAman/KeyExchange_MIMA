#!/bin/sh
cd "$(dirname "$0")" || exit 1
for f in .run/serving-*; do
  if [ -f "$f" ]; then unlink "$f"; fi
done
