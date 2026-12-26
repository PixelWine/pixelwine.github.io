# pixelwine.github.io

根目录 `index.html` 是英文项目索引页（默认主页）；中文版在 [`zh/index.html`](zh/index.html)，两页右上角可互相切换。原来的 Hexo 博客整站搬到了 [`blog/`](blog/)。

- 博客访问：https://pixelwine.github.io/blog/
- 旧地址（`/2022/xxx/`、`/archives/`、`/about/` 等）保留跳转页，转到对应的 `/blog/...`。
- `keys/`、`Encrypt-File-Keys/` 在根目录留了副本，老链接继续可用。
- 博客是 Hexo 生成物，重新生成时把 `root` 设为 `/blog/`，再覆盖 `blog/` 目录。

## 改索引页：只编辑 `site-config.json`

两套语言页面都由 `site-config.json` 生成，**不要直接改 `index.html` / `zh/index.html`**（重新生成会被覆盖）。

### 一两个简单开关

打开 `site-config.json` 顶部 `switches`，把 `true` 改成 `false` 即可（中英文两页同时生效）：

| 开关 | 作用 |
|---|---|
| `show_review` | 显示 / 隐藏三张复习站卡片（细胞生物学、CS10002、深度学习） |
| `show_archive` | 显示 / 隐藏「归档 / Archive」整节 |
| `show_blog` | 显示 / 隐藏顶部「博客 / Blog」链接 |

例如只想展示复习站，把 `show_archive` 和 `show_blog` 设为 `false`，`show_review` 保持 `true`。

### 改卡片内容 / 增删卡片

`cards` 分 `active`（在用）和 `archive`（归档）两组。每张卡片长这样：

```json
{
  "id": "cbio-review",
  "href": "/cbio-review/",
  "tags": ["review"],
  "en": { "name": "Cell Biology · Interactive Review", "desc": "...", "chip": "Web app", "path": "/cbio-review/" },
  "zh": { "name": "细胞生物学导论 · 互动复习", "desc": "...", "chip": "网页", "path": "/cbio-review/" }
}
```

- 改文字：直接改 `en.*`（英文页）与 `zh.*`（中文页），`chip` 是标签、`path` 是右侧灰色小字。
- 隐藏单张卡片：加 `"hidden": true`；彻底删除：把整块删掉。
- 新增卡片：复制一块，改 `id`、`href`、`en`、`zh`；放到 `active` 或 `archive`；若属于复习站可加 `"tags": ["review"]` 让它受 `show_review` 开关控制。

### 生成与发布

```powershell
# 只生成，不发布（先本地看效果）
python tools\build_index.py

# 校验配置是否合法
python tools\build_index.py --check

# 一键：校验 → 生成 → 提交 → 推送，1–2 分钟后线上生效
powershell -ExecutionPolicy Bypass -File tools\publish_index.ps1
```

`tools\publish_index.ps1` 会自动读取本机保存的 GitHub 凭据并推送到 `master`，不会打印 token。
