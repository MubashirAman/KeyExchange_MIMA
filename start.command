#!/bin/sh
cd "$(dirname "$0")" || exit 1
for python in python3.12 python3 python; do
  if "$python" -c 'import sys;sys.exit(sys.version_info[:2]<(3,10))' 2>/dev/null; then
    exec "$python" start.py "$@"
  fi
done
echo 'Install Python 3.10+ from https://www.python.org/downloads/ with venv support. Prefer Python 3.12 for offline use.'
exit 1
