"""Read-only checks for the current project's skills or the Kit's two skill groups."""

import argparse
import json
import os
import re
import sys
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote, urlsplit

try:
    from markdown_it import MarkdownIt
    from ruamel.yaml import YAML
    from ruamel.yaml.error import YAMLError
except ModuleNotFoundError as exc:
    sys.exit(f"Missing {exc.name}. Run `uv sync --locked` at the Agent Kit root and use its .venv.")


ROOT = Path.cwd().resolve()
SHARED = Path(__file__).resolve().parents[2]
IN_KIT = ROOT / "skills" / "shared" == SHARED
CATALOGS = (SHARED, ROOT / "skills" / "kit") if IN_KIT else (ROOT / ".opencode" / "skills",)
FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
PLACEHOLDER = re.compile(r"{{\s*(?:TODO\b|skill-id\b)", re.IGNORECASE)
MARKDOWN = MarkdownIt("commonmark")
# Inspect even file: links that a renderer would otherwise discard. Never render HTML.
MARKDOWN.validateLink = lambda href: True


def configure_output():
    # A redirected Windows console can use a code page that cannot represent the project path.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def project_path(path):
    """Check each component before reading or writing through a link or junction."""
    current = ROOT
    for part in path.relative_to(ROOT).parts:
        if part == "..":
            if current == ROOT:
                raise ValueError("path outside project")
            current = current.parent
            continue
        if part.endswith((" ", ".")) or PureWindowsPath(part).is_reserved():
            raise ValueError("non-portable path component")
        current /= part
        if current.is_symlink() or current.is_junction():
            raise ValueError("path through a filesystem link")
        if current.exists() and part not in os.listdir(current.parent):
            raise ValueError(f"path must match the exact filename: {part}")
    return current


def skill_directory(name, group=None):
    if (len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)
            or PureWindowsPath(name).is_reserved()):
        raise ValueError("use a portable lowercase skill ID (1-64 letters, digits and single hyphens)")
    if not IN_KIT and ((SHARED / name).exists() or (SHARED / f"{name}.md").exists()):
        raise ValueError("ID conflicts with a shared Kit skill")
    if IN_KIT and project_path(ROOT / "skills" / f"{name}.md").exists():
        raise ValueError("conflicting flat skill file at the Kit source root")
    matches = []
    for catalog in CATALOGS:
        if project_path(catalog / f"{name}.md").exists():
            raise ValueError("conflicting flat skill file")
        if project_path(catalog / name).exists():
            matches.append(catalog / name)
    if len(matches) > 1:
        raise ValueError("duplicate skill ID across shared and kit groups")
    if group is not None:
        if not IN_KIT or group not in {"shared", "kit"}:
            raise ValueError("Kit groups can only be selected from the Kit root")
        target = ROOT / "skills" / group / name
        if matches and target != matches[0]:
            raise ValueError("ID already exists in the other Kit group")
        return target
    return matches[0] if matches else CATALOGS[0] / name


def catalog_names():
    def entries(folder):
        return {p.name for p in project_path(folder).iterdir()
                if not p.name.startswith(".") and p.name != "node_modules"
                and (p.is_symlink() or p.is_junction() or p.is_dir() or p.suffix == ".md")}

    if IN_KIT and entries(ROOT / "skills") - {"shared", "kit"}:
        raise ValueError("place Kit skills under skills/shared or skills/kit")
    names = set()
    for catalog in CATALOGS:
        if project_path(catalog).exists():
            names.update(entries(catalog))
    return sorted(names)


def read_text(path):
    if not project_path(path).is_file():
        raise ValueError(f"missing file: {path.name}")
    return path.read_text(encoding="utf-8-sig")


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def check_frontmatter(text, name):
    match = re.match(r"\A---\n(.*?)\n---(?:\n|\Z)", text, re.DOTALL)
    if not match:
        raise ValueError("missing YAML frontmatter delimited by ---")
    try:
        fields = YAML(typ="safe", pure=True).load(match[1])
    # Invalid explicitly tagged scalars can raise native conversion errors in ruamel.yaml.
    except (YAMLError, ValueError, LookupError, TypeError, OverflowError) as exc:
        mark = getattr(exc, "problem_mark", None)
        line = f" at line {mark.line + 2}" if mark else ""
        raise ValueError(f"invalid YAML ({type(exc).__name__}){line}") from exc
    if not isinstance(fields, dict):
        raise ValueError("frontmatter must be a mapping")

    errors = []
    if extra := fields.keys() - FIELDS:
        errors.append("unsupported frontmatter field(s): " + ", ".join(sorted(map(str, extra))))
    if fields.get("name") != name:
        errors.append(f"name must match directory '{name}'")
    for key, limit in (("description", 1024), ("compatibility", 500)):
        if key == "description" or key in fields:
            if not nonempty(fields.get(key)) or len(fields[key]) > limit:
                errors.append(f"{key} must be a non-empty string of at most {limit} characters")
    for key in ("license", "allowed-tools"):
        if key in fields and not nonempty(fields[key]):
            errors.append(f"{key} must be a non-empty string")
    metadata = fields.get("metadata", {})
    if not isinstance(metadata, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in metadata.items()
    ):
        errors.append("metadata must map strings to strings")
    if PLACEHOLDER.search(match[1]):
        errors.append("unfinished frontmatter")
    body = text[match.end():]
    if not body.strip():
        errors.append("missing instructions")
    return body, errors


