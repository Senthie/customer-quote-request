#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""兼容 shim：真实现已移到 `scripts/audit/backfill_question_answers.py`。

- CLI（cron / 文档 / 旧命令 `scripts/backfill_question_answers.py`）→ 参数原样转发；
- import（`import backfill_question_answers` / `from backfill_question_answers import x`）→ 把自己换成真模块（sys.modules 改写），
  行为与分层前一致，monkeypatch 作用在真模块上。
"""
import importlib.util
import pathlib
import runpy
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for _g in ('lib', 'extract', 'audit', 'push', 'tools'):
    _p = str(_HERE / _g)
    if _p not in sys.path:
        sys.path.insert(0, _p)

_TARGET = _HERE / "audit" / "backfill_question_answers.py"

if __name__ == "__main__":
    runpy.run_path(str(_TARGET), run_name="__main__")
else:
    _spec = importlib.util.spec_from_file_location(__name__, _TARGET)
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[__name__] = _mod
    _spec.loader.exec_module(_mod)
