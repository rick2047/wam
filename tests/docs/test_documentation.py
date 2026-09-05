"""Check local Markdown links in the maintained documentation spine."""

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
LINK = re.compile(r"\[[^]]+\]\(([^)]+)\)")
DOCUMENTS = [ROOT / "README.md", ROOT / "AGENTS.md"]
DOCUMENTS.extend(sorted((ROOT / ".agents/skills/wam").rglob("*.md")))

SKILL_COMMANDS = {
    "wam-cinematic": "wam.cinematic:main",
    "wam-crop": "scripts.crop:main",
    "wam-editor": "wam.editor_bridge:main",
    "wam-modelset": "wam.modelset:main",
    "wam-silhouette": "scripts.silhouette:main",
    "wam-zone": "wam.zone:main",
}


def local_target(target: str) -> str:
    words = target.split("#", 1)[0].strip().strip("<>").split(maxsplit=1)
    return words[0] if words else ""


def main() -> None:
    failures = []
    for document in DOCUMENTS:
        for target in LINK.findall(document.read_text(encoding="utf-8")):
            target = local_target(target)
            if not target or "://" in target or target.startswith(("#", "mailto:")):
                continue
            if not (document.parent / target).resolve().exists():
                failures.append(f"{document.relative_to(ROOT)} -> {target}")
    assert not failures, "Broken local Markdown links:\n" + "\n".join(failures)
    skill_text = "\n".join(
        document.read_text(encoding="utf-8")
        for document in DOCUMENTS
        if ".agents/skills/wam" in str(document.relative_to(ROOT))
    )
    forbidden = ("uv run", "python -m wam", "python scripts")
    assert not [token for token in forbidden if token in skill_text]
    project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    for command, target in SKILL_COMMANDS.items():
        assert '%s = "%s"' % (command, target) in project
    print("Local Markdown links resolve.")


if __name__ == "__main__":
    main()
