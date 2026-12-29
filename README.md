# 信任度任務路由器（Trust Gate Router）

用「能不能回頭（單向門／雙向門）＋打折後的真實勝率＋連續失敗斷路器」，自動決定每筆 AI 任務要走多嚴的驗收閘門，不靠口頭信心放行。

## 解決什麼問題
- 避免對「小樣本連勝」過度自信（預設先驗 50%，至少穩過 7 次才解鎖快車道）
- 避免 AI 像賭徒翻倍凹單（連撞 2 次失敗強制停機，重驗假設）
- 避免用同一套重型流程卡死可逆小任務，也避免放水給不可逆高風險動作

## 四條自動分流車道
| 車道 | 觸發條件 | 對應閘門 |
| :--- | :--- | :--- |
| `STOP_RECHECK_PREMISE` | 連續失敗 ≥ 2 次 | 強制暫停，重驗底層假設 |
| `ONE_WAY_STRICT` | 不可逆或破壞半徑 = `high` | Monty 硬檢查＋突變測試＋Mira 盲審＋人工拍板 |
| `FAST_AUTO` | 可逆、`low` 風險、打折勝率 ≥ 80% | 僅跑自動檢查後直接放行 |
| `BRANCH_TESTED` | 其餘可逆任務 | 隔離分支＋跑完硬測試收據再合入 |

## 快速用法
```python
from trust_gate_router import TaskHistory, route_task

result = route_task(
    reversible=True,              # 出事能不能低成本回滾
    blast_radius="low",           # "low" / "medium" / "high"
    history=TaskHistory(wins=14, total=14, consecutive_fails=0),
)
# -> {'lane': 'FAST_AUTO', 'gate': 'auto_check_only', 'budget': 0.56}
```

## 安裝與測試
```bash
pip install -e ".[dev]"
pytest
```
