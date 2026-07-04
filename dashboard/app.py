"""可調整儀錶板後端（FastAPI）。

只讀 runs/ 下的 JSONL 事件檔，面板全部由 dashboard.yaml 定義——
改設定檔即可增刪面板，不用動程式碼（前端每次 refresh 會重抓 config）。

啟動（venv）：  .venv/bin/uvicorn dashboard.app:app --host 0.0.0.0 --port 8600
啟動（Docker）：docker compose up -d dashboard
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR = Path(os.environ.get("AGENT_RUNS_DIR", ROOT / "runs"))
CONFIG = Path(os.environ.get("AGENT_DASHBOARD_CONFIG", Path(__file__).parent / "dashboard.yaml"))
STATIC = Path(__file__).parent / "static"

app = FastAPI(title="Agent Pipeline Dashboard")


def read_events(stage: str, run_id: str) -> list[dict]:
    p = RUNS_DIR / stage / f"{run_id}.jsonl"
    if not p.exists():
        raise HTTPException(404, f"no such run: {stage}/{run_id}")
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def list_runs() -> list[dict]:
    runs = []
    for stage_dir in sorted(RUNS_DIR.glob("*")):
        if not stage_dir.is_dir():
            continue
        for f in stage_dir.glob("*.jsonl"):
            events = []
            try:
                events = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x]
            except Exception:
                pass
            if not events:
                continue
            last = events[-1]
            status = last["meta"].get("status", "running") if last["event"] == "end" else "running"
            runs.append({
                "stage": stage_dir.name, "run_id": f.stem,
                "start_ts": events[0]["ts"], "last_ts": last["ts"],
                "status": status, "n_events": len(events),
                "meta": events[0].get("meta", {}),
            })
    runs.sort(key=lambda r: r["start_ts"], reverse=True)
    return runs


def resolve_run(stage: str, run_id: str) -> str:
    if run_id != "latest":
        return run_id
    files = sorted((RUNS_DIR / stage).glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    if not files:
        raise HTTPException(404, f"no runs for stage {stage}")
    return files[-1].stem


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/config")
def get_config():
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


@app.get("/api/runs")
def get_runs():
    return list_runs()


@app.get("/api/series")
def get_series(stage: str, metric: str, run: str = "latest"):
    run = resolve_run(stage, run)
    pts = [{"step": e["step"], "ts": e["ts"], "value": e["value"]}
           for e in read_events(stage, run)
           if e["event"] == "metric" and e["name"] == metric]
    return {"stage": stage, "run": run, "metric": metric, "points": pts}


@app.get("/api/skills")
def get_skills():
    """skills/ 治理狀態總表：candidate（自動產物）vs verified（人工核可，可發佈）。"""
    import re
    out = []
    for md in sorted((ROOT / "skills").glob("*/SKILL.md")):
        head = md.read_text(encoding="utf-8").split("\n---", 2)[0]
        get = lambda k: (re.search(rf"{k}:\s*(.+)", head) or [None, ""])[1]
        out.append({"name": md.parent.name,
                    "status": (re.search(r"status:\s*(\w+)", head) or [None, "unknown"])[1],
                    "description": get("description").strip(),
                    "verified_at": (re.search(r"verified_at:\s*(\S+)", head) or [None, ""])[1]})
    return out


@app.get("/api/logs")
def get_logs(stage: str, run: str = "latest", limit: int = 50):
    run = resolve_run(stage, run)
    logs = [{"ts": e["ts"], "message": e["meta"].get("message", "")}
            for e in read_events(stage, run) if e["event"] == "log"]
    return {"stage": stage, "run": run, "logs": logs[-limit:]}
