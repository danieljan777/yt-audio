#!/bin/sh
# Aktualizuje yt-dlp w .venv; po zmianie wersji restartuje aplikację.
set -eu
cd "$(dirname "$0")/.."

before=$(.venv/bin/yt-dlp --version)
.venv/bin/pip install --quiet --upgrade "yt-dlp[default]"
after=$(.venv/bin/yt-dlp --version)
echo "yt-dlp: $before -> $after"
[ "$before" = "$after" ] && exit 0

# nie przerywaj trwającego pobierania (czekaj najwyżej godzinę)
busy() {
    .venv/bin/python -c "import sqlite3, sys
db = sqlite3.connect('file:data/jobs.db?mode=ro', uri=True)
sys.exit(0 if db.execute(\"SELECT 1 FROM jobs WHERE status = 'running'\").fetchone() else 1)"
}
for _ in $(seq 60); do busy || break; sleep 60; done
systemctl --user try-restart yt-audio
