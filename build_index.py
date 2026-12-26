#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
build_index.py — 从 site-config.json 生成中英文索引页

用法：
  python build_index.py            # 生成 index.html 与 zh/index.html
  python build_index.py --check    # 只校验配置，不写文件

配置里的开关（site-config.json → switches）：
  show_review   : true/false  显示三张复习站卡片（cbio / cs10002 / aib）
  show_archive  : true/false  显示「归档 / Archive」整节
  show_blog     : true/false  显示顶部「博客 / Blog」链接

改卡片：编辑 cards 数组，中英文分别改 en.name / en.desc / en.chip / en.path
与 zh.name / zh.desc / zh.chip / zh.path。
要隐藏单张卡片，可给该卡片加 "hidden": true，或在配置里直接删掉它。
要新增卡片，复制一张卡片改 id / href / en / zh 即可。
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "site-config.json")

STYLE = """\
:root {
  --bg: #f5f6fa;
  --card: #ffffff;
  --ink: #1b2030;
  --ink-2: #4a5468;
  --muted: #77809a;
  --line: rgba(20, 30, 60, .1);
  --brand: #4b54e6;
  --chip: rgba(75, 84, 230, .1);
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #14161d;
    --card: #1c1f28;
    --ink: #e8eaf2;
    --ink-2: #b7bdcd;
    --muted: #838ba1;
    --line: rgba(255, 255, 255, .1);
    --brand: #8f96ff;
    --chip: rgba(143, 150, 255, .14);
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  padding: 40px 20px 64px;
  background: var(--bg);
  color: var(--ink);
  font: 15px/1.6 -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
}
.wrap { max-width: 900px; margin: 0 auto; }
header { margin-bottom: 36px; }
.bar { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
h1 { font-size: 26px; margin: 0 0 8px; letter-spacing: .5px; }
.lead { color: var(--ink-2); margin: 0; }
.links { margin-top: 14px; display: flex; flex-wrap: wrap; gap: 14px; }
.links a { color: var(--brand); text-decoration: none; }
.links a:hover { text-decoration: underline; }
.lang { display: inline-flex; gap: 6px; margin-top: 4px; }
.lang a {
  font-size: 13px; padding: 4px 10px; border-radius: 999px; border: 1px solid var(--line);
  color: var(--ink-2); text-decoration: none;
}
.lang a.on { background: var(--chip); color: var(--brand); border-color: transparent; font-weight: 600; }
h2 {
  font-size: 14px; font-weight: 600; text-transform: uppercase; letter-spacing: .12em;
  color: var(--muted); margin: 34px 0 14px; padding-bottom: 8px; border-bottom: 1px solid var(--line);
}
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 14px; }
.card {
  display: block; padding: 16px 18px; border: 1px solid var(--line); border-radius: 12px;
  background: var(--card); color: inherit; text-decoration: none;
  transition: transform .15s ease, border-color .15s ease;
}
a.card:hover { transform: translateY(-2px); border-color: var(--brand); }
.card .name { font-weight: 600; }
.card .desc { margin-top: 6px; color: var(--ink-2); font-size: 14px; }
.card .meta { margin-top: 12px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.chip { font-size: 12px; padding: 2px 8px; border-radius: 999px; background: var(--chip); color: var(--brand); }
.path { font-size: 12px; color: var(--muted); }
footer { margin-top: 48px; padding-top: 16px; border-top: 1px solid var(--line); color: var(--muted); font-size: 13px; }
footer a { color: var(--brand); text-decoration: none; }
/* 本页由 site-config.json + build_index.py 自动生成，请勿直接编辑生成的 HTML。 */"""

META = {
    "en": {
        "lang": "en",
        "title": "PixelWine · Projects &amp; Tools",
        "desc": "PixelWine's projects and online tools: interactive review sites, iCourse subscriber, FduNav, scripts and experiments.",
        "lang_label": "Language",
        "footer": '© PixelWine · Site source on <a href="https://github.com/PixelWine/pixelwine.github.io">pixelwine.github.io</a>',
    },
    "zh": {
        "lang": "zh-CN",
        "title": "PixelWine · 项目索引",
        "desc": "PixelWine 的项目与站点索引：细胞生物学复习、深度学习复习、Python 复习、iCourse 订阅、校园助手等。",
        "lang_label": "语言",
        "footer": '© PixelWine · 站点源码在 <a href="https://github.com/PixelWine/pixelwine.github.io">pixelwine.github.io</a>',
    },
}


