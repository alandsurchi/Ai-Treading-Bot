from __future__ import annotations

from datetime import datetime


def render_report(title: str, sections: list[tuple[str, str]]) -> str:
    lines = [f"# {title}", "", f"Generated: {datetime.utcnow().isoformat()}Z", ""]
    for heading, body in sections:
        lines.append(f"## {heading}")
        lines.append("")
        lines.append(body.strip())
        lines.append("")
    return "\n".join(lines).strip() + "\n"
