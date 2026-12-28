# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = []
# ///
"""Install the document reader and migrate the former standalone doctor."""

import json
import shutil
import subprocess
import sys
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

NAME = "luke-document-reader"
SOURCE = Path(__file__).resolve().parents[1] / "skills" / NAME
FILES = (
    "SKILL.md",
    "agents/openai.yaml",
    "references/editing.md",
    "references/troubleshooting.md",
    "scripts/documents.py",
    "scripts/documents.py.lock",
    "scripts/run.ps1",
    "scripts/run.sh",
)
MARKER = ".luke-runtime.json"


def inventory(folder: Path):
    files = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink() or path.is_junction():
            raise ValueError(f"Unexpected link: {path}")
        if path.is_file() and path != folder / MARKER:
            files[path.relative_to(folder).as_posix()] = sha256(path.read_bytes()).hexdigest()
    return files


def managed_files(target: Path):
    if target.is_symlink() or target.is_junction():
        raise ValueError(f"Refusing to replace a link: {target}")
    if not target.exists():
        return None
    marker = target / MARKER
    if not marker.is_file() or marker.is_symlink():
        raise ValueError(f"Existing skill is not managed by this installer: {target}")
    actual = inventory(target)
    previous = json.loads(marker.read_text(encoding="utf-8"))
    if not isinstance(previous, dict) or not all(isinstance(v, str) for v in previous.values()):
        raise ValueError(f"Invalid installer record: {marker}")
    for name, digest in actual.items():
        if previous.get(name) != digest:
            raise ValueError(f"Keep or move your local changes before updating: {target / name}")
    return actual


def retire_doctor(skills: Path, temp: Path):
    """Only retire an intact copy installed by the previous setup script."""
    legacy = skills / "luke-runtime-doctor"
    try:
        actual = managed_files(legacy)
        if actual is None:
            return
        if (
            set(actual) != {"SKILL.md", "agents/openai.yaml"}
            or {p.name for p in legacy.iterdir()} != {MARKER, "SKILL.md", "agents"}
            or {p.name for p in (legacy / "agents").iterdir()} != {"openai.yaml"}
        ):
            raise ValueError("unexpected contents")
        legacy.rename(temp / legacy.name)
    except (OSError, ValueError) as exc:
        print(f"Kept previous skill for manual review: {legacy} ({exc})", file=sys.stderr)
    else:
        print(f"Removed previous skill: {legacy}")


def install(config: Path, uv: Path):
    skills = config / "skills"
    target = skills / NAME
    desired = {file: sha256((SOURCE / file).read_bytes()).hexdigest() for file in FILES}
    update = managed_files(target) != desired
    skills.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".luke-", dir=skills) as temp, ExitStack() as undo:
        if update:
            stage = Path(temp) / NAME
            backup = Path(temp) / "previous"
            stage.mkdir()
            for filename in desired:
                (stage / filename).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(SOURCE / filename, stage / filename)
            (stage / MARKER).write_text(json.dumps(desired, indent=2), encoding="utf-8")
            if target.exists():
                target.rename(backup)
                undo.callback(backup.rename, target)
            stage.rename(target)
            undo.callback(target.rename, stage)

        script = target / "scripts" / "documents.py"
        subprocess.run(
            [
                uv,
                "--no-config",
                "run",
                "--no-env-file",
                "--python",
                "3.12",
                "--locked",
                "--script",
                script,
                "doctor",
            ],
            check=True,
        )
        undo.pop_all()
        retire_doctor(skills, Path(temp))

    print(f"{'Installed' if update else 'Unchanged'}: {target}")
    print(f"Start a new OpenCode session and ask {NAME} to check the document environment.")


if __name__ == "__main__":
    try:
        install(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Setup failed: {exc}")
