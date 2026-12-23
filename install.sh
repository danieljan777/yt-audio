#!/bin/sh
# Instaluje yt-audio jako usługę systemd bieżącego użytkownika.
set -eu

usage="użycie: ./install.sh [--lan ADRES_IP] [--browser NAZWA]"
lan="" browser=""
while [ $# -gt 0 ]; do
    case $1 in
        --lan) lan=${2:?$usage}; shift 2 ;;
        --browser) browser=${2:?$usage}; shift 2 ;;
        -h|--help) echo "$usage"; exit 0 ;;
        *) echo "$usage" >&2; exit 1 ;;
    esac
done

dir=$(cd "$(dirname "$0")" && pwd)
case $dir in *[[:space:]\&\|%]*) echo "ścieżka projektu nie może zawierać spacji ani znaków & | %: $dir" >&2; exit 1 ;; esac

for tool in python3 ffmpeg node systemctl; do
    command -v "$tool" >/dev/null || { echo "brakuje programu: $tool" >&2; exit 1; }
done
# node z nvm itp. nie jest w PATH systemd
node_dir=$(dirname "$(command -v node)")

python3 -m venv "$dir/.venv"
"$dir/.venv/bin/pip" install --quiet --upgrade -r "$dir/requirements.txt"

units=${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user
mkdir -p "$units"
for unit in yt-audio.service yt-audio-update.service yt-audio-update.timer; do
    rm -f "$units/$unit"  # dawny dowiązany plik: nie pisz przez dowiązanie do repozytorium
    sed -e "s|@DIR@|$dir|g" -e "s|@NODE@|$node_dir|g" "$dir/systemd/$unit" > "$units/$unit"
done

host=127.0.0.1
extra=""
if [ -n "$lan" ]; then
    host=0.0.0.0
    extra="Environment=YT_AUDIO_LAN_HOST=$lan"
    [ -s "$dir/data/password" ] || echo "uwaga: brak hasła w data/password, z sieci nie da się połączyć" >&2
fi
if [ -n "$browser" ]; then
    extra="$extra
Environment=YT_AUDIO_BROWSER=$browser"
fi
mkdir -p "$units/yt-audio.service.d"
printf '[Service]\n%s\nExecStart=\nExecStart=%s/.venv/bin/uvicorn app:app --host %s --port 8765\n' \
    "$extra" "$dir" "$host" > "$units/yt-audio.service.d/local.conf"

systemctl --user daemon-reload
systemctl --user enable yt-audio.service
systemctl --user restart yt-audio.service
systemctl --user enable --now yt-audio-update.timer
echo "gotowe: http://127.0.0.1:8765"
