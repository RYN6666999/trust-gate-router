"""Zero-resident CLI hook for pre-commit / CI / gateway intent linting."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .intent import (
    attribute_fault,
    decide_interaction_mode,
    load_lexicon,
    scan_text,
    validate_habit_entry,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="trust-gate-lint",
        description="Deterministic NLP Meta Model x Ericksonian fuzzy-term linter.",
    )
    parser.add_argument("--text", help="Plain text to scan for unresolved fuzzy terms")
    parser.add_argument("--file", help="Path to a text/markdown file to scan")
    parser.add_argument("--habit-line", help="Validate a single HABITS.md rule line")
    parser.add_argument("--clauses-json", help="JSON file of atomic clause compliance results")
    parser.add_argument("--lexicon", help="Optional custom lexicon.json path")
    parser.add_argument("--no-ui", action="store_true", help="Channel cannot render interactive UI")
    parser.add_argument("--coupled-params", type=int, default=0, help="Coupled continuous param count")
    parser.add_argument("--text-rounds-failed", type=int, default=0, help="Failed text tuning rounds")
    parser.add_argument("--warn-only", action="store_true", help="Always exit 0")
    args = parser.parse_args(argv)

    terms = load_lexicon(args.lexicon)

    if args.clauses_json:
        clauses = json.loads(Path(args.clauses_json).read_text(encoding="utf-8"))
        print(json.dumps(attribute_fault(clauses), ensure_ascii=False, indent=2))
        return 0

    if args.habit_line is not None:
        res = validate_habit_entry(args.habit_line, terms)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if (args.warn_only or res["ok"]) else 1

    if args.text is not None:
        content = args.text
    elif args.file:
        content = Path(args.file).read_text(encoding="utf-8")
    else:
        content = sys.stdin.read()

    hits = scan_text(content, terms)
    interaction = decide_interaction_mode(
        hits,
        supports_interactive_ui=not args.no_ui,
        coupled_continuous_params=args.coupled_params,
        text_rounds_failed=args.text_rounds_failed,
    )
    report = {
        "ok": len(hits) == 0,
        "hit_count": len(hits),
        "hits": hits,
        "trigger_grill_me": len(hits) > 0,
        "interaction": interaction,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if (args.warn_only or not hits) else 1


if __name__ == "__main__":
    raise SystemExit(main())
