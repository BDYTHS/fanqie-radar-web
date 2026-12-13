#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
番茄公开榜单采集器（自建版，替代 fanqie-radar 命令行）。

为什么要自建：
    上游 fanqie-radar 用正则 `window.__INITIAL_STATE__\\s*=\\s*(\\{.*?\\})\\s*;?\\s*</script>`
    抓页面内嵌 JSON，而番茄「男频新书榜」的 JSON 里含 JS 字面量 `undefined`
    （例如 "pos_category_id":undefined），json.loads 直接抛错，整个榜被跳过。
    本脚本改用「花括号配对 + undefined→null」解析，四个榜都能抓到。

用法（仓库根目录）：
    python scripts/scrape_fanqie.py --data data --limit 20 --sleep 1
    python scripts/scrape_fanqie.py --gender male --rank new      # 只抓一个
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

CN_TZ = timezone(timedelta(hours=8))

CONFIGS = [
    {"gender": 1, "type": 1, "name": "男频新书榜", "prefix": "male_new", "entry": "1141"},
    {"gender": 1, "type": 2, "name": "男频阅读榜", "prefix": "male_read", "entry": "1141"},
    {"gender": 0, "type": 1, "name": "女频新书榜", "prefix": "female_new", "entry": "1139"},
    {"gender": 0, "type": 2, "name": "女频阅读榜", "prefix": "female_read", "entry": "1139"},
]

UA_POOL = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
]

# 番茄用私有区字符做字体混淆，这里复用上游的映射表（装不上就原样返回）
try:  # pragma: no cover
    from fanqie_index.scraper import decode_text  # type: ignore
except Exception:  # noqa: BLE001
    def decode_text(text: str) -> str:  # type: ignore
        return text or ""


def log(msg: str) -> None:
    print(msg, flush=True)


def fetch(url: str, retries: int = 3) -> str:
    last = ""
    for i in range(retries):
        req = urllib.request.Request(url, headers={
            "User-Agent": random.choice(UA_POOL),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://fanqienovel.com/rank",
        })
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except Exception as e:  # noqa: BLE001
            last = str(e)
            time.sleep(1.5 * (i + 1))
    log(f"    ! 请求失败 {url}（{last}）")
    return ""


def raw_state(html: str) -> str:
    """截出 window.__INITIAL_STATE__ 的 JSON 文本（按花括号配对，忽略字符串内的括号）。"""
    i = html.find("window.__INITIAL_STATE__")
    if i < 0:
        return ""
    j = html.find("{", i)
    if j < 0:
        return ""
    depth, in_str, esc = 0, False, False
    for k in range(j, len(html)):
        ch = html[k]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return html[j:k + 1]
    return ""


def parse_state(html: str) -> dict:
    s = raw_state(html)
    if not s:
        return {}
    # JS 的 undefined 不是合法 JSON，番茄某些榜会带出来
    s = re.sub(r"(?<=[:\[,])\s*undefined\s*(?=[,}\]])", "null", s)
    s = re.sub(r"([{,]\s*)([A-Za-z_$][\w$]*)\s*:", r'\1"\2":', s)
    try:
        return json.loads(s)
    except Exception:  # noqa: BLE001
        return {}


def categories_of(html: str, gender: int, rtype: int) -> list[dict]:
    """从页面链接里取分类（比 JSON 里的结构稳，分类名就是链接文字）。"""
    seen, out = set(), []
    for m in re.finditer(rf'href="/rank/{gender}_{rtype}_(\d+)"[^>]*>\s*([^<]{{1,12}})\s*<', html):
        cid, name = m.group(1), m.group(2).strip()
        if not name or cid in seen:
            continue
        seen.add(cid)
        out.append({"id": cid, "name": name})
    return out


