#!/usr/bin/env python3
"""Synchronize embedded_guides.py from docs/guides/*.md (English) and docs/guides/es/*.md (Spanish).

Usage:
    python3 scripts/sync_embedded_guides.py          # Rewrite embedded_guides.py
    python3 scripts/sync_embedded_guides.py --check  # Verify parity without writing
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent

GUIDE_ENTRIES: List[Tuple[str, str]] = [
    ("workflow", "getting_started_and_workflow.md"),
    ("story_builder", "story_builder_workflow.md"),
    ("wordpress", "wordpress_exporting.md"),
    ("youtube", "youtube_features.md"),
    ("video_shows", "video_shows_and_youtube_publishing.md"),
    ("reaper_bridge", "reaper_and_daw_integration.md"),
    ("export_formats", "export_formats.md"),
]


def _load_guides(base_dir: Path) -> Dict[str, str]:
    guides: Dict[str, str] = {}
    for gid, filename in GUIDE_ENTRIES:
        path = base_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing guide markdown file: {path}")
        guides[gid] = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    return guides


def build_embedded_guides_source() -> str:
    en_guides = _load_guides(ROOT / "docs" / "guides")
    es_guides = _load_guides(ROOT / "docs" / "guides" / "es")

    lines = [
        '"""Auto-generated offline fallback user guides synchronized from docs/guides/*.md and docs/guides/es/*.md."""',
        "",
        "from typing import Dict, List, Optional",
        "",
        "EMBEDDED_GUIDES: Dict[str, str] = {",
    ]
    for gid, text in en_guides.items():
        lines.append(f"    {gid!r}: {text!r},")
    lines.extend([
        "}",
        "",
        "EMBEDDED_GUIDES_ES: Dict[str, str] = {",
    ])
    for gid, text in es_guides.items():
        lines.append(f"    {gid!r}: {text!r},")
    lines.extend([
        "}",
        "",
        "",
        'def get_embedded_guide(guide_id: str, lang: str = "en") -> Optional[str]:',
        '    """Return embedded Markdown fallback for a guide in English or Spanish (falls back to English)."""',
        '    key = str(guide_id or "").strip()',
        '    norm_lang = str(lang or "en").strip().lower()',
        '    if norm_lang.startswith("es"):',
        "        es_text = EMBEDDED_GUIDES_ES.get(key)",
        "        if es_text:",
        "            return es_text",
        "    return EMBEDDED_GUIDES.get(key)",
        "",
        "",
        "def get_all_embedded_guide_ids() -> List[str]:",
        "    return list(EMBEDDED_GUIDES.keys())",
        "",
    ])
    return "\n".join(lines)


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Synchronize embedded_guides.py from docs/guides/")
    parser.add_argument("--check", action="store_true", help="Check if embedded_guides.py is up to date")
    args = parser.parse_args(argv)

    target = ROOT / "embedded_guides.py"
    expected = build_embedded_guides_source()

    if args.check:
        current = target.read_text(encoding="utf-8") if target.is_file() else ""
        if current != expected:
            print("ERROR: embedded_guides.py is out of sync with docs/guides/ (EN/ES). Run: python3 scripts/sync_embedded_guides.py", file=sys.stderr)
            return 1
        print(f"OK: embedded_guides.py matches all {len(GUIDE_ENTRIES)} EN and ES guides.")
        return 0

    target.write_text(expected, encoding="utf-8")
    print(f"Synced embedded_guides.py ({len(GUIDE_ENTRIES)} EN + {len(GUIDE_ENTRIES)} ES guides).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
