"""Human Language Translator (NLP Meta Model x Ericksonian Intent Compiler).

Core principle:
- Meta Model (理性腦): Decompress deletions/distortions/generalizations on hard boundaries,
  risks, and pass criteria — zero silent guessing (`source == "guess"` blocks dispatch).
- Ericksonian / Milton Model (感性腦): Deliberately preserve creative/exploratory freedom in
  `fuzzy_how`, and anchor sensory/taste terms via HABITS refs, reference anchors, or
  on-demand interactive tuning templates (not fake numeric scores).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

DEFAULT_LEXICON_PATH = Path(__file__).resolve().parent / "lexicon.json"

ProvenanceSource = Literal["user", "fact", "guess"]
InteractionMode = Literal["discrete_choices", "interactive_tuning_template", "extreme_ab_fallback"]

_ASCII_WORD_RE = re.compile(r"^[A-Za-z0-9 _-]+$")
_HABIT_REF_RE = re.compile(r"\bhabit/[a-z0-9-]+\b")
_NEGATION_PREFIXES = ("不再使用", "不使用", "已排除", "排除模糊詞", "不要用")


@dataclass
class FieldValue:
    """A contract field locked with L1 Provenance (`user` | `fact` | `guess`)."""

    value: Any
    source: ProvenanceSource = "guess"
    evidence: str = ""


@dataclass
class RoundtripMetric:
    """Visual/multimodal reverse-verification contract (attached ONLY when anchors exist)."""

    color_delta_e_max: float = 1.0
    structure_iou_min: float = 0.85
    semantic_distance_max: float = 0.15
    taste_flip_rate_target: float = 0.01
    escalation_rule: str = (
        "純文字逆向誤差超標時，改掛參考圖／遮罩／互動調參模板，不硬堆提示詞"
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "color_delta_e_max": self.color_delta_e_max,
            "structure_iou_min": self.structure_iou_min,
            "semantic_distance_max": self.semantic_distance_max,
            "taste_flip_rate_target": self.taste_flip_rate_target,
            "escalation_rule": self.escalation_rule,
        }


@dataclass
class IntentContract:
    """Compact 5-line Pre-flight Intent Contract bound to Trust Gate Router."""

    goal: FieldValue
    target_runtime: FieldValue = field(
        default_factory=lambda: FieldValue("local_default", "fact", "default")
    )
    route_policy: FieldValue = field(
        default_factory=lambda: FieldValue("local_only", "fact", "default")
    )
    pass_criteria: FieldValue = field(default_factory=lambda: FieldValue([], "guess", ""))
    forbidden: FieldValue = field(default_factory=lambda: FieldValue([], "fact", "default"))
    reversible: bool = True
    cost_bearing: bool = False
    blast_radius: str = "low"
    files_touched: int = 1
    is_spec_or_cross_repo: bool = False
    is_visual_or_media: bool = False
    anchors: list[str] = field(default_factory=list)
    habit_refs: list[str] = field(default_factory=list)
    roundtrip_metric: RoundtripMetric | None = None
    fuzzy_how: str = "free"

    def __post_init__(self) -> None:
        # Scoped attachment: visual reverse-verification only applies when anchors/media exist.
        if (self.anchors or self.is_visual_or_media) and self.roundtrip_metric is None:
            self.roundtrip_metric = RoundtripMetric()


def load_lexicon(path: Path | str | None = None) -> dict[str, dict[str, Any]]:
    lex_path = Path(path) if path is not None else DEFAULT_LEXICON_PATH
    data = json.loads(lex_path.read_text(encoding="utf-8"))
    return data.get("terms", {})


def _mask_compounds(text: str, compounds: list[str]) -> str:
    masked = text
    for compound in compounds:
        if compound:
            masked = masked.replace(compound, " " * len(compound))
    return masked


def _is_explicitly_negated(text: str, match_start: int) -> bool:
    prefix_window = text[max(0, match_start - 12) : match_start]
    return any(neg in prefix_window for neg in _NEGATION_PREFIXES)


def _match_word(text: str, word: str) -> bool:
    if _ASCII_WORD_RE.match(word):
        pattern = re.compile(
            rf"(?<![A-Za-z0-9_-]){re.escape(word)}(?![A-Za-z0-9_-])", re.IGNORECASE
        )
        for m in pattern.finditer(text):
            if not _is_explicitly_negated(text, m.start()):
                return True
        return False

    start = 0
    lower_text = text.lower()
    lower_word = word.lower()
    while True:
        idx = lower_text.find(lower_word, start)
        if idx == -1:
            return False
        if not _is_explicitly_negated(text, idx):
            return True
        start = idx + len(lower_word)


def scan_text(
    text: str,
    terms: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Scan plain text for unresolved fuzzy terms with word-boundary & compound guards."""
    lexicon = terms if terms is not None else load_lexicon()
    hits: list[dict[str, Any]] = []

    for canonical, spec in lexicon.items():
        masked = _mask_compounds(text, spec.get("exclude_compounds", []))
        candidates = [canonical] + spec.get("aliases", [])
        matched = [w for w in candidates if _match_word(masked, w)]
        if matched:
            slots = spec.get("required_slots", [])
            hits.append(
                {
                    "term": canonical,
                    "matched": matched,
                    "mode": spec.get("mode", "meta_model"),
                    "zone": spec.get("zone", "hard_spec"),
                    "interaction": spec.get("interaction", "discrete_tags"),
                    "required_slots": [s["slot"] for s in slots],
                    "next_grill_question": slots[0]["ask"] if slots else "",
                }
            )
    return hits