def esc(s):
    return (
        str(s if s is not None else "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def validate(cfg):
    sw = cfg.get("switches", {})
    for k in ("show_review", "show_archive", "show_blog"):
        if not isinstance(sw.get(k), bool):
            raise ValueError(f"switches.{k} must be true/false")
    cards = cfg.get("cards", {})
    for group in ("active", "archive"):
        if not isinstance(cards.get(group), list):
            raise ValueError(f"cards.{group} must be a list")
        for c in cards[group]:
            for key in ("id", "href", "en", "zh"):
                if key not in c:
                    raise ValueError(f"card missing {key}: {c.get('id') or c}")
            for lang in ("en", "zh"):
                for key in ("name", "desc", "chip"):
                    if not str(c[lang].get(key, "")).strip():
                        raise ValueError(f"card {c['id']} {lang}.{key} is empty (or missing)")
    for lang in ("en", "zh"):
        h = cfg.get("header", {}).get(lang, {})
        if not h.get("title") or not h.get("lead"):
            raise ValueError(f"header.{lang} missing title/lead")
        if not isinstance(h.get("links"), list):
            raise ValueError(f"header.{lang}.links must be a list")


def visible(cfg, card):
    if card.get("hidden"):
        return False
    sw = cfg["switches"]
    tags = card.get("tags") or []
    if "review" in tags and not sw["show_review"]:
        return False
    return True


def render(lang, cfg):
    m = META[lang]
    h = cfg["header"][lang]
    sec = cfg["sections"][lang]
    sw = cfg["switches"]

    parts = [
        "<!DOCTYPE html>",
        f'<html lang="{m["lang"]}">',
        "<head>",
        '<meta charset="utf-8" />',
        '<meta name="viewport" content="width=device-width, initial-scale=1" />',
        '<meta name="color-scheme" content="light dark" />',
        f"<title>{m['title']}</title>",
        f'<meta name="description" content="{esc(m["desc"])}" />',
        "<style>",
        STYLE,
        "</style>",
        "</head>",
        "<body>",
        '<div class="wrap">',
        "",
        "<header>",
        '  <div class="bar">',
        "    <div>",
        f"      <h1>{esc(h['title'])}</h1>",
        f'      <p class="lead">{esc(h["lead"])}</p>',
        "    </div>",
        f'    <nav class="lang" aria-label="{m["lang_label"]}">',
    ]
    if lang == "en":
        parts += [
            '      <a class="on" href="/" aria-current="page">EN</a>',
            '      <a href="/zh/">中文</a>',
        ]
    else:
        parts += [
            '      <a href="/">EN</a>',
            '      <a class="on" href="/zh/" aria-current="page">中文</a>',
        ]
    parts += [
        "    </nav>",
        "  </div>",
        '  <div class="links">',
    ]
    for link in h["links"]:
        if link.get("href") == "/blog/" and not sw["show_blog"]:
            continue
        parts.append(f'    <a href="{esc(link["href"])}">{esc(link["text"])}</a>')
    parts += [
        "  </div>",
        "</header>",
        "",
    ]

    def section(group, title):
        cards = [c for c in cfg["cards"][group] if visible(cfg, c)]
        if not cards:
            return []
        out = [f"<h2>{esc(title)}</h2>", '<div class="grid">', ""]
        for c in cards:
            t = c[lang]
            out += [
                f'  <a class="card" href="{esc(c["href"])}">',
                f'    <div class="name">{esc(t["name"])}</div>',
                f'    <div class="desc">{esc(t["desc"])}</div>',
                '    <div class="meta">',
                f'      <span class="chip">{esc(t["chip"])}</span>',
            ]
            if t.get("path"):
                out.append(f'      <span class="path">{esc(t["path"])}</span>')
            out += ["    </div>", "  </a>", ""]
        out += ["</div>", ""]
        return out

    parts += section("active", sec["active"])
    if sw["show_archive"]:
        parts += section("archive", sec["archive"])
    parts += [
        "<footer>",
        f"  {m['footer']}",
        "</footer>",
        "",
        "</div>",
        "</body>",
        "</html>",
        "",
    ]
    return "\n".join(parts)


def main():
    if not os.path.exists(CONFIG):
        raise SystemExit(f"missing {CONFIG}")
    with io.open(CONFIG, encoding="utf-8") as fp:
        cfg = json.load(fp)
    validate(cfg)
    print("config OK: switches=%s, active=%d, archive=%d" %
          (cfg["switches"], len(cfg["cards"]["active"]), len(cfg["cards"]["archive"])))
    if "--check" in sys.argv:
        return
    targets = {
        "en": os.path.join(HERE, "index.html"),
        "zh": os.path.join(HERE, "zh", "index.html"),
    }
    for lang, path in targets.items():
        text = render(lang, cfg)
        with io.open(path, "w", encoding="utf-8", newline="\n") as fp:
            fp.write(text)
        print(f"wrote {path} ({len(text.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
