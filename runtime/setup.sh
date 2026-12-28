#!/bin/sh
set -eu
here=$(CDPATH='' cd -P "$(dirname "$0")" && pwd)
config=${1:-${XDG_CONFIG_HOME:-$HOME/.config}/opencode}
printf 'Setting up luke-document-reader in %s\n' "$config"
bin=$config/luke-runtime/bin
uv=$bin/uv

if [ ! -x "$uv" ]; then
    if command -v uv >/dev/null 2>&1; then
        uv=$(command -v uv)
    else
        platform=$(uname -s)-$(uname -m)
        row=$(awk -v platform="$platform" '$1 == platform {print $2, $3}' "$here/uv-wheels.txt")
        if [ -z "$row" ]; then
            echo "Install uv manually on $platform and rerun setup." >&2
            exit 1
        fi
        echo "Downloading private uv for $platform..."
        mkdir -p "$bin"
        temp=$(mktemp "$bin/.download.XXXXXX")
        trap 'rm -f "$temp" "$temp.bin"' EXIT
        curl --fail --silent --show-error --location --max-time 180 --output "$temp" "${row#* }"
        if command -v sha256sum >/dev/null 2>&1; then
            sum=$(sha256sum "$temp")
        else
            sum=$(shasum -a 256 "$temp")
        fi
        if [ "${sum%% *}" != "${row%% *}" ]; then
            echo "uv checksum mismatch" >&2
            exit 1
        fi
        if command -v unzip >/dev/null 2>&1; then
            unzip -p "$temp" '*.data/scripts/uv' > "$temp.bin"
        elif command -v python3 >/dev/null 2>&1; then
            python3 -I -c 'import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as archive:
    [uv] = [name for name in archive.namelist() if name.endswith(".data/scripts/uv")]
    sys.stdout.buffer.write(archive.read(uv))' "$temp" > "$temp.bin"
        else
            echo "Install unzip or uv, then rerun setup." >&2
            exit 1
        fi
        chmod 755 "$temp.bin"
        mv "$temp.bin" "$uv"
    fi
fi
"$uv" --no-config run --no-env-file --python 3.12 --script "$here/install.py" "$config" "$uv"
