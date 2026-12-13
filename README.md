# 旧句子·番茄扫版工作台 · 部署手册（v1.0.0）

一个单文件、零依赖的番茄扫榜看板：每天自动抓公开榜单 → 算出「日增在读 / 排名跃升」→ 自动标出 30 万字以内的黑马新书 → 手机上打开就能看。

> **线上地址（已部署）**：https://bdyths.github.io/fanqie-radar-web/
> 仓库：https://github.com/BDYTHS/fanqie-radar-web
> 每日 08:30（北京时间）GitHub Actions 自动抓取 → 合并 → 提交，页面刷新即最新。

---

## 一、这套文件里有什么

```
番茄扫版工作台/
├── index.html                      ← 工作台本体（单文件，双击就能看）
├── data/                           ← 榜单快照（today.json / yesterday.json）
├── scripts/merge_snapshot.py       ← 把多份榜单合并成 today.json
├── .github/workflows/daily_scrape.yml  ← 每天 08:30 自动抓取
├── 1-本地预览.bat                  ← 双击：本地起服务看效果
├── 2-本地抓取数据.bat              ← 双击：本地抓一次真实榜单
└── README.md                       ← 本文件
```

---

## 二、先在本机看一眼（1 分钟）

1. 双击 `1-本地预览.bat`，浏览器会自动打开 `http://127.0.0.1:8080`。
2. 看到「云端快照」绿标 = 读到了 `data/today.json`；看到「内置演示」黄标 = 用的是内置的 20 本示例书。

> 直接双击 `index.html` 也能看，但浏览器安全策略会拦住本地 JSON 读取，只能看到演示数据。所以本地预览务必用 bat 起服务。

想抓一份真实数据，双击 `2-本地抓取数据.bat`（约 1～2 分钟，抓完自动合并）。

---

## 二·五、多平台怎么用（v1.1 新增）

番茄是唯一能自动抓的，其他平台用「粘贴榜单」手动进表，两条数据线最终汇进同一个表格。

**1. 录一个别的平台的榜**

点右上角 `粘贴榜单` → 选平台（知乎盐言 / 七猫 / 点众 / 黑岩 / 其他）、频道、榜单，顺手填个「分类」（如 `虐恋`、`悬疑`）→ 把榜单整段粘进文本框 → `解析预览` 核对 → `确认加入`。

能识别的写法：

- `1. 洗铅华 七月荔 1234.5万`（序号 + 书名 + 作者 + 热度）
- `书名 - 作者`、`《书名》作者：某某`
- 带 `万 / 亿 / w / k` 的热度自动换算；没有热度也能进表，只是「在读」列显示 —

**2. 数据存哪儿**

粘贴的书存在浏览器本地，刷新不丢，但**换设备就看不到**。要让手机也看到，点 `导出 manual.json`，把这个文件传到仓库的 `data/manual.json`，页面启动时会自动读（和工作台同源，不用改代码）。

**3. 看板会怎么变**

- 筛选项多了一排 `平台` 胶囊，带各平台书目数；切到某个平台，频道和热词跟着只统计这个平台
- `扫榜分析` 给三张分布：平台分布、读者情绪排行（意难平 / 反转震撼 / 爽感释放 / 治愈温暖 / 细思极恐 / 共鸣感动）、题材流派 Top10，外加篇幅分布（有字数才显示）
- `生成 AI 拆解指令` 升级成多平台版：自动带上平台分布与情绪/题材初判，要求 AI 按「扫榜结论」模板输出（市场概况 / 情绪排行 / 题材热点 / 关键数据洞察 / 值得写的方向 / 一句话）

> 口径提醒：跨平台热度不可比（知乎的「热度」和番茄的「在读」不是一回事），只在同一平台内比大小；跨平台只看题材方向。

---

## 三、部署到线上（约 10 分钟，0 元，不用开电脑）

### 第 1 步：GitHub 建库并上传（3 分钟）

1. 登录 github.com → 右上角 `+` → `New repository`。
2. `Repository name` 填 `fanqie-radar-web`，可见性选 **Public** → 点绿色 `Create repository`。
3. 在空仓库页点 `uploading an existing file`，把下面这些**整个拖进去**（注意 `.github` 是隐藏文件夹，拖拽时别漏）：
   - `index.html`
   - `scripts/merge_snapshot.py`
   - `.github/workflows/daily_scrape.yml`
   - `data/`（如果你本地已经抓过数据，一起传上来，第一天就有数据）
