"""Create or finish one skill in the current project or an explicit Kit group."""

import argparse
import sys
from pathlib import Path

if __name__ == "__main__":
    # Isolated Python (-I) omits the script directory. Import only the adjacent trusted helper.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from validate_skill import IN_KIT, configure_output, project_path, skill_directory, validate


TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "skill-template.md"


def create_directory(directory):
    if not IN_KIT:
        directory.mkdir()
        return

    # mkdir is exclusive within a group. Serialize the ID check across both Kit groups.
    lock = project_path(directory.parent.parent / f".init-{directory.name}.lock")
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError(f"another creation may be in progress; check {lock}") from exc
    try:
        skill_directory(directory.name, directory.parent.name)
        directory.parent.mkdir(exist_ok=True)
        directory.mkdir()
    finally:
        lock.rmdir()


def draft_snapshot(path):
    if not project_path(path).is_file():
        raise ValueError("missing draft.md")
    info = path.stat()
    if info.st_nlink != 1:
        raise ValueError("draft.md has other hard links; confirm its owner before finishing")
    return info.st_dev, info.st_ino, path.read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("id", help="new skill ID")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--shared", dest="group", action="store_const", const="shared", help="Kit shared skill")
    group.add_argument("--kit", dest="group", action="store_const", const="kit", help="Kit-only skill")
    parser.add_argument("--finish", action="store_true", help="validate draft.md and create SKILL.md without overwriting")
    args = parser.parse_args()
    try:
        if IN_KIT and not args.group:
            raise ValueError("specify --shared or --kit at the Kit root")
        directory = skill_directory(args.id, args.group)
        draft = project_path(directory / "draft.md")
        if not args.finish:
            template = TEMPLATE.read_text("utf-8").replace("{{skill-id}}", args.id)
            create_directory(directory)
            with project_path(draft).open("x", encoding="utf-8", newline="\n") as file:
                file.write(template)
            print(f"Draft: {draft}. Complete it before using --finish.")
            return 0

        published = project_path(directory / "SKILL.md")
        before = draft_snapshot(draft)
        problems = validate(args.id, draft=True)
        if problems:
            raise ValueError("\n".join(problems))
        if draft_snapshot(draft) != before:
            raise ValueError("draft.md changed during validation; review the current draft before retrying")
        # Creating a hard link is atomic and fails if a concurrent writer claimed SKILL.md.
        published.hardlink_to(draft)
        try:
            if not published.samefile(draft):
                raise ValueError(f"{published} and {draft} changed during completion; check both before editing")
            draft.unlink()
        except OSError as exc:
            raise ValueError(f"Created {published}; check {draft} before editing. Cleanup failed: {exc}") from exc
        print(f"Created: {published}. Static checks passed; behavior has not been run.")
        return 0
    except (ValueError, OSError) as exc:
        print(f"{args.id}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    configure_output()
    sys.exit(main())
