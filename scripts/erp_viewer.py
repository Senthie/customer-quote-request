#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""兼容 shim：ERP 查看器已搬进 `CQR_Web` 包（1.0.26）。

老命令 `uv run ./scripts/erp_viewer.py --lan` 继续可用；
实现只有一份，在 `CQR_Web/app.py`（本文件不许再长逻辑，测试会钉住这一点）。
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from CQR_Web.app import main  # noqa: E402

if __name__ == "__main__":
    main()
