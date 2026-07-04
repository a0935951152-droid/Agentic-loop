# 變更審查記錄：導入 loop engineering

- **作者**：Claude（Allen 授意）
- **日期**：2026-07-05
- **範圍**：pipeline/common（合約擴充）、pipeline/05_loop（新模組）、dashboard、bin/agent、文件
- **關聯 commit**：<合併後補>

## 1. 動機（為什麼改）

導入網路上的 **loop engineering** 概念（觸發器＋可驗證目標＋護欄的 agent 迴圈設計），
讓管線各段能被「反覆執行直到達標」的迴圈包起來，而不是每次人工下一次指令。
與現有治理精神一致：目標達成與否由自動驗證（讀 runs/ 的 metric）判定，不信 agent 自評。

## 2. 變更清單（改了什麼）

| 檔案 | 動作 | 摘要 |
|---|---|---|
| `pipeline/common/tracker.py` | 修改 | stage 集合加入 `loop`（**加值，不改既有語意**，舊 reader 不受影響） |
| `pipeline/05_loop/loop_runner.py` | 新增 | 通用 Loop 引擎：YAML 定義 goal/step/guards |
| `loops/skill-quality.yaml` | 新增 | 範例 loop 規格（煉 skill 直到 val_score 達標） |
| `dashboard/dashboard.yaml` | 修改 | 加 Loop 面板列 |
| `bin/agent` | 修改 | 加 `agent loop [spec]` |
| `CLAUDE.md` / `設計思想.md` / `系統詳解.md` / `README.md` | 修改 | 天條 8（迴圈必帶護欄）、思想來源 #6、詳解新章節 |

## 3. 影響 / 風險

- tracker 合約：**只加 enum 值**，事件欄位不動；儀錶板 API 對 stage 泛用，零改動即相容。
- 護欄皆為硬性（max_iters / max_minutes / patience / max_step_failures），
  預設保守，無限迴圈與成本爆炸風險受控。
- 不影響治理門：loop 只驅動「煉」，promote/publish 仍需人工。

## 4. 回滾方式

`git revert` 本次 commit；runs/loop/ 事件檔為熱資料可直接刪除。
