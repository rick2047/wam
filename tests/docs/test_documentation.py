"""Check local Markdown links in the maintained documentation spine."""

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
LINK = re.compile(r"\[[^]]+\]\(([^)]+)\)")
DOCUMENTS = [
    ROOT / name
    for name in (
        "README.md",
        "AGENTS.md",
        "SPEC.md",
        "CINEMATIC_SPEC.md",
        "README_IF_GIVEN_IMAGE.md",
        "COMMON_MISTAKES_MUST_READ.md",
        "PUBLISHING_MUST_READ.md",
        "skills/wam/SKILL.md",
        ".agents/skills/wam/SKILL.md",
    )
]
DOCUMENTS.extend((ROOT / "docs").rglob("*.md"))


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
    print("Local Markdown links resolve.")


if __name__ == "__main__":
    main()
