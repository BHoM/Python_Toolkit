# Shared by the post-* hooks: install the last commit into the BHoM Python extensions directory.
# Failures only warn, because the commit or merge has already happened.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE

root=$(git rev-parse --show-toplevel) || exit 0
script="$root/Python_Engine/Python/scripts/deploy.py"
[ -f "$script" ] || exit 0

uv=$(command -v uv || true)
[ -n "$uv" ] || uv="$PROGRAMDATA/BHoM/Extensions/Python/tools/uv.exe"

"$uv" run --no-project --python ">=3.10" "$script" ||
    echo "WARNING: the BHoM installed copy was NOT updated. Retry with: uv run python Python_Engine/Python/scripts/deploy.py" >&2
exit 0
