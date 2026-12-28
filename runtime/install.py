# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = []
# ///
"""Install two user-scoped skills without editing OpenCode configuration."""

import json
import shutil
import subprocess
import sys
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE = Path(__file__).resolve().parents[1] / "skills"
COMMON = ("SKILL.md", "agents/openai.yaml")
SKILLS = {
    "luke-document-reader": COMMON
    + (
        "references/editing.md",
        "scripts/documents.py",
        "scripts/documents.py.lock",
        "scripts/run.ps1",
        "scripts/run.sh",
    ),
    "luke-runtime-doctor": COMMON,
}
MARKER = ".luke-runtime.json"


def inventory(folder: Path):
    files = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink() or path.is_junction():
            raise ValueError(f"Unexpected link: {path}")
        if path.is_file() and path != folder / MARKER:
            files[path.relative_to(folder).as_posix()] = sha256(path.read_bytes()).hexdigest()
    return files


def needs_update(target: Path, desired):
    if target.is_symlink() or target.is_junction():
        raise ValueError(f"Refusing to replace a link: {target}")
    if not target.exists():
        return True
    marker = target / MARKER
    if not marker.is_file() or marker.is_symlink():
        raise ValueError(f"Existing skill is not managed by this installer: {target}")
    actual = inventory(target)
    previous = json.loads(marker.read_text(encoding="utf-8"))
    for name, digest in actual.items():
        if previous.get(name) != digest:
            raise ValueError(f"Keep or move your local changes before updating: {target / name}")
    return actual != desired


def install(config: Path, uv: Path):
    skills = config / "skills"
    updates = {}
    for name, filenames in SKILLS.items():
        desired = {
            file: sha256((SOURCE / name / file).read_bytes()).hexdigest() for file in filenames
        }
        if needs_update(skills / name, desired):
            updates[name] = desired

    skills.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".luke-", dir=skills) as temp, ExitStack() as undo:
        for name, desired in updates.items():
            target = skills / name
            stage = Path(temp) / name
            backup = Path(temp) / (name + ".previous")
            stage.mkdir()
            for filename in desired:
                (stage / filename).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(SOURCE / name / filename, stage / filename)
            (stage / MARKER).write_text(json.dumps(desired, indent=2), encoding="utf-8")
            if target.exists():
                target.rename(backup)
                undo.callback(backup.rename, target)
            stage.rename(target)
            undo.callback(target.rename, stage)

        script = skills / "luke-document-reader" / "scripts" / "documents.py"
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

    for name in SKILLS:
        print(f"{'Installed' if name in updates else 'Unchanged'}: {skills / name}")
    print("Start a new OpenCode session and ask it to use luke-runtime-doctor.")


if __name__ == "__main__":
    try:
        install(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Setup failed: {exc}")
