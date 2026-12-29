from dataclasses import dataclass
from typing import Any

from .intent import (
    IntentContract,
    decide_interaction_mode,
    should_compile_intent,
)


@dataclass
class TaskHistory:
    wins: int = 0
    total: int = 0
    consecutive_fails: int = 0

    @property
    def conservative_win_rate(self) -> float:
        # 基礎率打折（Laplace 平滑）：沒數據前預設 50%，避免 2/2 就自以為 100% 穩
        return (self.wins + 1) / (self.total + 2)


def route_task(reversible: bool, blast_radius: str, history: TaskHistory) -> dict[str, Any]:
    # 1. 硬斷路器：連撞 2 次失敗 → 禁止像馬丁格爾一樣越補越大包
    if history.consecutive_fails >= 2:
        return {"lane": "STOP_RECHECK_PREMISE", "gate": "pause + re-verify assumption", "budget": 0.0}

    p = history.conservative_win_rate

    # 2. 單向門（不可逆 / 高破壞）：就算過去 20 連勝也走最嚴閘門 + 人工拍板
    if not reversible or blast_radius == "high":
        return {
            "lane": "ONE_WAY_STRICT",
            "gate": "monty + mutation + mira_blind + human_signoff",
            "budget": round(p * 0.25, 2),
        }

    # 3. 雙向門 + 低風險 + 打折後勝率 >= 80%：自動放行，賺速度
    if p >= 0.80 and blast_radius == "low":
        return {"lane": "FAST_AUTO", "gate": "auto_check_only", "budget": round(p * 0.60, 2)}

    # 4. 其餘雙向門：隔離分支 + 硬測試（半凱利思維）
    return {"lane": "BRANCH_TESTED", "gate": "worktree + pytest + receipt", "budget": round(p * 0.50, 2)}


def route_with_intent(
    contract: IntentContract,
    history: TaskHistory,
    *,
    supports_interactive_ui: bool = True,
    coupled_continuous_params: int = 0,
    text_rounds_failed: int = 0,
    terms: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Unified Intent Compiler + Trust Gate Router entrypoint.

    Order of mechanical checks:
    1. Consecutive-failure circuit breaker (`STOP_RECHECK_PREMISE`) always wins.
    2. Objective 4-condition triage (`should_compile_intent`).
    3. If triage triggers and Meta Model / provenance gaps remain unresolved ->
       block dispatch (`CLARIFY_INTENT`) with calibrated interaction mode
       (discrete choices vs. interactive tuning template vs. text-only A/B fallback).
    4. Once intent boundaries are locked -> delegate to `route_task` and attach
       scoped visual `roundtrip_metric` (only when anchors/media exist) + NLP split metadata.
    """
    if history.consecutive_fails >= 2:
        return {
            "lane": "STOP_RECHECK_PREMISE",
            "gate": "pause + re-verify assumption",
            "budget": 0.0,
            "triage": {"trigger": False, "fast_path": False, "reasons": ["circuit_breaker"]},
        }

    triage = should_compile_intent(contract, terms)
    scan = triage["scan"]

    # Fast-Path (0ms bypass): low-risk, reversible, single-file, non-visual, zero fuzzy terms.
    if triage["fast_path"]:
        base = route_task(contract.reversible, contract.blast_radius, history)
        base.update(
            {
                "triage": {"trigger": False, "fast_path": True, "reasons": []},
                "roundtrip_metric": None,
                "habit_refs": list(contract.habit_refs),
                "nlp_split": {
                    "meta_model_locked": True,
                    "ericksonian_how": contract.fuzzy_how,
                },
            }
        )
        return base

    # Triage triggered: block dispatch if fuzzy terms or `guess` provenance remain unresolved.
    if not scan["ok"]:
        interaction = decide_interaction_mode(
            scan["hits"],
            supports_interactive_ui=supports_interactive_ui,
            coupled_continuous_params=coupled_continuous_params,
            text_rounds_failed=text_rounds_failed,
        )
        return {
            "lane": "CLARIFY_INTENT",
            "gate": interaction["mode"],
            "budget": 0.0,
            "triage": {"trigger": True, "fast_path": False, "reasons": triage["reasons"]},
            "interaction": interaction,
            "hits": scan["hits"],
            "reusable_habit_hits": scan["reusable_habit_hits"],
            "provenance_gaps": scan["provenance_gaps"],
        }

    base = route_task(contract.reversible, contract.blast_radius, history)
    base.update(
        {
            "triage": {"trigger": True, "fast_path": False, "reasons": triage["reasons"]},
            "reusable_habit_hits": scan["reusable_habit_hits"],
            "roundtrip_metric": (
                contract.roundtrip_metric.to_dict() if contract.roundtrip_metric else None
            ),
            "habit_refs": list(contract.habit_refs),
            "nlp_split": {
                "meta_model_locked": True,
                "ericksonian_how": contract.fuzzy_how,
            },
        }
    )
    return base
