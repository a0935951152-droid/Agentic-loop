"""Loop 引擎 — loop engineering 的落地。

概念（觸發器 + 可驗證目標 + 護欄）：
- **trigger**：手動 `agent loop <spec>`（要排程就掛 cron，spec 不用改）。
- **goal**：可驗證目標。從 runs/<stage>/ 最新 run 讀指定 metric 與門檻比較——
  **自動驗證，不信 agent 自評**（與 SkillOpt validation gate、治理門同一精神）。
- **guards**（全部硬性，缺一不可跑）：
    max_iters           硬迭代上限
    max_minutes         時間預算
    patience            無進展偵測：連續 N 輪 goal 值無改善即停（防 goal drift / 空轉）
    max_step_failures   斷路器：step 連續失敗 N 次即停

loop 規格是 YAML（loops/*.yaml），一條 loop = 一個可驗證目標 + 一個 step 指令：

    goal: {stage: agent, metric: val_score, op: ">=", target: 0.6}
    step: [".venv/bin/python", "pipeline/03_agent/run_skillopt.py", ...]
    guards: {max_iters: 5, max_minutes: 10, patience: 3, max_step_failures: 2}

每輪迭代寫進 Tracker("loop")，儀錶板即時可看；結束時記 stop_reason
（goal / max_iters / budget / no_progress / circuit_breaker）。
goal 達成 exit 0，否則 exit 1——可再被外層 CI/cron 串接。

用法：
    .venv/bin/python pipeline/05_loop/loop_runner.py --spec loops/skill-quality.yaml
"""
from __future__ import annotations

import argparse
import json
import operator
import subprocess
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.tracker import RUNS_DIR, Tracker  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OPS = {">=": operator.ge, ">": operator.gt, "<=": operator.le, "<": operator.lt}


def latest_metric(stage: str, metric: str) -> float | None:
    """讀該 stage 最新 run 的指定 metric 最後一筆值。"""
    files = sorted((RUNS_DIR / stage).glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    if not files:
        return None
    value = None
    for line in files[-1].read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if e["event"] == "metric" and e["name"] == metric:
            value = e["value"]
    return value


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True, help="loops/*.yaml 迴圈規格")
    args = ap.parse_args()

    spec = yaml.safe_load(Path(args.spec).read_text(encoding="utf-8"))
    goal, guards, step = spec["goal"], spec["guards"], spec["step"]
    op = OPS[goal.get("op", ">=")]
    maximize = goal.get("op", ">=") in (">=", ">")
    for g in ("max_iters", "max_minutes", "patience", "max_step_failures"):
        assert g in guards, f"guards 缺 `{g}`——護欄不齊不准跑（天條 8）"

    t0 = time.time()
    best, stall, failures, stop_reason = None, 0, 0, "max_iters"

    with Tracker("loop", meta={"spec": spec.get("name", args.spec), "goal": goal,
                               "guards": guards}) as tr:
        for it in range(1, guards["max_iters"] + 1):
            if (time.time() - t0) / 60 > guards["max_minutes"]:
                stop_reason = "budget"
                break

            tr.log(f"iter {it}: exec {' '.join(map(str, step))}")
            r = subprocess.run([str(s) for s in step], cwd=ROOT)
            if r.returncode != 0:
                failures += 1
                tr.log(f"iter {it}: step failed (exit {r.returncode}), "
                       f"failures={failures}")
                if failures >= guards["max_step_failures"]:
                    stop_reason = "circuit_breaker"
                    break
                continue
            failures = 0

            value = latest_metric(goal["stage"], goal["metric"])
            if value is None:
                tr.log(f"iter {it}: no metric `{goal['metric']}` in runs/{goal['stage']}/")
                continue
            tr.metric("goal_value", value, step=it,
                      target=goal["target"], op=goal.get("op", ">="))

            if op(value, goal["target"]):
                stop_reason = "goal"
                tr.log(f"iter {it}: GOAL MET  {value} {goal.get('op', '>=')} {goal['target']}")
                break

            improved = best is None or (value > best if maximize else value < best)
            best = value if improved else best
            stall = 0 if improved else stall + 1
            tr.log(f"iter {it}: value={value} best={best} stall={stall}")
            if stall >= guards["patience"]:
                stop_reason = "no_progress"
                break

        tr.metric("iterations", it)
        tr.metric("goal_met", float(stop_reason == "goal"))
        tr.log(f"stop: {stop_reason} after {it} iters, {round(time.time() - t0, 1)}s")

    print(f"loop done: stop={stop_reason}, iters={it}")
    sys.exit(0 if stop_reason == "goal" else 1)


if __name__ == "__main__":
    main()
