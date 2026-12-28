#!/bin/sh
set -eu
here=$(CDPATH='' cd -P "$(dirname "$0")" && pwd)
uv=$here/../../../luke-runtime/bin/uv
if [ ! -x "$uv" ]; then uv=uv; fi
set -- --script "$here/documents.py" "$@"
if [ "$#" -eq 3 ] && [ "$3" = repair ]; then
    set -- --reinstall --script "$here/documents.py" doctor
fi
exec "$uv" --no-config run --no-env-file --python 3.12 --locked "$@"
