"""Mutation-proof tests for NLP Meta Model x Ericksonian Intent Compiler + Trust Gate Router."""

from __future__ import annotations

import json

from trust_gate_router import (
    FieldValue,
    IntentContract,
    TaskHistory,
    attribute_fault,
    decide_interaction_mode,
    route_with_intent,
    scan_contract,
    scan_text,
    should_compile_intent,
    validate_habit_entry,
)
from trust_gate_router.cli import main as cli_main


def test_red_team_false_positives_are_eliminated():
    """Mutation proof: technical compounds, flags, and identifiers must NEVER false-trigger."""
    technical = (
        "更新 sw.js 快取與快照，將按鈕左右對齊，"
        "使用 wm boot --fast 與 SSRF-safe 模式檢查 CSS property 與 taste_and_values"
    )
    assert scan_text(technical) == []

    negated = "timeout_ms=10000（已定死上限，不再使用合理/穩定等模糊詞）"
    assert scan_text(negated) == []


def test_true_fuzzy_terms_are_caught_with_nlp_mode():
    hits = scan_text("請設一個合理的超時時間，順便讓整體神韻更對味")
    terms = {h["term"]: h for h in hits}
    assert "合理" in terms
    assert terms["合理"]["mode"] == "meta_model"
    assert terms["合理"]["interaction"] == "discrete_tags"

    assert "整體神韻" in terms
    assert terms["整體神韻"]["mode"] == "ericksonian"
    assert terms["整體神韻"]["interaction"] == "coupled_tuning"


def test_clean_contract_does_not_self_lock_and_bypasses_on_fast_path():
    contract = IntentContract(
        goal=FieldValue("fix cache property in sw.js", source="user"),
        pass_criteria=FieldValue(["HTTP 200", "sw.js cache updated"], source="fact"),
        reversible=True,
        blast_radius="low",
        files_touched=1,
    )
    triage = should_compile_intent(contract)
    assert triage["fast_path"] is True
    assert triage["reasons"] == []

    res = route_with_intent(contract, TaskHistory(wins=14, total=14))
    assert res["lane"] == "FAST_AUTO"
    assert res["roundtrip_metric"] is None
    assert res["nlp_split"]["ericksonian_how"] == "free"


def test_triage_triggers_on_objective_four_conditions():
    multi_file = IntentContract(
        goal=FieldValue("refactor router and tests", source="user"),
        pass_criteria=FieldValue(["pytest passes"], source="fact"),
        files_touched=2,
    )
    assert "multi_file_or_spec_boundary" in should_compile_intent(multi_file)["reasons"]

    visual = IntentContract(
        goal=FieldValue("match glass orb refraction", source="user"),
        pass_criteria=FieldValue(["IOR=1.25", "disp=0.28"], source="fact"),
        anchors=["r2://refs/glass_orb_v3.png"],
    )
    assert "visual_or_multimodal_output" in should_compile_intent(visual)["reasons"]
    assert visual.roundtrip_metric is not None

    paid_gpu = IntentContract(
        goal=FieldValue("rent RTX 5090 pod for 5-min batch render", source="user"),
        pass_criteria=FieldValue(["mp4 >= 10KiB", "pod stopped"], source="fact"),
        reversible=True,
        blast_radius="low",
        files_touched=1,
        cost_bearing=True,
    )
    triage_paid = should_compile_intent(paid_gpu)
    assert triage_paid["trigger"] is True
    assert "cost_bearing_or_quota_spend" in triage_paid["reasons"]


def test_v22_optimal_and_batch_split_terms_caught_without_false_positives():
    hits_opt = scan_text("幫我更新一下最優化的管線工作流配置")
    assert any(h["term"] == "最優化" for h in hits_opt)
    hits_batch = scan_text("都做都做")
    assert any(h["term"] == "都做" for h in hits_batch)
    assert scan_text("請依最佳實踐與 best practice 執行，全部通過即可") == []


def test_guess_provenance_blocks_dispatch():
    contract = IntentContract(
        goal=FieldValue("deploy production worker", source="user"),
        pass_criteria=FieldValue([], source="guess"),
        reversible=False,
        blast_radius="high",
    )
    res = route_with_intent(contract, TaskHistory(wins=20, total=20))
    assert res["lane"] == "CLARIFY_INTENT"
    assert any(g["field"] == "pass_criteria" for g in res["provenance_gaps"])


