"""Stage 2 — LLM 評測。

打本機 ~/llm 平台的 OpenAI 相容端點（llama.cpp / llama-swap），
對一組 prompt 做小型評測，把延遲、吞吐、正確率記進 Tracker。

用法：
    .venv/bin/python pipeline/02_llm/eval_llm.py --base-url http://localhost:8080/v1 --model <name>
沒有服務在跑時會以 --dry-run 模式產生示範數據，讓儀錶板先有東西看。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.tracker import Tracker  # noqa: E402

# 極小的 sanity 評測集：(prompt, 答案必須包含的子字串)
EVAL_SET = [
    ("1+1=? 只回數字", "2"),
    ("台灣最高的山是哪座？只回山名", "玉山"),
    ("What is the capital of France? Answer with one word.", "Paris"),
    ("列出質數 2,3,5 的下一個質數，只回數字", "7"),
]


def chat(base_url: str, model: str, prompt: str, timeout: float = 60.0):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0, "max_tokens": 64,
    }).encode()
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions", data=body,
        headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read())
    dt = time.time() - t0
    text = data["choices"][0]["message"]["content"]
    ntok = data.get("usage", {}).get("completion_tokens") or max(1, len(text) // 3)
    return text, dt, ntok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://localhost:8080/v1")
    ap.add_argument("--model", default="default")
    ap.add_argument("--dry-run", action="store_true", help="不打端點，產生示範數據")
    ap.add_argument("--gate", type=float, default=None,
                    help="品質門（MISA golden set 思想）：eval_acc 低於此值即 exit 1，"
                         "擋住下游發佈；寧缺勿濫。")
    args = ap.parse_args()

    with Tracker("llm", meta={"base_url": args.base_url, "model": args.model,
                              "dry_run": args.dry_run}) as tr:
        correct = 0
        for i, (prompt, expect) in enumerate(EVAL_SET):
            if args.dry_run:
                text, dt, ntok = expect, 0.4 + 0.1 * i, 8
            else:
                try:
                    text, dt, ntok = chat(args.base_url, args.model, prompt)
                except Exception as e:
                    tr.log(f"request failed: {e}", prompt=prompt)
                    continue
            ok = expect.lower() in text.lower()
            correct += ok
            tr.metric("latency_s", dt, step=i, prompt=prompt[:40])
            tr.metric("tok_per_s", ntok / max(dt, 1e-6), step=i)
            tr.log(f"[{'O' if ok else 'X'}] {prompt[:30]} -> {text[:60]}")
        acc = correct / len(EVAL_SET)
        tr.metric("eval_acc", acc)
        if args.gate is not None:
            passed = acc >= args.gate
            tr.metric("gate_passed", float(passed), threshold=args.gate)
            if not passed:
                print(f"GATE FAIL: acc={acc:.2f} < {args.gate}, run={tr.run_id}")
                sys.exit(1)
        print(f"done: acc={acc:.2f}, run={tr.run_id}")


if __name__ == "__main__":
    main()
