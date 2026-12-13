#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 fanqie-radar 抓到的多份榜单快照，合并成工作台读取的 data/today.json。

用法（在仓库根目录）：
    python scripts/merge_snapshot.py
    python scripts/merge_snapshot.py --data data --keep 30

它会：
1. 扫描 data/ 下的 fanqie_*_ranks_YYYYMMDD.json（取最新日期那一批）
2. 把 女频/男频 × 阅读榜/新书榜 合成一个 boards 结构
3. 旧 today.json 自动转存为 yesterday.json（同一天重复跑不会覆盖昨天）
4. 写出 data/today.json
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

CN_TZ = timezone(timedelta(hours=8))
NAME_RE = re.compile(r"fanqie_(female|male|short)_(read|new|peak|completed)_ranks_(\d{8})\.json$")

CHANNEL = {"female": "女频", "male": "男频", "short": "短篇"}
BOARD = {"read": "阅读榜", "new": "新书榜", "peak": "巅峰榜", "completed": "完结池"}
BOARD_ORDER = {"新书榜": 0, "飙升榜": 1, "阅读榜": 2, "巅峰榜": 3, "完结池": 4}


def load(path: Path) -> dict:
    try:
        with path.open("r", encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001
        print(f"  ! 跳过无法解析的文件 {path.name}: {e}")
        return {}


def build_categories(categories: list, channel: str, board: str) -> list:
    """按分类补齐 rank / channel / board 字段，并统一字段名。"""
    out = []
    if not isinstance(categories, list):
        return out
    for cat in categories:
        if not isinstance(cat, dict):
            continue
        cat_name = cat.get("name") or cat.get("category") or ""
        items = []
        for i, b in enumerate(cat.get("books") or cat.get("list") or []):
            if not isinstance(b, dict):
                continue
            title = (b.get("title") or b.get("book_name") or "").strip()
            if not title:
                continue
            item = {
                "title": title,
                "author": (b.get("author") or "").strip(),
                "channel": channel,
                "board": board,
                "category": cat_name,
                "rank": i + 1,
                "reads": b.get("reads", ""),
                "url": b.get("url", ""),
                "bookid": b.get("bookid", ""),
                "intro": b.get("intro", ""),
            }
            # 有则带上，没有就不写，前端会显示「—」
            for k in ("chapters", "status", "cover", "words", "fav", "rating", "pubDate", "tags"):
                if b.get(k) not in (None, "", [], {}):
                    item[k] = b[k]
            items.append(item)
        if items:
            out.append({"name": cat_name, "books": items})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="合并 fanqie-radar 快照为 today.json")
    ap.add_argument("--data", default="data", help="快照目录，默认 ./data")
    ap.add_argument("--keep", type=int, default=30, help="保留最近多少天的原始快照，默认 30")
    args = ap.parse_args()

    data_dir = Path(args.data)
    if not data_dir.exists():
        print(f"× 目录不存在：{data_dir.resolve()}")
        print("  通常是采集器没有成功抓到数据（网络 / 风控）。")
        return 0

    files = []
    for p in sorted(data_dir.glob("fanqie_*_ranks_*.json")):
        m = NAME_RE.match(p.name)
        if m:
            files.append((m.group(3), m.group(1), m.group(2), p))

    if not files:
        print("× 没找到 fanqie_*_ranks_*.json 快照，今天的网页会继续用上一版数据（或内置演示数据）。")
        return 0

    latest = max(f[0] for f in files)
    today_files = [f for f in files if f[0] == latest]
    print(f"→ 选中日期 {latest}，共 {len(today_files)} 份榜单快照")

    boards = []
    for _, gender, rank, path in sorted(today_files, key=lambda x: (x[1], x[2])):
        snap = load(path)
        cats = build_categories(snap.get("categories") or [], CHANNEL.get(gender, gender), BOARD.get(rank, rank))
        if not cats:
            print(f"  ! {path.name} 里没有书目，跳过")
            continue
        total_books = sum(len(c["books"]) for c in cats)
        boards.append({
            "channel": CHANNEL.get(gender, gender),
            "board": BOARD.get(rank, rank),
            "rank_type": snap.get("rank_type") or f"{CHANNEL.get(gender, gender)}{BOARD.get(rank, rank)}",
            "categories": cats,
        })
        print(f"  ✓ {path.name}: {len(cats)} 个分类 / {total_books} 本")

    if not boards:
        print("× 本次没有可用的书目数据，保持原有 today.json 不变。")
        return 0

    boards.sort(key=lambda b: (["女频", "男频", "短篇"].index(b["channel"])
                              if b["channel"] in ("女频", "男频", "短篇") else 9,
                              BOARD_ORDER.get(b["board"], 9)))

    d = datetime.strptime(latest, "%Y%m%d").replace(tzinfo=CN_TZ)
    payload = {
        "date": latest,
        "generated_at": datetime.now(CN_TZ).strftime("%Y-%m-%d %H:%M"),
        "source": "fanqie-radar",
        "total": sum(len(c["books"]) for b in boards for c in b["categories"]),
        "boards": boards,
    }

    today_path = data_dir / "today.json"
    yesterday_path = data_dir / "yesterday.json"

    # 只有跨天时才把旧的 today 转成 yesterday，避免同一天重复跑冲掉对比基准
    if today_path.exists():
        try:
            old = json.loads(today_path.read_text(encoding="utf-8-sig"))
            old_date = str(old.get("date") or "")
        except Exception:  # noqa: BLE001
            old_date = ""
        if old_date and old_date != latest:
            shutil.copyfile(today_path, yesterday_path)
            print(f"→ 旧快照（{old_date}）已转存为 yesterday.json")

    today_path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✓ 已写出 {today_path}：{len(boards)} 个榜单，{payload['total']} 本书")

    # 清理过期原始快照
    dates = sorted({f[0] for f in files})
    for old_date in dates[:-args.keep]:
        for f in data_dir.glob(f"fanqie_*_ranks_{old_date}.json"):
            try:
                f.unlink()
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())