from __future__ import annotations

from pathlib import Path
import re
import subprocess
from urllib.parse import urlparse


def normalize_repo_slug(repo_url: str) -> str:
    parsed = urlparse(repo_url)
    path = parsed.path.strip("/")
    if path.endswith(".git"):
        path = path[:-4]
    if "/" not in path:
        raise ValueError("Invalid repo URL")
    return path


def repo_folder_name(slug: str) -> str:
    return slug.replace("/", "__")


def clone_repo(repo_url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        return
    subprocess.run(
        ["git", "clone", "--depth", "1", repo_url, str(destination)],
        check=True,
        capture_output=True,
        text=True,
    )


def _read_text(path: Path, limit: int = 200_000) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[:limit]
    except Exception:
        return ""


def scan_repo(repo_path: Path) -> dict:
    readme_content = ""
    for name in ["README.md", "README.rst", "README.txt"]:
        candidate = repo_path / name
        if candidate.exists():
            readme_content = _read_text(candidate)
            break

    docs_content: list[str] = []
    for doc_path in repo_path.rglob("*.md"):
        if "node_modules" in doc_path.parts or ".git" in doc_path.parts:
            continue
        if doc_path.name.lower().startswith("readme"):
            continue
        docs_content.append(_read_text(doc_path, limit=5000))
        if len(docs_content) >= 5:
            break

    language_counts: dict[str, int] = {}
    file_count = 0
    for file_path in repo_path.rglob("*"):
        if file_path.is_dir():
            continue
        file_count += 1
        suffix = file_path.suffix.lower().lstrip(".")
        if not suffix:
            continue
        language_counts[suffix] = language_counts.get(suffix, 0) + 1

    return {
        "readme": readme_content,
        "docs": "\n\n".join(docs_content).strip(),
        "file_count": file_count,
        "language_counts": language_counts,
    }


def infer_repo_tags(text: str) -> list[str]:
    tags: set[str] = set()
    lowered = text.lower()
    if "backtest" in lowered:
        tags.add("backtesting")
    if "reinforcement" in lowered or "rl" in lowered:
        tags.add("reinforcement-learning")
    if "mt5" in lowered or "metatrader" in lowered:
        tags.add("execution")
    if "indicator" in lowered:
        tags.add("indicators")
    if "strategy" in lowered:
        tags.add("strategy-framework")
    if "agent" in lowered:
        tags.add("agents")

    return sorted(tags)


def sanitize_title(text: str) -> str:
    sanitized = re.sub(r"\s+", " ", text.strip())
    return sanitized[:120] if sanitized else "Repository Intelligence"
