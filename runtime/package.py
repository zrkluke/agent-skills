"""Build a source-only zip from the same file list as the installer."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from install import SKILLS

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT / "runtime/dist/luke-opencode-runtime.zip"
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        archive.write(ROOT / "runtime/README.md", "README.md")
        for name in (
            "LICENSE",
            "scripts/LICENSE",
            "runtime/setup.ps1",
            "runtime/setup.sh",
            "runtime/install.py",
            "runtime/uv-wheels.txt",
        ):
            archive.write(ROOT / name, name)
        for skill, names in SKILLS.items():
            for name in names:
                path = Path("skills") / skill / name
                archive.write(ROOT / path, path)
    print(output)


if __name__ == "__main__":
    main()
