#!/bin/zsh
set -eu
cd "${0:A:h}"
export PATH="$HOME/.local/bin:$PATH"
local_tools="$PWD/../../work/venv"
if [[ -x "$local_tools/bin/python" && -x "$local_tools/lib/python3.12/site-packages/static_ffmpeg/bin/darwin_arm64/ffprobe" ]]; then
 export PATH="$local_tools/bin:$local_tools/lib/python3.12/site-packages/static_ffmpeg/bin/darwin_arm64:$PATH"
 python build.py
 python check_project.py
else
 uv run --python 3.12 --with-requirements requirements.txt python build.py
 uv run check_project.py
fi
