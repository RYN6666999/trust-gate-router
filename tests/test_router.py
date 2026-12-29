from trust_gate_router import TaskHistory, route_task


def test_laplace_smoothing_default_prior():
    assert TaskHistory().conservative_win_rate == 0.5
    assert TaskHistory(wins=2, total=2).conservative_win_rate == 0.75


def test_circuit_breaker_stops_after_two_consecutive_fails():
    res = route_task(
        reversible=True,
        blast_radius="low",
        history=TaskHistory(wins=20, total=22, consecutive_fails=2),
    )
    assert res == {
        "lane": "STOP_RECHECK_PREMISE",
        "gate": "pause + re-verify assumption",
        "budget": 0.0,
    }


def test_one_way_door_or_high_blast_radius_always_strict():
    history = TaskHistory(wins=20, total=20, consecutive_fails=0)

    irreversible = route_task(reversible=False, blast_radius="low", history=history)
    assert irreversible["lane"] == "ONE_WAY_STRICT"
    assert irreversible["gate"] == "monty + mutation + mira_blind + human_signoff"
    assert irreversible["budget"] == round((21 / 22) * 0.25, 2)

    high_blast = route_task(reversible=True, blast_radius="high", history=history)
    assert high_blast["lane"] == "ONE_WAY_STRICT"
    assert high_blast["budget"] == round((21 / 22) * 0.25, 2)


def test_fast_auto_readme_example():
    result = route_task(
        reversible=True,
        blast_radius="low",
        history=TaskHistory(wins=14, total=14, consecutive_fails=0),
    )
    assert result == {
        "lane": "FAST_AUTO",
        "gate": "auto_check_only",
        "budget": 0.56,
    }


def test_branch_tested_for_medium_risk_or_low_confidence():
    low_sample = route_task(
        reversible=True,
        blast_radius="low",
        history=TaskHistory(wins=2, total=2, consecutive_fails=0),
    )
    assert low_sample == {
        "lane": "BRANCH_TESTED",
        "gate": "worktree + pytest + receipt",
        "budget": 0.38,
    }

    medium_blast = route_task(
        reversible=True,
        blast_radius="medium",
        history=TaskHistory(wins=14, total=14, consecutive_fails=0),
    )
    assert medium_blast == {
        "lane": "BRANCH_TESTED",
        "gate": "worktree + pytest + receipt",
        "budget": 0.47,
    }
