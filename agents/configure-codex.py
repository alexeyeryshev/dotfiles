"""Set two Codex preferences and preserve the rest of the local config."""

import os
import re
import shutil
import tempfile
import tomllib
from pathlib import Path


def main():
    codex_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    config = (codex_home / "config.toml").resolve()
    exists = config.is_file()
    original = config.read_bytes().decode() if exists else ""
    current = tomllib.loads(original)
    preferences = {"approval_policy": "on-request", "approvals_reviewer": "auto_review"}
    if all(current.get(key) == value for key, value in preferences.items()):
        return

    updated = original
    for key, value in preferences.items():
        if current.get(key) == value:
            continue
        if key not in current:
            newline = "\r\n" if "\r\n" in original else "\n"
            updated = f'{key} = "{value}"{newline}' + updated
            continue
        assignment = (
            rf'''(?m)^([ \t]*(?:{key}|"{key}"|'{key}')[ \t]*=[ \t]*)'''
            r'''(?:"[^"\r\n]*"|'[^'\r\n]*')(?=[ \t]*(?:#|\r?$))'''
        )
        updated = re.sub(assignment, lambda match: f'{match[1]}"{value}"', updated, count=1)

    if tomllib.loads(updated) != current | preferences:
        raise SystemExit(f"Could not update the top-level approval settings in {config}.")

    config.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=config.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(updated.encode())
    try:
        if exists:
            shutil.copystat(config, temporary)
        temporary.replace(config)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