def _flatten_value(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, str):
        return val
    if isinstance(val, (list, tuple)):
        return "\n".join(_flatten_value(x) for x in val)
    if isinstance(val, dict):
        return "\n".join(_flatten_value(v) for v in val.values())
    return str(val)


def scan_contract(
    contract: IntentContract,
    terms: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Scan ONLY contract field values (never JSON keys or `fuzzy_how`) + provenance gaps."""
    lexicon = terms if terms is not None else load_lexicon()
    provenance_gaps: list[dict[str, str]] = []

    checked_fields = {
        "goal": contract.goal,
        "target_runtime": contract.target_runtime,
        "route_policy": contract.route_policy,
        "pass_criteria": contract.pass_criteria,
        "forbidden": contract.forbidden,
    }

    text_chunks: list[str] = []
    for name, fv in checked_fields.items():
        if fv.source == "guess":
            provenance_gaps.append(
                {"field": name, "reason": "missing_provenance_source_is_guess"}
            )
        if name in ("goal", "pass_criteria", "forbidden"):
            text_chunks.append(_flatten_value(fv.value))

    hits = scan_text("\n".join(text_chunks), lexicon)

    # Mutual check with HABITS.md: if Ericksonian taste hits already have habit_refs attached,
    # mark them as anchored so the router can offer "reuse existing habit?" instead of re-grilling.
    unresolved_hits: list[dict[str, Any]] = []
    reusable_habit_hits: list[dict[str, Any]] = []
    for hit in hits:
        if hit["mode"] == "ericksonian" and contract.habit_refs:
            reusable_habit_hits.append(hit)
        else:
            unresolved_hits.append(hit)

    return {
        "ok": len(unresolved_hits) == 0 and len(provenance_gaps) == 0,
        "hits": unresolved_hits,
        "reusable_habit_hits": reusable_habit_hits,
        "provenance_gaps": provenance_gaps,
    }


def should_compile_intent(
    contract: IntentContract,
    terms: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Objective 5-condition triage gate (zero fuzzy 'big task' wording)."""
    reasons: list[str] = []
    if not contract.reversible or contract.blast_radius == "high":
        reasons.append("irreversible_or_high_blast")
    if contract.cost_bearing:
        reasons.append("cost_bearing_or_quota_spend")
    if contract.files_touched >= 2 or contract.is_spec_or_cross_repo:
        reasons.append("multi_file_or_spec_boundary")
    if contract.anchors or contract.is_visual_or_media:
        reasons.append("visual_or_multimodal_output")

    scan = scan_contract(contract, terms)
    if scan["hits"]:
        reasons.append("unresolved_fuzzy_terms")

    return {
        "trigger": len(reasons) > 0,
        "fast_path": len(reasons) == 0,
        "reasons": reasons,
        "scan": scan,
    }


def decide_interaction_mode(
    hits: list[dict[str, Any]],
    *,
    supports_interactive_ui: bool = True,
    coupled_continuous_params: int = 0,
    text_rounds_failed: int = 0,
) -> dict[str, Any]:
    """Decide discrete choices vs. interactive tuning template vs. text-only fallback.

    Boundary rule (domain-agnostic, not limited to UI design):
    - Discrete tag/choice terms (e.g. `合理`, `安全`) NEVER force a knob panel.
    - Trigger interactive tuning template ONLY when:
      (a) a hit is `coupled_tuning`, OR
      (b) `coupled_continuous_params >= 3`, OR
      (c) text back-and-forth failed to converge for `text_rounds_failed >= 2` rounds.
    - If the active channel cannot render interactive UI, gracefully degrade to extreme A/B
      samples (`degraded_from_ui_panel=True`) so the workflow never deadlocks.
    """
    coupled_terms = [h["term"] for h in hits if h.get("interaction") == "coupled_tuning"]
    needs_tuning_template = (
        len(coupled_terms) > 0
        or coupled_continuous_params >= 3
        or text_rounds_failed >= 2
    )

    if not needs_tuning_template:
        return {
            "mode": "discrete_choices",
            "trigger_ui_tuning_template": False,
            "degraded_from_ui_panel": False,
            "coupled_terms": [],
            "reason": "discrete_tags_sufficient",
        }

    reason = (
        "text_convergence_circuit_breaker"
        if text_rounds_failed >= 2
        else "coupled_continuous_parameters"
    )

    if supports_interactive_ui:
        return {
            "mode": "interactive_tuning_template",
            "trigger_ui_tuning_template": True,
            "degraded_from_ui_panel": False,
            "coupled_terms": coupled_terms,
            "reason": reason,
        }

    return {
        "mode": "extreme_ab_fallback",
        "trigger_ui_tuning_template": False,
        "degraded_from_ui_panel": True,
        "coupled_terms": coupled_terms,
        "reason": f"{reason}_channel_no_ui",
    }


def validate_habit_entry(
    rule_line: str,
    terms: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Lexicon <-> HABITS.md mutual check: block unanchored fuzzy slogans from entering HABITS."""
    hits = scan_text(rule_line, terms)
    has_habit_ref = bool(_HABIT_REF_RE.search(rule_line))
    if hits and not has_habit_ref:
        return {
            "ok": False,
            "hits": hits,
            "reason": "fuzzy_habit_missing_dossier_ref",
        }
    return {"ok": True, "hits": hits, "has_habit_ref": has_habit_ref}


def attribute_fault(clause_results: list[dict[str, Any]]) -> dict[str, Any]:
    """Split failures between Translator vs. Executor fault (fail-closed: default unambiguous=False)."""
    total = len(clause_results)
    passed = 0
    translator_faults: list[str] = []
    executor_faults: list[str] = []

    for item in clause_results:
        cid = str(item.get("id", "unknown"))
        # Fail-closed: if an independent judge did not explicitly confirm IR clarity,
        # never silently blame the executor.
        clear = bool(item.get("ir_unambiguous", False))
        ok = bool(item.get("achieved", False))
        if ok:
            passed += 1
        elif not clear:
            translator_faults.append(cid)
        else:
            executor_faults.append(cid)

    return {
        "total_clauses": total,
        "achieved_clauses": passed,
        "compliance_rate": round(passed / total, 4) if total else 0.0,
        "translator_faults": translator_faults,
        "executor_faults": executor_faults,
    }
