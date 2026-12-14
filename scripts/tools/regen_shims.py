#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建根目录兼容 shim（scripts/<mod>.py）。

为什么需要两种模式：
- **CLI**：cron / 文档 / 旧命令写的是 `scripts/<mod>.py`，必须照旧能跑 → runpy 转发；
- **import**：测试里 `import cpms_lint` / `from main import map_fields` 也会命中根目录，
  如果 shim 只是个空壳，import 就断了 → 把自己替换成真模块（sys.modules 改写），
  这样 monkeypatch 打的是真模块的全局，行为与分层前一致。

用法：uv run python scripts/tools/regen_shims.py [--dry]
"""
from __future__ import annotations

import argparse
import pathlib
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parents[2]
GROUPS = ("lib", "extract", "audit", "push", "tools")

# 分层后新建的工具脚本：从来没有根目录路径，不需要 shim
SKIP = {"split_skill_sections", "gen_customer_skill", "gen_booktype_skills",
        "new_task_workorder", "reorg_scripts", "regen_shims", "derive_customer_skill_facts",
        "fix_script_headers", "fix_repo_root",
        # 手写 shim（转发到 CQR_Web 包，测试钉住内容），不许被自动模板覆盖
        "erp_viewer"}

TEMPLATE = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""兼容 shim：真实现已移到 `scripts/@@GROUP@@/@@MOD@@.py`。

- CLI（cron / 文档 / 旧命令 `scripts/@@MOD@@.py`）→ 参数原样转发；
- import（`import @@MOD@@` / `from @@MOD@@ import x`）→ 把自己换成真模块（sys.modules 改写），
  行为与分层前一致，monkeypatch 作用在真模块上。
"""
import importlib.util
import pathlib
import runpy
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for _g in @@GROUPS@@:
    _p = str(_HERE / _g)
    if _p not in sys.path:
        sys.path.insert(0, _p)

_TARGET = _HERE / "@@GROUP@@" / "@@MOD@@.py"

if __name__ == "__main__":
    runpy.run_path(str(_TARGET), run_name="__main__")
else:
    _spec = importlib.util.spec_from_file_location(__name__, _TARGET)
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[__name__] = _mod
    _spec.loader.exec_module(_mod)
'''


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    made, skipped = [], []
    for group in GROUPS:
        d = SCRIPTS / group
        if not d.is_dir():
            continue
        for real in sorted(d.glob("*.py")):
            if real.name.startswith("_") or real.stem in SKIP:
                skipped.append(real.name)
                continue
            shim = SCRIPTS / real.name
            body = (TEMPLATE.replace("@@GROUPS@@", repr(GROUPS))
                    .replace("@@GROUP@@", group).replace("@@MOD@@", real.stem))
            if shim.exists() and shim.read_text(encoding="utf-8") == body:
                continue
            made.append(f"{real.name} → {group}/")
            if not args.dry:
                shim.write_text(body, encoding="utf-8")
    print(f"{'[dry] ' if args.dry else ''}重建 {len(made)} 个 shim（跳过 {len(skipped)} 个分层后新建的工具脚本）")
    for m in made[:6]:
        print("  ", m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
