"""Checks the skills and commands: frontmatter as the Agent Skills spec and Claude Code take it, links, wording.

Run from the repository root: python3 scripts/validate.py. Exits 1 with a line per problem.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# https://agentskills.io/specification
SKILL_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
COMMAND_KEYS = {"description", "argument-hint", "disable-model-invocation", "allowed-tools", "model"}
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
# This repository is public: no local paths, no private repositories.
FORBIDDEN = [
    re.compile(r"/Users/"),
    re.compile(r"tracepanel-examples"),
    re.compile(r"tracepanel-cloud"),
    re.compile(r"tracepanel-docs"),
    re.compile(r"django-classic"),
    # Sibling checkouts; a link to another skill of this kit (../tracepanel-setup/) is fine.
    re.compile(r"\.\./tracepanel(?!-(?:setup|loop|workspace)/)"),
]


def frontmatter(path: Path) -> tuple[dict[str, str], str, list[str]]:
    """The frontmatter's top-level keys and values (as text), the body, and what is wrong with it."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.DOTALL)
    if not match:
        return {}, text, ["no YAML frontmatter between --- lines at the top"]
    keys: dict[str, str] = {}
    problems: list[str] = []
    for line in match.group(1).splitlines():
        if not line.strip() or line.startswith((" ", "\t", "#")):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            problems.append(f"frontmatter line isn't `key: value`: {line!r}")
            continue
        value = value.strip()
        if value[:1] in "\"'" and value[-1:] == value[:1]:
            value = value[1:-1]
        elif ": " in value:
            problems.append(f"{key}: quote a value that has ': ' in it")
        keys[key.strip()] = value
    return keys, match.group(2), problems


def check_links(path: Path, body: str) -> list[str]:
    problems = []
    for target in LINK.findall(body):
        if re.match(r"^[a-z]+:", target):
            continue
        if not (path.parent / target).exists():
            problems.append(f"link to a missing file: {target}")
    return problems


def check_skill(skill: Path) -> list[str]:
    path = skill / "SKILL.md"
    if not path.is_file():
        return ["no SKILL.md"]
    keys, body, problems = frontmatter(path)
    for key in sorted(set(keys) - SKILL_KEYS):
        problems.append(f"unknown frontmatter key {key!r} (the spec allows {', '.join(sorted(SKILL_KEYS))})")
    name = keys.get("name", "")
    if not NAME.match(name) or len(name) > 64:
        problems.append(f"name {name!r}: 1-64 lowercase letters, digits and single hyphens")
    if name != skill.name:
        problems.append(f"name {name!r} isn't the folder's name {skill.name!r}")
    description = keys.get("description", "")
    if not 1 <= len(description) <= 1024:
        problems.append(f"description: 1-1024 characters, has {len(description)}")
    lines = body.count("\n")
    if lines > 500:
        problems.append(f"SKILL.md body has {lines} lines; keep it under 500, move detail to references/")
    problems += check_links(path, body)
    for reference in sorted(skill.rglob("*.md")):
        if reference != path:
            problems += [f"{reference.relative_to(skill)}: {p}" for p in check_links(reference, reference.read_text())]
    return problems


def check_command(path: Path) -> list[str]:
    keys, body, problems = frontmatter(path)
    for key in sorted(set(keys) - COMMAND_KEYS):
        problems.append(f"unknown frontmatter key {key!r}")
    if not keys.get("description"):
        problems.append("no description")
    if "$ARGUMENTS" not in body:
        problems.append("the body doesn't use $ARGUMENTS")
    return problems


def check_wording() -> list[str]:
    problems = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or ".git" in path.parts or path.suffix not in {".md", ".json", ".yml", ".toml"}:
            continue
        text = path.read_text(encoding="utf-8")
        for pattern in FORBIDDEN:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                problems.append(f"{path.relative_to(ROOT)}:{line}: names {match.group(0)!r}, which is private")
    return problems


def check_manifests() -> list[str]:
    plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    problems = []
    entry = next((p for p in market["plugins"] if p["name"] == plugin["name"]), None)
    if entry is None:
        problems.append("marketplace.json doesn't list the plugin in plugin.json")
    changelog = (ROOT / "CHANGELOG.md").read_text()
    if f"## {plugin['version']}" not in changelog:
        problems.append(f"CHANGELOG.md has no `## {plugin['version']}` heading for plugin.json's version")
    return problems


def main() -> int:
    problems: list[str] = []
    skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    for skill in skills:
        problems += [f"skills/{skill.name}: {p}" for p in check_skill(skill)]
    for command in sorted((ROOT / "commands").glob("*.md")):
        problems += [f"commands/{command.name}: {p}" for p in check_command(command)]
    problems += check_wording()
    problems += check_manifests()
    for problem in problems:
        print(problem)
    if problems:
        return 1
    print(f"ok: {len(skills)} skills, {len(list((ROOT / 'commands').glob('*.md')))} commands")
    return 0


if __name__ == "__main__":
    sys.exit(main())
