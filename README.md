<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/editorial/banner-dark.svg">
    <img src="assets/editorial/banner.svg" alt="一篇论文（PDF 或 TeX）经过一条 17 镜的暗/亮胶片时间线（带隧道、甩镜、幕布、闪光转场标记和 0–150 秒刻度），变成一支 1080p60 成片" width="100%">
  </picture>
</div>
<p align="center">
  <img alt="version 3.7" src="https://img.shields.io/badge/version-3.7-1f5f8b?style=flat-square&amp;labelColor=343B4F">
  <img alt="license MIT" src="https://img.shields.io/badge/license-MIT-b0622a?style=flat-square&amp;labelColor=343B4F">
  <img alt="python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-2b6a5a?style=flat-square&amp;labelColor=343B4F">
  <img alt="references 10 · tools 18" src="https://img.shields.io/badge/references-10%20·%20tools-18-4b5a78?style=flat-square&amp;labelColor=343B4F">
  <img alt="doctor 16 PASS" src="https://img.shields.io/badge/doctor-16%20PASS-b0413e?style=flat-square&amp;labelColor=343B4F">
</p>

<h1 align="center">research-explainer-video</h1>

<p align="center">
  <b>把一篇论文做成一支 2–3 分钟的科研宣传片：配色、母题、分镜、旁白、配乐都从论文自己长出来，交付前过五道闸。</b><br>
  <sub>Turn any research paper into a 2–3 minute research promo film — palette, motif, shots, narration and soundtrack derived from the paper itself, gated before delivery.</sub>
</p>

<p align="center">
  <a href="#what-it-is--这是什么">是什么</a> · <a href="#one-command--一条命令">一条命令</a> · <a href="#the-pipeline--五站流水线">流水线</a> · <a href="#grammar--镜头与转场">镜头语法</a> · <a href="#gates--交付前的五道闸">闸门</a> · <a href="#quickstart--安装与使用">快速开始</a> · <a href="#examples--公开成片">公开成片</a> · <a href="#long-films--长片分段写作--风格锁--分块渲染">长片</a> · <a href="#repository-map--仓库结构">仓库结构</a>
</p>

---

