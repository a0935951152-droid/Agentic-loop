PY := .venv/bin/python

.PHONY: setup demo ml llm agent product dashboard dashboard-docker

setup:            ## 建 .venv 並安裝相依（主機沒裝 python3.14-venv，用 uv）
	uv venv .venv
	uv pip install -r requirements.txt --python .venv/bin/python

demo: ml llm-dry agent-dry product-check  ## 四段管線各跑一次示範，餵數據給儀錶板

ml:               ## Stage 1: ML 訓練示範
	$(PY) pipeline/01_ml/train_demo.py --epochs 30

llm:              ## Stage 2: 打本機 llama.cpp 端點評測
	$(PY) pipeline/02_llm/eval_llm.py --base-url http://localhost:8080/v1

llm-dry:
	$(PY) pipeline/02_llm/eval_llm.py --dry-run

agent:            ## Stage 3: SkillOpt 訓練 skill（真跑）
	$(PY) pipeline/03_agent/run_skillopt.py --skill-name demo-skill

agent-dry:
	$(PY) pipeline/03_agent/run_skillopt.py --skill-name demo-skill --dry-run

product-check:    ## Stage 4: 驗證 skill 佈局（不發佈）
	$(PY) pipeline/04_product/publish.py --skill demo-skill --check-only

promote:          ## 人工拍板：candidate → verified（SKILL=名稱）
	$(PY) pipeline/04_product/publish.py --skill $(SKILL) --promote

dashboard:        ## 開發模式：venv 起儀錶板 http://localhost:8600
	.venv/bin/uvicorn dashboard.app:app --host 0.0.0.0 --port 8600

dashboard-docker: ## 部署模式：Docker 起儀錶板
	docker compose up -d --build dashboard
