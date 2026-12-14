# 常见操作命令速查

> **来源**：`SKILL.md`（2026-11-25 结构重构时原样搬出，内容未改）。改这里不会影响总纲，但别在两处重复维护。

## 8. 常见操作

```bash
cd /home/claw/customer-quote-request

# 处理（自动识别客户）
uv run ./scripts/main.py "customer-files/pending/QUOTE.xlsx"

# 指定客户（识别不准时）
uv run ./scripts/main.py "customer-files/pending/QUOTE.xlsx" --customer igl

# 只看抽取结果（不产出 ERP JSON，调试用）
uv run ./scripts/extract_fields.py "customer-files/pending/QUOTE.xlsx" --customer igl
uv run ./scripts/extract_fields.py "customer-files/pending/QUOTE.xlsx" --json

# 档案管理 / 客户偏好表
uv run ./scripts/customer_profile.py --list
uv run ./scripts/customer_profile.py --validate
uv run ./scripts/customer_profile.py --prefs            # 客户偏好表（全部客户）
uv run ./scripts/customer_profile.py --prefs ngv        # 单看某客户

# 与权威 ERP 导出逐字段对照（改口径后必跑）
uv run ./scripts/compare_with_erp.py --customer ngv \
    --samples-dir customer-files/samples/ngv --accepted customers/ngv.erp_diff.json \
    --map CU26061701=Colouring
uv run ./scripts/customer_profile.py --detect "customer-files/pending/QUOTE.xlsx"

# 新客户校准
uv run ./scripts/calibrate_customer.py --customer ngv --file <样本> --layout

# 看产物（自动扫描 customer-files/processed，浏览器里看）
uv run python -m CQR_Web                           # 起服务 + 自动开浏览器
uv run python -m CQR_Web --no-open --port 9000     # 远程/无头
uv run ./scripts/erp_viewer.py --no-open            # 等价（那个文件只是转发壳）

# 邮件投递
uv run ./scripts/ingest_email.py --eml mail.eml

# CPMS 写法（agent 写完必须跑）
uv run ./scripts/cpms_lint.py <ERP.json>            # 退出码 = error 数，必须 0
uv run ./scripts/cpms_lint.py <ERP.json> --fix      # 机械规范化（CR/单位/冒号/同义词）
uv run ./scripts/cpms_lint.py --vocab               # 骨架 + 闭集词表

# 单点查询
uv run ./scripts/cplb_tree.py --node 23.01          # 产品类别树：单个节点
uv run ./scripts/cplb_tree.py --search 揭页          # 按中文/英文/行话搜类别
uv run ./scripts/cplb_tree.py --suggest "hardcover board book"
uv run ./scripts/main.py --lookup thickness --pg 书纸 --faw 90   # 0.11（表里无 90g，就近取 100g）
uv run ./scripts/main.py --lookup category --value Paperback      # CPLB: 无线胶装书, ZLBM: 23.01
uv run ./scripts/main.py --lookup date --value May-27             # 2027-05-01

# 调试抽取（任意 xlsx/csv/txt/pdf/docx —— 取代已删的 pdf2json/docx2json/txt2json）
uv run ./scripts/extract_fields.py <客户文件> -c auto --json

# 测试
uv run pytest
uv run pytest tests/test_pipeline.py -v
```

可用纸张类型（厚度表）：
`书纸` / `光粉纸` / `单粉` / `哑粉` / `坑纸` / `灰板` / `牛油纸` / `粉灰` / `贴纸` /
`紫罗兰高压双铜` / `紫罗兰高压复合`。

---