def normalize(b: dict, category: str) -> dict:
    def get(*keys):
        for k in keys:
            if k in b and b[k] not in (None, "", 0, "0"):
                return b[k]
        for k in keys:
            if k in b and b[k] not in (None, ""):
                return b[k]
        return ""

    title = decode_text(str(get("book_name", "bookName", "title")))
    if not title:
        return {}
    author = decode_text(str(get("author", "author_name", "authorName")))
    reads = decode_text(str(get("reading_count", "readingCount", "read_count", "readCount")))
    intro = decode_text(str(get("abstract", "intro", "description", "brief"))).replace("\n", " ")
    bid = str(get("book_id", "bookId"))
    url = str(get("url", "page_url", "pageUrl"))
    if not url and bid:
        url = f"https://fanqienovel.com/page/{bid}"
    cs = str(get("creationStatus", "creation_status"))
    status = "完结" if cs == "0" else "连载中" if cs == "1" else ""
    words = get("word_number", "wordNumber", "words", "word_count")

    item = {
        "title": title,
        "author": author,
        "reads": reads,
        "intro": intro,
        "cover": str(get("thumbUri", "thumb_uri", "cover")),
        "url": url,
        "bookid": bid,
        "status": status,
        "category": category,
    }
    if words:
        item["words"] = words
    return item


def scrape_one(cfg: dict, out_dir: Path, limit: int, sleep_sec: float) -> bool:
    g, t = cfg["gender"], cfg["type"]
    entry_url = f"https://fanqienovel.com/rank/{g}_{t}_{cfg['entry']}"
    log(f"[{datetime.now(CN_TZ):%H:%M:%S}] 开始 {cfg['name']}")
    html = fetch(entry_url)
    if not html:
        log(f"  ✗ {cfg['name']} 页面拿不到")
        return False

    cats = categories_of(html, g, t)
    state = parse_state(html)
    entry_books = []
    if state:
        rk = state.get("rank") or {}
        entry_books = rk.get("book_list") or rk.get("bookList") or []

    if not cats:
        log(f"  · 没拿到分类，只取首页 {len(entry_books)} 本")
        cats = [{"id": cfg["entry"], "name": "总榜"}]

    all_cats, total = [], 0
    for c in cats:
        url = f"https://fanqienovel.com/rank/{g}_{t}_{c['id']}"
        page = html if c["id"] == cfg["entry"] else fetch(url)
        st = state if c["id"] == cfg["entry"] else parse_state(page)
        rk = (st or {}).get("rank") or {}
        books = rk.get("book_list") or rk.get("bookList") or []
        items = []
        for b in books[:limit]:
            if not isinstance(b, dict):
                continue
            it = normalize(b, c["name"])
            if it:
                items.append(it)
        if items:
            all_cats.append({"name": c["name"], "books": items})
            total += len(items)
            log(f"    ✓ {c['name']}: {len(items)} 本")
        else:
            log(f"    · {c['name']}: 0 本")
        time.sleep(sleep_sec)

    if not all_cats:
        log(f"  ✗ {cfg['name']} 没拿到任何书")
        return False

    date_str = datetime.now(CN_TZ).strftime("%Y%m%d")
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"fanqie_{cfg['prefix']}_ranks_{date_str}.json"
    payload = {
        "date": date_str,
        "rank_type": cfg["name"],
        "categories": all_cats,
        "total": total,
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"  → {out.name}：{len(all_cats)} 个分类 / {total} 本")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="番茄公开榜单采集（花括号解析版）")
    ap.add_argument("--data", default="data")
    ap.add_argument("--limit", type=int, default=20, help="每个分类最多取多少本")
    ap.add_argument("--sleep", type=float, default=1.0, help="每个分类之间的间隔秒数")
    ap.add_argument("--gender", default="", help="male / female，留空全抓")
    ap.add_argument("--rank", default="", help="new / read，留空全抓")
    args = ap.parse_args()

    gmap = {"male": 1, "男": 1, "男频": 1, "female": 0, "女": 0, "女频": 0}
    rmap = {"new": 1, "新书榜": 1, "read": 2, "阅读榜": 2}
    cfgs = CONFIGS
    if args.gender:
        cfgs = [c for c in cfgs if c["gender"] == gmap.get(args.gender, -1)]
    if args.rank:
        cfgs = [c for c in cfgs if c["type"] == rmap.get(args.rank, -1)]
    if not cfgs:
        log("× 没有匹配的榜单配置")
        return 1

    out_dir = Path(args.data)
    ok = 0
    for cfg in cfgs:
        if scrape_one(cfg, out_dir, args.limit, args.sleep):
            ok += 1
    log(f"完成：{ok}/{len(cfgs)} 个榜抓取成功")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())