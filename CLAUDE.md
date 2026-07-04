# CLAUDE.md — ~/Agent 專案導覽 + 天條

> 本檔＝專案導覽 + 協作守則，給人與 Claude Code 共用。主機層規範（GPU/隔離/模型路徑）
> 見 `~/CLAUDE.md`；本檔只談本專案。設計思想來源與對照見 **`設計思想.md`**。

## 專案一句話

ML → LLM → Agent → Product 四段管線＋YAML 驅動儀錶板：訓練模型、評測本機 LLM、
用 SkillOpt 煉 agent skill、經人工治理門後以 `gh skill` 發佈成可安裝套件。

## 天條（違反會弄壞管線或讓下游全錯）

1. **tracker 事件 schema 是全系統唯一合約**（`pipeline/common/tracker.py`）：
   管線與儀錶板只靠它耦合。**只准加欄位**，不准改名/刪欄位/改語意；
   stage 只能是 `ml|llm|agent|product|loop`。
2. **candidate vs verified**：SkillOpt 等自動產物一律 `status: candidate`；
   只有人工 `agent promote <skill>` 升 `verified` 才能 publish。
   **人類擁有最終發佈權**——不准繞過 `publish.py` 的治理門。
3. **寧缺勿濫**：品質門（`agent llm --gate X`、layout 驗證）不過就 fail，
   不硬發佈、不塞假數據充數。
4. **降級不壞**：外部服務（llama.cpp 端點、GPU）缺席時走 `--dry-run`/no-op，
   儀錶板遇到缺數據顯示空面板，不崩。
5. **環境**：venv 用 `uv venv .venv`（主機沒裝 python3.14-venv）；
   GPU 一律鎖 0（1080 Ti），跑重活前 `nvidia-smi` 確認空著（獨佔窗口）；
   模型引用 `~/models/`，不複製進專案。
6. **冷熱分離**：`runs/`、`pipeline/03_agent/work/`、`.venv` 是熱資料（gitignore）；
   `skills/`、設定、程式碼入庫。
7. **結構性改動先開審查記錄**：`reviews/` 複製模板（動機/變更/影響/回滾），
   尤其動到天條 1、2 的改動。
8. **迴圈必帶護欄**（loop engineering）：任何自動迴圈的 goal 必須可驗證
   （讀 `runs/` 的 metric，不信 agent 自評），且 `max_iters / max_minutes /
   patience / max_step_failures` 四道護欄缺一不可跑（`loop_runner.py` 會拒絕）；
   不可逆動作（promote/publish）永遠在迴圈外由人執行。

## 文件地圖

| 文件 | 用途 |
|---|---|
| `CLAUDE.md` | 本檔：導覽＋天條（session 入口，先讀這份） |
| `README.md` | 快速開始、依賴、接真專案 |
| `系統詳解.md` | 全套完整解釋（架構、合約、逐段詳解、治理、已驗證清單） |
| `設計思想.md` | 五個參考專案的思想萃取與對照表 |
| `dashboard/dashboard.yaml` | 儀錶板面板定義（改 YAML 即生效） |
| `reviews/` | 變更審查記錄 |
| `Makefile` / `bin/agent` | 兩個入口：make 目標 / 一鍵 CLI |

## 常用指令

```bash
export PATH="$HOME/Agent/bin:$PATH"
agent demo          # 四段 dry-run 餵數據
agent dashboard     # http://localhost:8600
agent llm --gate 0.75              # 真評測＋品質門
agent skill --skill-name X         # SkillOpt 真跑（config 見 03_agent/configs/）
agent loop [loops/spec.yaml]       # 目標迴圈：反覆執行 step 直到 goal 達標或護欄觸發
agent promote X && agent publish X owner/repo   # 人工拍板 → 發佈
agent status        # runs / skills / GPU 一眼看完
```
