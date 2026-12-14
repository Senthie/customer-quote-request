# CARLSEN（CAR12）询价取件：Elvis DAM 分享链接怎么下

2026-11-24 实测（Biss zum Morgengrauen Deluxe Sonderausgabe）。

## 症状

邮件正文没有规格，只有一句：

```
Hier das Anfrage-Dokument zum Downloaden: https://elvis.carlsen.de/?w=7ArwGogEPd
```

`curl` 那个 URL 只会拿到 302 → `https://elvis.carlsen.de/app/#/s/<key>`，
最后落在一个 **AngularJS SPA**（WoodWing Elvis DAM）的 2.9KB 壳页面上，里面没有任何文档内容。
浏览器又常常起不来（缺 `libnspr4.so`），不要在这上面耗时间。

## 解法：直接打 authkey API（无需登录）

分享码放在**路径前缀**里（`SERVER_URL: ".."` + `withAuthkey()` 拼出来的），
所以 API 形式是 `https://elvis.carlsen.de/authkey/<key>/services/...`。

```bash
K=7ArwGogEPd

# ① 分享信息：subject / 有效期 / allowDownload / 上传目录
curl -sS "https://elvis.carlsen.de/authkey/$K/services/authKey/get?key=$K"

# ② 列文件（q=* 或任意能命中的词）：拿 id / filename / originalUrl / highlightedText
curl -sS -G --data-urlencode "q=*" --data "max=20" \
     "https://elvis.carlsen.de/authkey/$K/services/search"

# ③ 下载原件（originalUrl 里的 /*/ 要原样保留，文件名做 URL 编码）
curl -sSL -o "request_BISS.docx" \
  "https://elvis.carlsen.de/authkey/$K/file/<assetId>/*/request_BISS-slipcase_Golden%20House.docx?_=1"
```

## 踩过的坑

- `https://elvis.carlsen.de/app/services/authKey/get?key=...` → 404（`/app` 前缀不对）
- `https://elvis.carlsen.de/services/authKey/get?key=...` → 200 但
  `{"errorname":"Unauthorized","message":"Not logged in","errorcode":401}` —— 缺 authkey 前缀
- `.../authkey/<key>/authKey/get` → 404；**必须带 `?key=<key>` 查询参数**
- `services/folder/search`、`services/asset/search` 都是 `NoHandlerFoundException`；
  列文件只有一个入口 `services/search?q=`
- `search` 返回的 `hits[].highlightedText` 就是文档正文片段，判断「这份是不是要找的询价单」
  不用先下载（31MB docx 值不值得下，看它一眼就知道）

## 取回来之后

按常规走：`ingest_email.py`（或用 `--subject/--body/--attach` 带上邮件正文）→
`main.py --customer car12` → CPMS → `erp_push.py`。
同项目若 ERP 里已有单（先 `erp_quote_list` 按客户查一遍），**不要新建**，
归档成 `processed/_ref_<日期>_<项目>/` 并写 README 说明映射关系。