def headings(text):
    tokens = MARKDOWN.parse(text)
    anchors = set()
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            title = tokens[index + 1].content.strip().lower()
            slug = re.sub(r"[^\w -]", "", title).replace(" ", "-")
            anchor = slug
            number = 0
            while anchor in anchors:
                number += 1
                anchor = f"{slug}-{number}"
            anchors.add(anchor)
    return anchors


def check_link(source, href, pending=None):
    url = urlsplit(href)
    if url.scheme in {"http", "https", "mailto"}:
        return
    relative = unquote(url.path)
    if url.scheme or url.netloc or PureWindowsPath(relative).anchor or "\\" in relative or ":" in relative:
        raise ValueError("use a project-relative link")
    target = project_path(source.parent / relative) if relative else source
    if relative and target.parent.parent in CATALOGS and target.name.lower() == "draft.md":
        raise ValueError("draft.md is removed on completion")
    if pending and target.parent == pending.parent and target.name == "SKILL.md":
        target = pending
    if not target.exists():
        raise ValueError("missing local target")
    if url.fragment and target.suffix.lower() == ".md":
        if unquote(url.fragment) not in headings(read_text(target)):
            raise ValueError("missing Markdown heading")


def check_document(path, text, pending=None):
    errors = []
    if PLACEHOLDER.search(text):
        errors.append(f"{path.name}: unfinished template")
    for block in MARKDOWN.parse(text):
        for token in block.children or []:
            if token.type not in {"link_open", "image"}:
                continue
            href = token.attrs["href" if token.type == "link_open" else "src"]
            try:
                check_link(path, href, pending)
            except (ValueError, OSError) as exc:
                errors.append(f"{path.name}: {href}: {exc}")
    return errors


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def check_cases(path):
    text = read_text(path)
    cases = json.loads(text, object_pairs_hook=unique_fields)
    if not isinstance(cases, list) or not cases or PLACEHOLDER.search(text):
        raise ValueError("expected a non-empty array of completed cases")
    seen = set()
    triggers = set()
    for number, case in enumerate(cases, 1):
        if not isinstance(case, dict):
            raise ValueError(f"case {number}: expected an object")
        if path.name == "triggers.json":
            key = case.get("query")
            if not isinstance(case.get("should_trigger"), bool):
                raise ValueError(f"case {number}: should_trigger must be boolean")
            triggers.add(case["should_trigger"])
        else:
            key = case.get("id")
            if not nonempty(case.get("prompt")):
                raise ValueError(f"case {number}: missing prompt")
            if "setup" in case and not nonempty(case["setup"]):
                raise ValueError(f"case {number}: setup must be a non-empty string")
            for field in ("expected", "forbidden"):
                items = case.get(field)
                if not isinstance(items, list) or not items or not all(map(nonempty, items)):
                    raise ValueError(f"case {number}: {field} must contain observable checks")
        if not nonempty(key) or key.strip() in seen:
            raise ValueError(f"case {number}: missing or duplicate identifier")
        seen.add(key.strip())
    if triggers and triggers != {True, False}:
        raise ValueError("include both a positive and a negative trigger case")


def validate(name, *, draft=False):
    errors = []
    try:
        directory = skill_directory(name)
        path = directory / ("draft.md" if draft else "SKILL.md")
        files = {p.name for p in directory.iterdir()}
        if path.name not in files:
            raise ValueError(f"missing file: {path.name} (case-sensitive)")
        if {"SKILL.md", "draft.md"} <= files:
            raise ValueError("both SKILL.md and draft.md exist; check for an interrupted operation")
        text = read_text(path)
        body, errors = check_frontmatter(text, name)
        pending = path if draft else None
        errors.extend(check_document(path, body, pending))
        for folder in ("playbooks", "references"):
            location = project_path(directory / folder)
            if location.exists():
                for extra in sorted(location.iterdir()):
                    if extra.suffix.lower() == ".md":
                        errors.extend(check_document(extra, read_text(extra), pending))
        for filename in ("triggers.json", "scenarios.json"):
            cases = project_path(directory / "evals" / filename)
            if cases.exists():
                try:
                    check_cases(cases)
                except ValueError as exc:
                    errors.append(f"{filename}: {exc}")
    except (OSError, ValueError, RecursionError) as exc:
        errors.append(str(exc))
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*", help="skill IDs; default: all project skills")
    parser.add_argument("--json", action="store_true", help="map each ID to its static errors")
    args = parser.parse_args()
    try:
        names = args.ids or catalog_names()
        results = {name: validate(name) for name in names} or {"project": ["no project skills found"]}
    except (ValueError, OSError) as exc:
        results = {"project": [str(exc)]}
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for name, problems in results.items():
            print(f"{name}: {'FAIL' if problems else 'OK'} (static)")
            for problem in problems:
                print(f"  {problem}")
    return int(any(results.values()))


if __name__ == "__main__":
    configure_output()
    sys.exit(main())
