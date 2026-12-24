#!/usr/bin/env bash
# Виконується на сервері розгортання (VM3) від імені deploy; номер збірки передає Jenkins.
set -euo pipefail
build=${1:?build number required}
[[ "$build" =~ ^[0-9]+$ ]]

base=/opt/nature-random
release="$base/releases/$build"
previous=$(readlink "$base/current" || true)

mkdir -p "$release"
tar -xzf "$base/incoming/$build.tar.gz" -C "$release"
python3 -m venv "$release/.venv"
"$release/.venv/bin/pip" install -q -r "$release/requirements.txt"

# Атомарне перемикання симлінка current на новий реліз
ln -sfn "$release" "$base/current.next"
mv -Tf "$base/current.next" "$base/current"

if sudo -n /usr/bin/systemctl restart nature-random.service \
   && curl -fsS --retry 5 --retry-connrefused --retry-delay 1 http://127.0.0.1/health; then
    rm -f "$base/incoming/$build.tar.gz"
    # залишаємо 3 останні релізи
    ls -1dt "$base"/releases/* | tail -n +4 | xargs -r rm -rf
else
    echo "Розгортання не вдалося, відкат" >&2
    if [[ -n "$previous" ]]; then
        ln -sfn "$previous" "$base/current.next"
        mv -Tf "$base/current.next" "$base/current"
        sudo -n /usr/bin/systemctl restart nature-random.service
    else
        rm -f "$base/current"
    fi
    exit 1
fi
