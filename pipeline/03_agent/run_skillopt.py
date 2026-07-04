"""Stage 3 — SkillOpt skill 訓練包裝器。

呼叫 microsoft/SkillOpt（pip install skillopt）優化 skill 文件，
把每輪 validation 分數轉寫進 Tracker，最後把 best_skill.md 收進 skills/<name>/。

SkillOpt 的訓練迴圈：rollout → reflect → select/apply edits → validation gate。
自定任務要在 skillopt/envs/<name>/ 放 dataloader.py + rollout.py + initial.md，
參考官方 SearchQA 範本與內建 envs/_template：https://github.com/microsoft/SkillOpt

真實 CLI（pip 版 0.2.0）：skillopt-train / skillopt-eval / skillopt-sleep
    skillopt-train --config configs/local_llamacpp.yaml --env searchqa --out_root <dir>
best skill 會寫到 <out_root>/best_skill.md。

用法：
    .venv/bin/python pipeline/03_agent/run_skillopt.py --skill-name my-skill --dry-run
（--dry-run 會模擬幾輪優化並產出示範 best_skill.md，方便先驗證管線與儀錶板。）
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.tracker import Tracker  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SKILLS_DIR = ROOT / "skills"


def dry_run_optimize(workdir: Path, tr: Tracker) -> Path:
    """模擬 SkillOpt 的 rollout/reflect/edit/validate 迴圈，產生示範數據。"""
    import random
    rng = random.Random(0)
    best, score = "# Skill (seed)\n\n- step 1: think\n", 0.42
    tr.metric("val_score", score, step=0)
    for it in range(1, 6):
        cand = score + rng.uniform(-0.05, 0.12)  # 候選編輯的驗證分數
        accepted = cand > score                   # validation gate：嚴格變好才收
        tr.metric("candidate_score", cand, step=it)
        if accepted:
            score = cand
            best += f"- refined rule {it}\n"
        tr.metric("val_score", score, step=it, accepted=accepted)
        time.sleep(0.05)
    out = workdir / "best_skill.md"
    out.write_text(best, encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill-name", required=True, help="skills/ 下的目標資料夾名")
    ap.add_argument("--env", default="searchqa",
                    help="SkillOpt env：searchqa/alfworld/docvqa/officeqa/"
                         "spreadsheetbench/livemathematicianbench 或自定")
    ap.add_argument("--config", default=str(Path(__file__).parent / "configs" / "local_llamacpp.yaml"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skillopt-args", default="", help="額外透傳給 skillopt-train 的參數")
    args = ap.parse_args()

    workdir = ROOT / "pipeline" / "03_agent" / "work" / args.skill_name
    workdir.mkdir(parents=True, exist_ok=True)

    with Tracker("agent", meta={"skill": args.skill_name, "env": args.env,
                                "config": args.config, "dry_run": args.dry_run}) as tr:
        if args.dry_run:
            best = dry_run_optimize(workdir, tr)
        else:
            cmd = [str(ROOT / ".venv" / "bin" / "skillopt-train"),
                   "--config", args.config, "--env", args.env,
                   "--out_root", str(workdir), *args.skillopt_args.split()]
            tr.log("exec: " + " ".join(cmd))
            subprocess.run(cmd, check=True)
            best = workdir / "best_skill.md"
            if not best.exists():
                raise FileNotFoundError(f"skillopt 未產出 {best}，檢查 --out_root 與版本")

        # 收進 skills/<name>/，符合 agentskills.io 佈局，供 stage 4 用 gh skill publish
        dst_dir = SKILLS_DIR / args.skill_name
        dst_dir.mkdir(parents=True, exist_ok=True)
        skill_md = dst_dir / "SKILL.md"
        body = best.read_text(encoding="utf-8")
        # 治理鐵律（Allen-Dictionary 思想）：自動產物一律 candidate，
        # 人工審核後用 publish.py --promote 升 verified 才能發佈。
        skill_md.write_text(
            f"---\nname: {args.skill_name}\n"
            f"description: SkillOpt-trained skill ({args.env})\n"
            f"metadata:\n  status: candidate\n---\n\n"
            + body, encoding="utf-8")
        shutil.copy2(best, dst_dir / "best_skill.md")
        tr.artifact("skill", skill_md, env=args.env)
        print(f"done: {skill_md}")


if __name__ == "__main__":
    main()