**[在浏览器中在线制作视频 →](https://ktommy-star.github.io/research-explainer-video/tool/)**　导入论文或讲稿，编辑分镜与字幕，在浏览器预览并导出影片。文件由当前设备处理，无需登录。

## What it is · 这是什么

> **TL;DR** — 给一篇论文（PDF **或** LaTeX 任一）+ 仓库 / README + 网站，运行 `python tools/pipeline.py full --storyboard storyboard.json` 即可出片：生成语音并自动排程 → 混音 → 四道预检 → 自动分块渲染 → 质量闸 → 接触表 / 评审包 / 海报。成片 1920×1080@60fps、H.264 **High** + AAC 立体声、−14 LUFS，时长 2:00–2:30（另有 90 / 60 / 30 s 剪辑版）。

`research-explainer-video` 是一个装在本地 Agent 里的独立 Skill。输入是一篇论文（**PDF 或 LaTeX，给一个即可**）、它的 **README / 仓库** 和 **网站**；输出是一支可直接发布的成片：1920×1080、60 fps、H.264 **High** + AAC 立体声，含真实论文页、真实数字、二维码、神经语音旁白、氛围垫与设计音效。

它的原则是**借语法，不借身份**。拆解参考片只为提炼通用语法：暗场讲概念、亮场摆论文证据的双模节奏，9 类镜头，5 类转场，以及声音与响度的刻度。至于配色、字体、母题、道具、品牌、章节词和文案，全部由**这一篇论文自己的图、CSS 和机制**推导（见 `references/06`、`08`）。引擎自带的是中性默认主题；参考片的任何身份信息（配色、文案、母题、片名）都不随本仓库分发。

| 你给 | 引擎做什么 | 得到 |
| --- | --- | --- |
| 论文 PDF 或 LaTeX（扫描件可 OCR） | 逐字抽取摘要、作者与单位、章节、图表标题；另挑出 60 条含数字的候选句子，以及 LaTeX 宏定义 | `paper-digest.json` / `paper-digest.md` |
| README / 仓库（`init_project.py --repo` 一条参数全找到） | 读取站点配色、品牌词、数据文件与图版；生成起始主题与风格简报 | `theme.extracted.json`、`style-brief.md` |
| 你的判断（`references/04` 的 P0–P4 提示词） | 证据台账 → 叙事结构 → 旁白 → 分镜 JSON → 母题素材 | `evidence-ledger.json`、`script.md`、`storyboard.json`、`assets/` |

**为什么同一份分镜总能出同一支片**：分镜是一份 JSON，引擎（`assets/template/`）把它渲染成一条**只由绝对时间 t 决定的 HTML 时间线**（没有 CSS 过渡，没有依赖真实时钟的定时器），再由 Playwright 逐帧截图、ffmpeg 编码。没有随机性，所以分段并行渲染再拼接，也能和单次渲染逐帧对上。

---

## One command · 一条命令

作者阶段写完 `storyboard.json` 后，一条命令走完全部流程并产出交付物：

```bash
python tools/pipeline.py full --storyboard <project>/storyboard.json
# 依次执行：audio（TTS → 自动排程 → 混音）
#   → preflight（剧本 / 布局 / 语义 / 素材 四道预检）
#   → render（自动分块并行渲染 + 无损拼接）
#   → qa（0 FAIL 才放行）
#   → deliver（接触表 · 评审包 · 海报）
```

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/editorial/strip-dark.svg">
    <img src="assets/editorial/strip.svg" alt="五站流水线：01 音频、02 预检、03 渲染、04 质量闸、05 交付" width="100%">
  </picture>
</p>
`pipeline.py` 也可以单跑某一站：`audio | preflight | render | qa | deliver | doctor`。长片加 `--merge-acts`，会先合并分段写好的各幕（含风格锁校验），再进入流水线。

---

## The pipeline · 五站流水线

| 站 | 做的事 | 用到的工具 |
| --- | --- | --- |
| **01 audio** | 神经语音合成（Edge TTS，每句可调语速 / 音调）。改过文案或语速的句子会自动重配（旁写 `.json` 记录）。然后按实测时长自动排每句起点：场景开始后 0.24 s 起句，下一转场预卷前至少留 0.20 s，句距 0.45 s；放不下就自动提高该句语速（最多 +20%）并只重配那一句。最后混入 4 和弦氛围垫与 9 类音效，测到 −14.0 LUFS。 | `tts_edge.py` · `fit_narration.py` · `make_audio.py` |
| **02 preflight** | 四道预检：剧本（词数 / 句长 / 问句比 / 语速 / 覆盖率）、布局（溢出 / 重叠 / 标题行数 / 缺图）、语义（数字溯源等）、素材（安全区 / 配色）。 | `qa_script.py` · `qa_layout.py` · `qa_semantics.py` · `qa_art.py` |
| **03 render** | 逐帧截图 → libx264 High。45 s 以内单次渲染；更长的片子自动切成每块约 35 s（最多 6 块，取场景边界并帧对齐）并行渲染，以流拷贝拼接，整片音频只混一次，最后校验帧数和时长。 | `render.py --chunks N --jobs J` |
| **04 qa** | 检查容器与编码、响度、帧扫描、逐镜运动、布局、语义、二维码解码。**0 FAIL 才放行。** | `qa.py --video out/final.mp4` |
| **05 deliver** | 生成接触表、评审包（冷读问题 + 审计清单 + 签署块）和成片海报。 | `snap.py` · `review_packet.py` |

---

## Grammar · 镜头与转场

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/editorial/templates-dark.svg">
    <img src="assets/editorial/templates.svg" alt="九类镜头模板：hero、paper、chapter、matrix、chart、gauge、fork、lanes、outro，以及 tunnel、whip、curtain、flash 四种转场" width="100%">
  </picture>
</p>
- **9 类镜头**：`hero`（可做两段式变体）· `paper`（真实论文页 + 统计数字）· `chapter`（母题或卡片 + 系列页签 + 节点链）· `matrix` · `chart`（柱形 + 差值）· `gauge` · `fork` · `lanes` · `outro`（二维码 / 页脚）。
- **5 类转场**：`cut`（硬切）· `curtain`（幕布，用于明暗切换）· `flash`（闪光，同场强调）· `tunnel`（隧道，全片只用一次，进入亮场证据章节时用）· `whip`（甩镜，同场章节之间用，可指定左右方向）。
- **明暗各有分工**：暗场讲概念、机制和实验装置；亮场放论文页、矩阵、图表、结果和片尾。时长大约 6:4。
- **旁白刻度**：350±25 词；每句不超过 16 词；整体语速 140–150 wpm；问句不超过 35%；口播和屏上文字的重叠不超过 4 个词。
- **默认节奏**：150 s ±10 s，15–17 个镜头，切点都落在整秒上；转场的时间包络见 `references/01-video-anatomy.md` 与 `03-design-system.md`。

---

## Gates · 交付前的五道闸

| 闸 | 检查什么 | 检查不了什么（如实说明） |
| --- | --- | --- |
| `qa_script.py` | 词数与时长是否匹配；单句超过 20 词判 FAIL；问句占比；整体语速与发音速率；静音段与覆盖率 | 修辞好坏、信息密度（交给评分表与冷读） |
| `qa_layout.py` | 分镜格式；缺图、破图；标题超过 3 行；出框、裁切、重叠、文字溢出 | 审美与可读性（靠抽帧和人看） |
| `qa_semantics.py` | 数字能否溯源到证据台账（带正负号）；乘式复算；图表方向绑定；派生差值来源与复算；条件词是否保留；素材出处是否逐字可查；口播与屏显是否照抄；讲稿数字是否与论文逐值一致。还可开启可选的种子素材指纹 / 配色 / 品牌词 / 旁白检查 | 语义等价但说错的句子、只换标签不换数值（交给第二模型或人） |
| `qa_art.py` | 生成图的分辨率、文字区安全亮度比、主色是否贴近深色背景、是否混入异色 | 画面好不好看 |
| `qa.py --video` | 以上全部 + 编码（H.264 High）、分辨率、帧率、色域标记、响度 / 真峰 / 动态范围、近黑帧、逐镜运动、二维码解码 | — |

> 身份类检查是可选的，而且由数据驱动：仓库里的 `seed_manifest.json` 和 `identity_blocklist.json` 都是空模板。若要防止误用某支参考片的品牌词、配色、旁白或素材，把私有清单写进被 git 忽略的 `*.local.json` 文件即可。

---

## Quickstart · 安装与使用

```bash
# 0) 环境（需要 Google Chrome；imageio-ffmpeg 自带 libx264 的静态 ffmpeg；poppler 用于读 PDF 和渲染页面）
python3 -m venv .venv && . .venv/bin/activate
pip install playwright pillow numpy imageio-ffmpeg edge-tts jsonschema opencv-python-headless "qrcode[pil]"
python assets/template/tools/doctor.py            # 环境自检：16 项全过

# 1) 新建项目。有仓库时用 --repo 一条参数自动找到论文、README、站点和图；也可以显式指定
python assets/template/tools/init_project.py --dir ../paperx --short-name "PaperX" --repo ../PaperX-repo \
    --brand PX --brand-sub "SHORT TAGLINE"
#    或： --tex paper/main.tex --readme README.md --site site/index.html --images figs/fig1.png

# 2) 按 references/04 的 P0–P4 依次写好：证据台账 → 旁白 → 分镜（长片按 P3b 逐幕写）→ 母题素材

# 3) 运行流水线（下文 tools/ 指 assets/template/tools/）
T=assets/template/tools
python $T/pipeline.py full --storyboard ../paperx/storyboard.json            # 或加 --out 指定输出位置
python $T/pipeline.py preflight --storyboard ../paperx/storyboard.json       # 只跑四道预检
python $T/qa.py --storyboard ../paperx/storyboard.json --video ../paperx/out/final.mp4 --fps 60
```

> 所有工具都通过 `_workspace.py` 在临时目录里为外部项目建立软链：Skill 目录保持只读，多头并行渲染互不干扰。`*.wav` 可由 `tts_edge.py` + `make_audio.py` 重新生成，所以没有入库。

### Skill 入口文件

| 文件 | 内容 |
| --- | --- |
| `SKILL.md` | 入口：13 条硬规则、工作流 0–9 步、分镜字段速查、文件清单 |
| `references/01`–`10` | ① 参考语法笔记 ② 材料到故事的 7 种结构 ③ 设计系统 ④ 提示词 P0–P7 ⑤ 流水线与 QA ⑥ 风格方向 ⑦ 剧本评分表 ⑧ 任意论文的语义理解 ⑨ 冷读与审计协议 ⑩ 长片分段生产 |
| `assets/storyboard.schema.json` | 分镜 JSON 的格式定义（镜头、转场、主题、音频、字体） |
| `assets/template/` | 引擎（`index.html`、`engine.css`、`engine.js`）、18 个工具脚本、字体、中性 starter demo、模板回归夹具、空的身份守卫模板 |
| `examples/` | 公开示例：第三方公开论文的 150 s 成片项目 + 合成的 starter demo |
| `assets/editorial/` | README 插图（浅色 / 深色各一套） |

---

## Examples · 公开成片

| 成片 | 论文 / 输入 | 时长 · 镜头 | 结果 |
| --- | --- | --- | --- |
| [SoftLimb 150 s](examples/softlimb-150s/out/README.md) · [mp4](examples/softlimb-150s/out/softlimb_150s.mp4) | 第三方公开论文 arXiv:2612.25893（金泽大学，软体机械臂相变驱动；只给 1 个 PDF，与作者无关） | 150 s · 15 镜 · 30 句 | 自动切 5 块 3 路并行，**179.9 s** 渲完（单次需 350 s）；`qa.py` **0 FAIL · 1 WARN · 23 PASS**；分段与单次渲染逐帧一致；日志见 `qa/pipeline_full_chunked.log` |
| [Starter demo 21 s](examples/starter-demo/storyboard.json) · [mp4](examples/starter-demo/out/starter_demo_21s.mp4) | 合成的中性示例（虚构内容；不用任何图片素材，只用内置母题 flow / stack / branch 和默认主题） | 21 s · 4 镜 · 4 句 | 一条命令 53 s 渲完；`qa.py` **0 FAIL · 0 WARN · 23 PASS**（−14.0 LUFS，H.264 High 1080p60，二维码指向本仓库）；日志见 `qa/qa.log` |

下图为 SoftLimb 成片第 2.6 s 的画面：

<p align="center">
  <img src="examples/softlimb-150s/out/poster.jpg" alt="SoftLimb 150 s 成片第 2.6 秒真实画面：拾取式软体机械臂原型在暖灯下抬起，暗场标题为 No pump. No motor. Just heat?" width="72%">
</p>
> SoftLimb 示例引用的论文 PDF、图版与页图不随仓库分发，`audio/*.wav` 可以用 `tts_edge.py` + `make_audio.py` 重新生成。

---

## Long films · 长片：分段写作 + 风格锁 + 分块渲染

150 s 一次写 15 个镜头容易前后走样。这里把「分段」放在两个层面，但全程只有一个风格源、一条时间线：

```bash
T=assets/template/tools
python $T/acts.py split --storyboard storyboard.json --n 4 --out-dir acts     # 拆成 4 幕，生成 meta.json（每幕带 style_lock）
python $T/acts.py lock  --meta acts/meta.json                                 # 查看当前风格锁
python $T/acts.py merge --meta acts/meta.json --acts acts/act*.json --out storyboard.json   # 校验后合并回分镜
python $T/pipeline.py full --storyboard storyboard.json --merge-acts          # 先合并，再走全流程（自动分块）
```

- **写作分段（acts）**：风格相关的字段只放在 `meta.json`（主题、字体、品牌、素材表、音频风格）。每一幕只写场景，并带上 `style_lock`（上述字段的哈希值）。`merge` 会拒绝风格锁不一致、幕间空隙或重叠、重复 id、夹带 meta 以及格式错误。SoftLimb 的 15 镜拆成 4 幕再合回，与原分镜 **JSON 完全一致**；10 项破坏测试全部被拒绝。
- **渲染分段（chunks）**：每一帧只由绝对时间决定（颗粒用绝对帧号、转场锚定场景边界、没有 CSS 过渡），每块用相同参数、以关键帧开头；流拷贝拼接后整片音频只混一次，并校验帧数。24 s 窗口用 4 块 3 并行是 31.5 s（单次 53.7 s，1.7×），150 s 全片 1.9×；与单次渲染的解码帧 MAE 为 0.000。

细节和故障处理见 `references/10-segment-production.md`。

---

## Repository map · 仓库结构

```
research-explainer-video/
├── SKILL.md                     # Skill 入口（规则 · 工作流 · 字段速查）
├── references/                  # 01–10 十本手册
├── assets/
│   ├── storyboard.schema.json
│   ├── template/                # 引擎 · fonts · tools/ (18) · 中性 starter demo · 空守卫模板
│   └── editorial/               # README 插图（浅色 / 深色各一套）
├── examples/
│   ├── starter-demo/            # 合成 starter demo 21 s（零素材 · 默认主题）
│   └── softlimb-150s/           # 第三方公开论文 PDF-only 150 s（acts/ · qa/ · out/）
├── site/                        # 介绍网站（GitHub Pages）
├── docs/                        # README 体检与内容锁报告（readme-refit）
└── .github/workflows/pages.yml
```

`assets/template/tools/` 里有 18 个脚本：`pipeline` · `acts` · `render` · `tts_edge` · `fit_narration` · `make_audio` · `qa` · `qa_script` · `qa_layout` · `qa_semantics` · `qa_art` · `snap` · `review_packet` · `paper_digest` · `init_project` · `style_extract` · `doctor` · `_workspace`。

---

## Limits · 如实保留

- **写什么旁白、选哪些数字、生成什么主视觉**仍然要由作者或 Agent 完成。脚本负责辅助理解、排程、验证与交付，不能代替创作和事实判断。
- 冷读目前用的是 **LLM 代理**（3 位独立读者），不是真人。第二模型审计和破坏测试能抓住结构性错误，语义等价说错仍需人看。
- 公开的第三方 150 s 成片目前只有 1 部（SoftLimb）。Windows 和 Linux 未实测（只在 macOS + Chrome 159 上测过）。
- `qa_script.py` 的语速区间（整体 135–155、发音 155–195 wpm）是经验值，对 30–60 s 的短片偏严，只报 WARN。
- 分块并行省的是实际等待时间（3 路并行时每块约 16–17 fps，单次约 27 fps），不省总 CPU。
- 引擎自带的身份 / 种子守卫默认关闭（清单为空），需要时自己在 `*.local.json` 里配置。

---

## Website · 介绍网站

- **<https://ktommy-star.github.io/research-explainer-video/>** —— 由 `site/index.html` 通过 `.github/workflows/pages.yml` 发布到 `gh-pages`。要改站点，改 `site/src/index.src.html`，再运行 `python3 site/src/build_site.py`。

---

## Citation & contributing · 引用与反馈

引用本仓库（GitHub 会渲染成 BibTeX）：

```bibtex
@misc{ktommy_star_research_explainer_video_2026,
  author = {KTommy-star},
  title  = {research-explainer-video: a dual-mode editorial research promo film skill (v3.7)},
  year   = {2026},
  url    = {https://github.com/KTommy-star/research-explainer-video}
}
```

- 反馈、报错或想贡献一个公开论文示例，直接开 [Issue](https://github.com/KTommy-star/research-explainer-video/issues) 或 PR（检查清单在 `CONTRIBUTING.md`）。
- 改 README 之前，先跑 `docs/readme-baseline.json` 的内容锁比对（说明见 `docs/change-report.md`）。改站点要重新构建，并在浅色 / 深色 / 390 宽下各看一眼。改工具后跑 `python assets/template/tools/doctor.py` 和 `python assets/template/tools/pipeline.py preflight --storyboard assets/template/storyboard.demo.json --allow-reference-demo`。
- 相关项目：[survey-repo-builder](https://github.com/KTommy-star/survey-repo-builder) · [readme-refit](https://github.com/KTommy-star/readme-refit)。

---

## License & third-party material

- 本仓库的代码、工具、文档与 Skill 文本以 **MIT** 发布（见 [`LICENSE`](LICENSE)）。
- `examples/softlimb-150s/` 演示的是一篇第三方公开论文（arXiv:2612.25893）的解说片，仅作能力示例；论文原文、图版与页图的版权归原作者，相关原始文件未随仓库分发。成片、封面与截图中的论文帧**不在 MIT 许可范围内**，详见 [`NOTICE.md`](NOTICE.md)。
- `examples/starter-demo/` 和 `assets/template/storyboard.demo.json` 里的文案与数字都是虚构样例，只用于演示模板。