4. 滚到底点 `Commit changes`。

> 提示：Windows 资源管理器里显示隐藏文件夹，需要在「查看」里勾上「隐藏的项目」，否则拖不进 `.github`。
> 更稳的做法是用命令行一次性推上去，见本节末尾。

### 第 2 步：开启 Actions 写入权限（关键，漏了必报 403）

仓库顶部 `Settings` → 左侧 `Actions` → `General` → 滚到 `Workflow permissions` → 选 **Read and write permissions** → `Save`。

### 第 3 步：跑一次定时任务

仓库顶部 `Actions` → 左侧选 `每日自动扫榜更新` → 右侧 `Run workflow` → 绿色按钮。
等 1～2 分钟出现绿色对勾 ✅ 就通了，此时 `data/` 里会自动多出 `today.json`。

### 第 4 步：绑定固定网址（二选一）

**A. Cloudflare Pages（免备案，全球免费）**
1. dash.cloudflare.com → 左侧 `Workers & Pages` → `Create` → `Pages` 标签 → `Connect to Git`。
2. 授权 GitHub → 选 `fanqie-radar-web` → `Begin setup`。
3. 构建配置**全部留空**（不要填 build command）→ 拉到底 `Save and Deploy`。
4. 约 30 秒后拿到 `https://fanqie-radar-web.pages.dev`，以后每次数据更新网页自动同步。

**B. 腾讯云 EdgeOne Pages（国内手机/微信打开最快）**
1. 登录 EdgeOne Pages 控制台 → `新建项目` → `导入 Git 仓库`。
2. 关联 GitHub → 选 `fanqie-radar-web` → 框架预设选 **无（静态 HTML）** → `开始部署`。

> 注意：Cloudflare 的 `*.pages.dev` 在国内部分网络下不稳定；如果主要给微信里的同行看，优先选 EdgeOne。

### 第 5 步：加到手机桌面

- **iPhone（Safari）**：打开网址 → 底部「分享」→ 下滑「添加到主屏幕」→ 命名「番茄扫版」。
- **Android（Chrome / Edge）**：打开网址 → 右上角「⋮」→「添加到主屏幕」。

### 用命令行推送（可选，比拖拽稳）

在 `番茄扫版工作台` 文件夹里右键「在终端中打开」：

```powershell
git init
git add .
git commit -m "init: 番茄扫版工作台 v1.0.0"
git branch -M main
git remote add origin https://github.com/你的用户名/fanqie-radar-web.git
git push -u origin main
```

---

## 四、设置访问暗号（可选）

用记事本打开 `index.html`，搜索 `accessPasscode`：

```js
accessPasscode: '',            // 留空 = 不设暗号
accessPasscode: 'jiujuzi888',  // 设了暗号，打开就要输
```

改完保存、重新 upload / push 即可生效。忘记暗号也是搜这一行。

改品牌名同理，搜索 `brand: '旧句子·番茄扫版工作台'`，换成自己的笔名。

---

## 五、每天它自动做什么

```
GitHub Actions（北京时间 08:30）
      ↓ 安装 fanqie-radar 采集器
      ↓ 抓 女频/男频 × 新书榜/阅读榜 的公开榜单元数据
      ↓ scripts/merge_snapshot.py 合并成 data/today.json
      ↓ 旧的 today.json 自动转存为 yesterday.json
      ↓ git commit & push
      ↓ Pages 自动同步
手机打开网址 = 今天的榜单 + 与昨天的对比
```

- 定时是 UTC `30 0 * * *`，对应北京时间 08:30。GitHub 高峰期可能延迟 5～20 分钟，属正常。
- 想改时间：改 `.github/workflows/daily_scrape.yml` 里的 cron，**UTC = 北京时间 − 8 小时**。
- 手动补跑：Actions → 每日自动扫榜更新 → Run workflow。

---

## 六、口径说明（重要，别被数字骗了）

