#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scripts 分层重构（第 ⑤ 阶段）：把平铺脚本按职责搬进子目录，根目录留 shim。

- 搬运用 `git mv`（保留历史）
- 每个搬走的文件头部注入 sys.path 引导，使原有扁平 import（import erp_schema 等）继续可用
- 根目录生成同名 shim：`runpy.run_path` 转发，cron / 文档里的旧路径全部照旧
- 只在第一次跑时搬运；重复执行只补 shim（幂等）

用法：
    uv run python scripts/tools/reorg_scripts.py --dry
    uv run python scripts/tools/reorg_scripts.py
    uv run python scripts/tools/reorg_scripts.py --check   # 只校验：旧路径可跑、import 不断
"""
from __future__ import annotations

# ── scripts 分层引导（由 scripts/tools/reorg_scripts.py 注入；勿删）──────────
import pathlib as _pl, sys as _sys
for _g in ("lib", "extract", "audit", "push", "tools"):
    _d = str(_pl.Path(__file__).resolve().parent.parent / _g)
    if _pl.Path(_d).is_dir() and _d not in _sys.path:
        _sys.path.insert(0, _d)
# ────────────────────────────────────────────────────────────────────────
import argparse
import pathlib
import subprocess
import sys

ROOT = pathlib.Path("/home/claw/customer-quote-request")
SCRIPTS = ROOT / "scripts"
GROUPS = ("lib", "extract", "audit", "push", "tools")

GROUPS_MAP: dict[str, list[str]] = {
    # 公共库：被别的脚本 import，最底层
    "lib": ["erp_schema", "erp_bundle", "glossary", "internal_fields", "local_config", "erp_viewer",
            "erp_import_adapter"],
    # 抽取层：把客户文件变成规范键
    "extract": ["ingest_email", "customer_profile", "extract_fields", "input_unit", "multimodal",
                "main", "parse_titel_mengen", "titel_mengen_to_erp", "mail_agent_route"],
    # 审计/校验层
    "audit": ["cpms_lint", "cpms_content_audit", "check_against_erp", "compare_with_erp", "product_type",
              "spec_fields", "question_answers", "backfill_question_answers", "reprint_gate",
              "reprint_crosscheck", "cplb_tree", "product_groups", "paper_weight",
              "fix_cpms_summary_dup", "cpms_todo", "audit_erp_corpus", "build_regression_corpus"],
    # 推送层
    "push": ["erp_push", "erp_mcp_export", "erp_attachment_upload", "quote_attachment",
             "migrate_erp_to_array"],
    # 运维工具
    "tools": ["auto_profile", "calibrate_customer", "derive_customer_defaults", "scan_pending",
              "spacer_calc", "mail_fetch", "round_report_mail"],
}

HEADER = '''# ── scripts 分层引导（由 scripts/tools/reorg_scripts.py 注入；勿删）──────────
import pathlib as _pl, sys as _sys
for _g in ("lib", "extract", "audit", "push", "tools"):
    _d = str(_pl.Path(__file__).resolve().parent.parent / _g)
    if _pl.Path(_d).is_dir() and _d not in _sys.path:
        _sys.path.insert(0, _d)
# ────────────────────────────────────────────────────────────────────────
'''

SHIM = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""兼容 shim：真实现已移到 `scripts/{group}/{mod}.py`。

保留这个文件是为了 **cron / 文档 / 旧命令里的 `scripts/{mod}.py` 路径继续可用**。
直接调用等价，参数原样透传。
"""
import pathlib
import runpy
import sys

_target = pathlib.Path(__file__).resolve().parent / "{group}" / "{mod}.py"
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent / g) for g in {groups!r}]
runpy.run_path(str(_target), run_name="__main__")
'''


def run(*cmd: str) -> tuple[int, str]:
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    if args.check:
        bad = []
        for group, mods in GROUPS_MAP.items():
            for m in mods:
                p = SCRIPTS / f"{m}.py"
                if not p.exists():
                    bad.append(f"缺 shim {p.name}")
                    continue
                rc, out = run(sys.executable, str(p), "--help")
                if rc != 0 and "unrecognized arguments" not in out:
                    bad.append(f"{m}.py --help 失败 rc={rc}: {out.splitlines()[-1][:90]}")
        print("检查结果:", "全部通过" if not bad else "\n".join(bad))
        return 0 if not bad else 1

    moved = 0
    for group, mods in GROUPS_MAP.items():
        d = SCRIPTS / group
        if not args.dry:
            d.mkdir(exist_ok=True)
        for m in mods:
            src = SCRIPTS / f"{m}.py"
            dst = d / f"{m}.py"
            if src.exists() and not src.is_symlink():
                rc, out = run("git", "mv", str(src.relative_to(ROOT)), str(dst.relative_to(ROOT))) if not args.dry \
                    else (0, "dry")
                if rc != 0:
                    print(f"移动失败 {m}: {out}")
                    continue
                moved += 1
                if not args.dry:
                    text = dst.read_text(encoding="utf-8")
                    if "scripts 分层引导" not in text:
                        if text.startswith("#!"):
                            head, _, rest = text.partition("\n")
                            dst.write_text(head + "\n" + HEADER + rest, encoding="utf-8")
                        else:
                            dst.write_text(HEADER + text, encoding="utf-8")
            # 生成/刷新 shim（只有真实现存在才建）
            if (SCRIPTS / group / f"{m}.py").exists() and not args.dry:
                shim = SHIM.format(group=group, mod=m, groups=GROUPS)
                (SCRIPTS / f"{m}.py").write_text(shim, encoding="utf-8")
    print(f"{'[dry] ' if args.dry else ''}搬运 {moved} 个脚本；shim 共 {sum(len(v) for v in GROUPS_MAP.values())} 个")
    return 0


if __name__ == "__main__":
    sys.exit(main())