def test_bdd_scenario_1_discrete_term_never_forces_ui_knob_panel():
    """BDD Scenario 1: `合理` has 4 discrete slots but MUST NOT force an interactive knob panel."""
    hits = scan_text("幫我設一個合理的 API timeout")
    decision = decide_interaction_mode(hits, supports_interactive_ui=True)
    assert decision["mode"] == "discrete_choices"
    assert decision["trigger_ui_tuning_template"] is False
    assert decision["degraded_from_ui_panel"] is False


def test_bdd_scenario_2_coupled_tuning_or_two_failed_rounds_triggers_template():
    """BDD Scenario 2: continuous coupled params (UI or non-UI) or 2 failed text rounds."""
    # Non-UI example: audio TTS / ranking weights with 4 coupled continuous parameters
    decision_coupled = decide_interaction_mode(
        [],
        supports_interactive_ui=True,
        coupled_continuous_params=4,
    )
    assert decision_coupled["mode"] == "interactive_tuning_template"
    assert decision_coupled["trigger_ui_tuning_template"] is True

    # Text convergence circuit breaker: 2 failed rounds escalates to interactive template
    decision_breaker = decide_interaction_mode(
        [],
        supports_interactive_ui=True,
        text_rounds_failed=2,
    )
    assert decision_breaker["mode"] == "interactive_tuning_template"
    assert decision_breaker["reason"] == "text_convergence_circuit_breaker"


def test_bdd_scenario_3_text_only_channel_degrades_gracefully_without_deadlock():
    """BDD Scenario 3: coupled term on text-only channel degrades to extreme A/B fallback."""
    hits = scan_text("把這顆玻璃球的整體神韻調對味")
    decision = decide_interaction_mode(hits, supports_interactive_ui=False)
    assert decision["mode"] == "extreme_ab_fallback"
    assert decision["trigger_ui_tuning_template"] is False
    assert decision["degraded_from_ui_panel"] is True


def test_habits_and_lexicon_mutual_check():
    # Direction A: lexicon blocks unanchored fuzzy slogan from entering HABITS.md
    bad = validate_habit_entry("- [H-09][ui] 畫面要有質感")
    assert bad["ok"] is False
    assert bad["reason"] == "fuzzy_habit_missing_dossier_ref"

    # With habit/<slug> dossier ref, allowed
    good = validate_habit_entry("- [H-09][ui] 畫面要有質感 -> ref: habit/minimal-clean")
    assert good["ok"] is True

    # Direction B: contract carrying habit_refs marks Ericksonian taste hits as reusable
    contract = IntentContract(
        goal=FieldValue("把首頁做得有質感", source="user"),
        pass_criteria=FieldValue(["通過視覺抽檢"], source="fact"),
        is_visual_or_media=True,
        habit_refs=["habit/minimal-clean"],
    )
    scan = scan_contract(contract)
    assert scan["ok"] is True
    assert len(scan["reusable_habit_hits"]) == 1


def test_attribute_fault_is_fail_closed_by_default():
    """Missing `ir_unambiguous` MUST default to translator_fault, never silently blame executor."""
    res = attribute_fault(
        [
            {"id": "c1", "achieved": True},
            {"id": "c2", "achieved": False},  # ir_unambiguous omitted -> fail-closed
            {"id": "c3", "achieved": False, "ir_unambiguous": True},
        ]
    )
    assert res["translator_faults"] == ["c2"]
    assert res["executor_faults"] == ["c3"]
    assert res["compliance_rate"] == 0.3333


def test_cli_exit_codes_for_pre_commit_and_ci(capsys):
    assert cli_main(["--text", "timeout_ms=10000, sw.js 快取, property"]) == 0
    out_clean = json.loads(capsys.readouterr().out)
    assert out_clean["ok"] is True

    assert cli_main(["--text", "設一個合理的 timeout"]) == 1
    out_fuzzy = json.loads(capsys.readouterr().out)
    assert out_fuzzy["ok"] is False
    assert out_fuzzy["interaction"]["mode"] == "discrete_choices"

    assert cli_main(["--habit-line", "- [H-01][ui] 要有質感"]) == 1
    assert cli_main(["--habit-line", "- [H-01][ui] 要有質感 -> ref: habit/clean"]) == 0
