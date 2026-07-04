"""Stage 4 — 產品化：治理門 + `gh skill publish` 發佈。

治理鐵律（源自 Allen-Dictionary）：
- 自動產物（SkillOpt 煉出的 skill）一律 `status: candidate`。
- 只有人工審核後 `--promote` 升成 `status: verified` 的 skill 才能 publish。
- 人類擁有最終發佈權；寧缺勿濫——門檻不過就不出貨。

gh skill（GitHub CLI >= 2.90，preview）：
    gh skill search / install / preview / publish / update / list

用法：
    publish.py --skill my-skill --check-only          # 只驗佈局與狀態
    publish.py --skill my-skill --promote             # 人工審核完，candidate → verified
    publish.py --skill my-skill --repo <owner>/<repo> # 發佈（需 verified）
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.tracker import Tracker  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def read_status(md: Path) -> str:
    head = md.read_text(encoding="utf-8").split("\n---", 2)[0]
    m = re.search(r"status:\s*(\w+)", head)
    return m.group(1) if m else "unknown"


def validate_layout(skill_dir: Path) -> list[str]:
    problems = []
    md = skill_dir / "SKILL.md"
    if not md.exists():
        problems.append(f"missing {md}")
        return problems
    head = md.read_text(encoding="utf-8").split("\n---", 2)[0]
    for key in ("name:", "description:"):
        if key not in head:
            problems.append(f"SKILL.md frontmatter missing `{key.rstrip(':')}`")
    return problems


def promote(md: Path) -> None:
    text = md.read_text(encoding="utf-8")
    if "status: verified" in text:
        print("已是 verified，不動。")
        return
    new = text.replace("status: candidate",
                       f"status: verified\n  verified_at: {time.strftime('%Y-%m-%d')}", 1)
    if new == text:
        raise SystemExit("找不到 `status: candidate`，手動確認 frontmatter。")
    md.write_text(new, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True)
    ap.add_argument("--repo", help="owner/repo；省略則只做本地驗證")
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--promote", action="store_true",
                    help="人工審核通過，candidate → verified（人類拍板的動作）")
    args = ap.parse_args()

    skill_dir = ROOT / "skills" / args.skill
    md = skill_dir / "SKILL.md"
    with Tracker("product", meta={"skill": args.skill, "repo": args.repo,
                                  "check_only": args.check_only,
                                  "promote": args.promote}) as tr:
        problems = validate_layout(skill_dir)
        tr.metric("layout_problems", len(problems))
        for p in problems:
            tr.log(f"layout: {p}")
        if problems:
            print("驗證失敗：\n  " + "\n  ".join(problems))
            sys.exit(1)

        if args.promote:
            promote(md)
            tr.log(f"promoted to verified: {args.skill}")
            print(f"verified: {md}")
            return

        status = read_status(md)
        tr.log(f"status={status}")
        if args.check_only or not args.repo:
            print(f"layout OK: {skill_dir} (status={status})")
            return

        # 治理門：candidate 不出貨
        if status != "verified":
            tr.log(f"blocked: status={status}, need verified")
            print(f"拒絕發佈：{args.skill} 是 `{status}`。"
                  f"先人工審核，再 `publish.py --skill {args.skill} --promote`。")
            sys.exit(2)

        cmd = ["gh", "skill", "publish", str(skill_dir), "--repo", args.repo]
        tr.log("exec: " + " ".join(cmd))
        r = subprocess.run(cmd, capture_output=True, text=True)
        tr.metric("publish_exit", r.returncode)
        tr.log(r.stdout[-2000:] or r.stderr[-2000:])
        if r.returncode != 0:
            print(r.stderr, file=sys.stderr)
            sys.exit(r.returncode)
        print(f"published {args.skill} -> {args.repo}")


if __name__ == "__main__":
    main()
