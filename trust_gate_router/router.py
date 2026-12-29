from dataclasses import dataclass


@dataclass
class TaskHistory:
    wins: int = 0
    total: int = 0
    consecutive_fails: int = 0

    @property
    def conservative_win_rate(self) -> float:
        # 基礎率打折（Laplace 平滑）：沒數據前預設 50%，避免 2/2 就自以為 100% 穩
        return (self.wins + 1) / (self.total + 2)


def route_task(reversible: bool, blast_radius: str, history: TaskHistory) -> dict:
    # 1. 硬斷路器：連撞 2 次失敗 → 禁止像馬丁格爾一樣越補越大包
    if history.consecutive_fails >= 2:
        return {"lane": "STOP_RECHECK_PREMISE", "gate": "pause + re-verify assumption", "budget": 0.0}

    p = history.conservative_win_rate

    # 2. 單向門（不可逆 / 高破壞）：就算過去 20 連勝也走最嚴閘門 + 人工拍板
    if not reversible or blast_radius == "high":
        return {"lane": "ONE_WAY_STRICT", "gate": "monty + mutation + mira_blind + human_signoff", "budget": round(p * 0.25, 2)}

    # 3. 雙向門 + 低風險 + 打折後勝率 >= 80%：自動放行，賺速度
    if p >= 0.80 and blast_radius == "low":
        return {"lane": "FAST_AUTO", "gate": "auto_check_only", "budget": round(p * 0.60, 2)}

    # 4. 其餘雙向門：隔離分支 + 硬測試（半凱利思維）
    return {"lane": "BRANCH_TESTED", "gate": "worktree + pytest + receipt", "budget": round(p * 0.50, 2)}
