# 旧句子·番茄扫版工作台

番茄小说公开榜单每日扫版看板：单文件 HTML，零依赖，每天北京时间 08:30 由 GitHub Actions 自动抓取公开榜单元数据并更新。

- index.html：工作台主文件
- data/today.json：当日榜单快照（自动生成）
- data/yesterday.json：昨日快照，用于计算日增与排名跃升
- .github/workflows/daily_scrape.yml：每日定时抓取
- scripts/merge_snapshot.py：把多份榜单合并成 today.json

只采集公开榜单元数据，不下载任何正文。
