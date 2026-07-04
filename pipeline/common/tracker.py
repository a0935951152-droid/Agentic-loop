"""統一的 run 追蹤器：四段管線（ml / llm / agent / product）都用同一份 JSONL 事件格式。

每個 run 寫一個檔：runs/<stage>/<run_id>.jsonl
事件格式（一行一個 JSON）：
    {"ts": <epoch>, "run_id": str, "stage": str, "event": "start|metric|artifact|log|end",
     "name": str|None, "value": float|None, "step": int|None, "meta": dict}

儀錶板只讀這些檔案，不依賴任何資料庫——換掉任何一段管線都不影響其他段。
"""
from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

RUNS_DIR = Path(os.environ.get("AGENT_RUNS_DIR", Path(__file__).resolve().parents[2] / "runs"))


class Tracker:
    def __init__(self, stage: str, run_id: str | None = None, meta: dict | None = None):
        # 2026-07-05 加 "loop"（loop engineering 引擎；見 reviews/loop-engineering_*.md）
        assert stage in {"ml", "llm", "agent", "product", "loop"}, f"unknown stage: {stage}"
        self.stage = stage
        self.run_id = run_id or f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
        self.path = RUNS_DIR / stage / f"{self.run_id}.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._emit("start", meta=meta or {})

    def _emit(self, event: str, name: str | None = None, value=None,
              step: int | None = None, meta: dict | None = None):
        rec = {"ts": round(time.time(), 3), "run_id": self.run_id, "stage": self.stage,
               "event": event, "name": name, "value": value, "step": step,
               "meta": meta or {}}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def metric(self, name: str, value: float, step: int | None = None, **meta):
        self._emit("metric", name=name, value=float(value), step=step, meta=meta)

    def artifact(self, name: str, path: str, **meta):
        self._emit("artifact", name=name, value=None, meta={"path": str(path), **meta})

    def log(self, message: str, **meta):
        self._emit("log", name="message", meta={"message": message, **meta})

    def end(self, status: str = "ok", **meta):
        self._emit("end", name="status", meta={"status": status, **meta})

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.end("error" if exc_type else "ok",
                 **({"error": repr(exc)} if exc_type else {}))
        return False
