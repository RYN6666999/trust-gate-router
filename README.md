# 信任度任務路由器 × 人類語言翻譯器（Trust Gate Router v0.2）

把 **NLP 後設模式（Meta Model）× 艾瑞克森語境（Ericksonian）雙模式意圖編譯器** 直接綁進 **Trust Gate Router**，在零新常駐服務、零外部依賴的前提下，同時解決兩件事：
1. **進門前防腦補**：對目標、風險、驗收條件強制執行 Meta Model 解壓縮（凡是 `guess` 或未定界模糊詞一律攔截）；對實作解法（`fuzzy_how`）與感官美學刻意保留艾瑞克森語境空間。
2. **進門後分車道**：用「單向門／雙向門＋Laplace 打折勝率＋連續失敗斷路器」，自動決定每筆任務要走多嚴的驗收閘門。

## 核心設計（五大對齊原則）

1. **客觀四指標檢傷分流（告別模糊的「大事」）**：滿足任一條才啟動意圖編譯，全沒中則 `0ms` 走快車道：
   - 不可逆或 `blast_radius == "high"`
   - 跨檔案（`files_touched >= 2`）、跨 repo 或規格書變更
   - 視覺／多模態產出（附帶 `anchors` 或 `is_visual_or_media=True`）
   - 掃描命中未定界模糊詞
2. **辭海（空白量尺表）↔ `HABITS.md`（個人尺寸卡）雙向牽制**：
   - `lexicon.json` 只存人機語言落差的解壓縮規則，不存個人品味；
   - `validate_habit_entry()` 擋下沒附 `habit/<slug>` 錨點的空話偏好；
   - 對話中若已掛上 `habit_refs`，系統自動標記可沿用既有習慣，免重複盤問。
3. **詞界＋技術複合詞防誤殺**：英文採詞界正則（`property` 不再誤咬 `proper`、`SSRF-safe` 不再誤咬 `safe`、`taste_and_values` 不再自爆），中文排除技術複合詞（`快取`、`快照`、`左右對齊`、`機器學習`），並只掃契約值而非 JSON 鍵名。
4. **參考圖逆向驗收契約（作用域隔離）**：`RoundtripMetric`（`ΔE`、`IoU`、語意距離、翻車率）僅在附帶 `anchors` 或視覺／多模態任務時自動掛載，純後端／腳本任務不背空殼欄位。
5. **互動調參模板雙觸發＋純文字降級（不限 UI、零死鎖）**：
   - 離散標籤型模糊詞（如 `合理`、`安全`）走白話選擇題，**絕不**強開滑桿面板；
   - 真正含多維連續耦合參數（`>= 3`）或文字微調連敗 `>= 2` 輪時，自動切換為一次性互動調參模板（適用 UI 動效、語音韻律、排序權重、財務敏感度等所有連續領域）；
   - 純文字通道（如 Discord／終端機）自動降級為「2–3 組極端樣本二選一」並標記 `degraded_from_ui_panel=True`，絕不卡死。

## 五條自動分流車道

| 車道 | 觸發條件 | 對應閘門 |
| :--- | :--- | :--- |
| `STOP_RECHECK_PREMISE` | 連續失敗 ≥ 2 次 | 強制暫停，重驗底層假設 |
| `CLARIFY_INTENT` | 檢傷觸發且含未定界模糊詞或 `guess` 缺口 | 依參數性質切 `discrete_choices` / `interactive_tuning_template` / `extreme_ab_fallback` |
| `ONE_WAY_STRICT` | 不可逆或破壞半徑 = `high` | Monty 硬檢查＋突變測試＋Mira 盲審＋人工拍板 |
| `FAST_AUTO` | 可逆、`low` 風險、打折勝率 ≥ 80% | 僅跑自動檢查後直接放行 |
| `BRANCH_TESTED` | 其餘可逆任務 | 隔離分支＋跑完硬測試收據再合入 |

## 快速用法

### 1. 意圖編譯＋路由一體化（推薦）
```python
from trust_gate_router import FieldValue, IntentContract, TaskHistory, route_with_intent

contract = IntentContract(
    goal=FieldValue("更新 sw.js 快取並將按鈕左右對齊", source="user"),
    pass_criteria=FieldValue(["HTTP 200", "sw.js 快取清單含新檔"], source="fact"),
    reversible=True,
    blast_radius="low",
    files_touched=2,
)
result = route_with_intent(contract, TaskHistory(wins=14, total=14))
# -> lane == "FAST_AUTO", roundtrip_metric == None
```

### 2. 純路由（向下相容 v0.1）
```python
from trust_gate_router import TaskHistory, route_task

result = route_task(
    reversible=True,
    blast_radius="low",
    history=TaskHistory(wins=14, total=14, consecutive_fails=0),
)
# -> {'lane': 'FAST_AUTO', 'gate': 'auto_check_only', 'budget': 0.56}
```

### 3. CLI 機械卡口（供 `pre-commit` / `wm check` / CI 呼叫）
```bash
trust-gate-lint --text "設一個合理的 timeout"
trust-gate-lint --habit-line "- [H-01][ui] 畫面要有質感 -> ref: habit/minimal-clean"
```

## 安裝與測試
```bash
pip install -e ".[dev]"
pytest -v
```
