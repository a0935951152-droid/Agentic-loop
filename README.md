# ~/Agent — ML → LLM → Agent → Product 管線 + 可調整儀錶板

四段管線共用一份 JSONL 事件格式（`pipeline/common/tracker.py`），儀錶板只讀
`runs/`，面板全由 `dashboard/dashboard.yaml` 定義——改 YAML 就能客製，不動程式碼。

設計思想濃縮自五個專案＋loop engineering（詳見 **`設計思想.md`**，天條見 **`CLAUDE.md`**，
完整解釋見 **`系統詳解.md`**）：
**實驗要留痕（Assyrian-NLP）、運維要一鍵（MISA）、改動要可回溯（NRF-keyless）、
耦合只靠合約（AIlen-speakin）、出貨要人拍板（Allen-Dictionary）、
迴圈要有目標與護欄（loop engineering）。**
skill 治理：SkillOpt 產物一律 `candidate` → 人工 `agent promote` → 才能 `publish`。
目標迴圈：`agent loop`——YAML 定義 goal/step/guards，達標即停、護欄防跑不停。

```
Stage 1  ML/DL     pipeline/01_ml/       訓練（GPU 0 / 1080 Ti；demo 為 numpy 玩具模型）
Stage 2  LLM       pipeline/02_llm/      打 ~/llm 平台 OpenAI 相容端點做評測
Stage 3  Agent     pipeline/03_agent/    microsoft/SkillOpt 煉 skill → skills/<name>/
Stage 4  Product   pipeline/04_product/  gh skill publish 發佈成可安裝套件
                        │
                        ▼ 全部寫 runs/<stage>/<run_id>.jsonl
         Dashboard dashboard/            FastAPI + 純前端，port 8600
```

## 快速開始

```bash
cd ~/Agent
make setup        # 建 .venv、裝 requirements.txt（含 skillopt）
make demo         # 四段各跑一次示範，產生 runs/ 數據
make dashboard    # http://localhost:8600（或 make dashboard-docker）
```

## 核心依賴

- **SkillOpt**（<https://github.com/microsoft/SkillOpt>，pip 版 0.2.0）：文字空間優化器。
  rollout → reflect → select/apply edits → validation gate，產出 `<out_root>/best_skill.md`。
  CLI：`skillopt-train / skillopt-eval / skillopt-sleep`（夜間自我進化）。
  內建 envs：searchqa、alfworld、docvqa、officeqa、spreadsheetbench、
  livemathematicianbench；自定任務照 `envs/_template` 加。
  backend 有 `qwen_chat`（任何 OpenAI 相容端點 → 可接本機 llama.cpp，
  範本在 `pipeline/03_agent/configs/local_llamacpp.yaml`）、`claude_code_exec`、
  `azure_openai` 等。
- **gh skill**（GitHub CLI ≥ 2.90，preview）：`search / install / preview / publish /
  update / list`，走 agentskills.io 規格；`publish` 前用
  `make product-check` 先驗佈局。

## 客製儀錶板

編輯 `dashboard/dashboard.yaml`：panel 類型有 `stat` / `line` / `runs` / `logs`，
每個可設 `width: 1..4`、`run: latest|<run_id>`、`refresh_seconds` 全域刷新。
前端每次刷新重讀設定，存檔即生效。

## 接真專案

1. **ML**：把訓練程式加上 `Tracker("ml")` 的 `metric()/artifact()` 呼叫；
   跑前 `export CUDA_VISIBLE_DEVICES=0`。
2. **LLM**：`make llm`（需 ~/llm 平台在跑；模型引用 `~/models/`，不要複製進來）。
3. **Agent**：`make agent`（真跑 SkillOpt；先 `--dry-run` 驗流程）。
4. **Product**：`pipeline/04_product/publish.py --skill <name> --repo <owner>/<repo>`。