1. **黑马判定**：`字数 ≤ 上限` 且（`日增 ≥ 下限` 或 `排名跃升 ≥ 位数`）。三个滑块实时改，顶部 KPI 和表格同步重算。
2. **开源采集器只抓公开榜单元数据**：书名、作者、在读、分类、简介、链接、章节数。**没有评分、收藏、字数、上架时间**。所以真实数据下这几列显示「—」，字数上限那一条对它们不生效（不会误伤，也不会帮你筛）。
3. **榜单覆盖**：现在稳定抓到 `男频 / 女频 × 新书榜 / 阅读榜` 四个榜（约 740 本）。**「短篇」和「飙升榜」不在番茄网页公开榜单里**，原因见第六章之二。短篇数据目前只能靠「粘贴榜单」手动进来，或在 JSON 里把 `channel` 标成 `"短篇"` 后导入。
4. **昨日对比**：第一次跑只能生成今天，第二天起才有日增和排名变化。
5. 本工具只采集公开榜单页的元数据，不下载任何正文。

### 六之二、为什么抓不到「短篇」和「飙升榜」（实测结论）

这不是采集器懒，是番茄没公开：

1. `fanqienovel.com/rank` 页面只有**男频/女频 × 阅读榜/新书榜**。URL 规律是 `/rank/{频道}_{榜类}_{分类ID}`，频道只有 `1`（男）/`0`（女），榜类只有 `1`（新书）/`2`（阅读）。实测页面里 `hasShort=false`、`hasRise=false`。
2. 番茄官方说明：**短故事榜单只在「番茄小说网作家后台 → 开书灵感 → 热门故事」或「番茄作家助手 App」里看，网页端不公开**。也就是说短篇榜是后台/App 内部榜，没有可抓的公开 URL。
3. 猜 URL 试探过 `/rank/2_1_1139`、`/rank/0_3_1139`、`/rank/3_1_0`，全部 200 但都被重定向回泛化的排行榜首页；`/short-story` 直接 404。
4. 第三方聚合站（如 novelcatch）有番茄短篇在读榜，但实测只放 5 行/页、分页参数全部报错，不能当稳定数据源。

**顺带修掉的坑**：上游开源采集器 `fanqie-radar` 用正则截 `window.__INITIAL_STATE__` 的 JSON，而男频新书榜的 JSON 里混了 JS 字面量 `undefined`（`"pos_category_id":undefined`），`json.loads` 直接崩，导致整个男频新书榜被跳过（线上只剩 3 个榜、530 本）。本仓库改用 `scripts/scrape_fanqie.py`：**花括号配对截取 + `undefined→null` 兜底 + 按分类逐个抓**，四个榜都能拿到，实测 740 本。字体混淆仍复用 `fanqie-radar` 的 `decode_text`（装不上则原样输出，不影响结构）。

---

## 七、常见报错速查

| 现象 | 原因 | 解决 |
|---|---|---|
| Actions 红叉，日志有 `403 Permission denied` | 没开写入权限 | 第二步第 2 点，`Read and write permissions` 后重跑 |
| Actions 绿了，但网页还是旧数据 | 采集被海外 IP 风控，没抓到新快照 | 本地跑 `2-本地抓取数据.bat`，再把 `data/` 推上去 |
| 网页显示「内置演示」黄标 | 没读到 `data/today.json` | 确认文件在仓库根目录的 `data/` 下，且文件名是 `today.json` |
| 改了代码但打开还是旧界面 | 浏览器缓存 | 电脑 `Ctrl + Shift + R`；手机关掉标签重开 |
| 表格里评分/收藏/字数是「—」 | 采集器不提供这些字段 | 正常现象，见第六节第 2 条 |
| 双击 html 只有演示数据 | 浏览器禁止 `file://` 读 JSON | 用 `1-本地预览.bat` 起服务 |
| 忘记暗号 | — | 打开 `index.html` 搜 `accessPasscode` 查看或清空 |

---

## 八、日常扫榜动线（作者视角）

1. 早上打开看板，先看顶部 KPI 轮播里各频道「最高日增」是哪本。
2. 滑块定在 `30 万字以内 + 日增 2 万以上`，打开「仅看黑马」。
3. 挑 3～5 本 → 勾选 → 点「生成 AI 拆解指令」→ 复制给任意 AI 做选题复盘。
4. 想留档就点「导出 CSV」，Excel 直接打开。