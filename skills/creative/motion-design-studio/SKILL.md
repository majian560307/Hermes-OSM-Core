---
name: motion-design-studio
description: 品牌动效短片：设计令牌、三方向选片、分镜校验、KIT 交付。
version: 1.0.0
author: 马之源 (OSM 开源元宇宙)
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [motion, design, video, storyboard, tokens, brand, animation, render, kit]
    related_skills: [html-motion-deck, svg-previz-animation, ai-film-studio, design-md, claude-design]
---

# Motion Design Studio Skill

把品牌动效需求做成一条可复用生产线：先把运动语言写死进设计令牌（tokens）与分镜（storyboard），再逐镜头实现、抽帧校验、带时间码评审，最后交付一套别人能接着用的 KIT。适用于品牌片头、产品功能动效、发布/节庆短片、社媒竖版；不适用于实拍或 AI 生成长片（那走 `ai-film-studio`），也不适用于纯网页交互组件动效（走 `html-motion-deck`）。

## When to Use

- 用户给了品牌/产品/主题 + 想要 15–90 秒动效成片（片头、界面演示、发布短片、社媒竖版）
- 需要「多风格方向让人拍板」再往下做，而不是一上来闷头渲一条
- 需要交付可复用设计系统（tokens / 预设 / 模板）而不只是一条片子
- 需要 16:9 与 9:16 双版导出，或有品牌规范（logo/字体/配色）必须严格遵守

## Prerequisites

- 渲染栈已装且能用**一个测试合成**跑通（`terminal` 验证）：Remotion / HTML+`ffmpeg`（轻）、Blender（3D）、Lottie、AE+脚本（仅当可脚本化）
- `ffmpeg`、`ffprobe` 在 PATH；要开 PR 需要 `gh` 已登录
- 品牌素材（logo、字体、配色）放 `/assets` 只读；每个素材的授权与来源写进 `ASSETS.md`
- 画面检视一律用 `vision_analyze` 抽帧看像素；长渲染用 `terminal` 后台进程 + 日志落文件
- 用户在场能拍板（选方向、最终验收）；没有人的判断时不要替用户定方向

## How to Run

1. 初始化仓库骨架：`BRIEF.md`、`MOTION.md`、`STORYBOARD.md`、`tokens.ts`、`DECISIONS.md`、`renders/`、`kit/`（缺的用 `write_file` 建）
2. **计划阶段**：读 `BRIEF.md` 与 `/assets` → `write_file` 写 `MOTION.md`（运动语言）→ 最多问用户 3 个问题 → 停下等确认
3. **选方向**：3 个风格方向 × 3 张关键静帧 PNG → 自己先 `vision_analyze` 过一遍 → 用 `MEDIA:` 把 9 张图给用户选 → **选完才允许做动画**
4. 定稿方向写进 `tokens.ts`（全部数值的唯一真源），再写 `STORYBOARD.md`（镜头、时长、fps、节拍、转场）
5. 逐镜头实现：每镜头一个独立子目录/分支、可单独渲染，共享的只有 `tokens.ts`
6. 每镜头渲染静帧核对 **0% / 50% / 100%** 三帧与分镜一致（`vision_analyze`）
7. 按分镜顺序合并，每次合并后整片重渲染
8. 整片评审：逐镜头对照 `STORYBOARD.md` 出 findings（时间码 / expected / actual / severity 1–3）
9. 只修 severity 1–2，最多 3 轮，到轮次上限就停下来报告；导出 16:9 与 9:16，打包 `kit/`，提交并开 draft PR（`terminal` 调 `gh`）

## Quick Reference

| 文件 | 作用 |
|---|---|
| `BRIEF.md` | 需求真相：目标、受众、交付形态、不可动项 |
| `MOTION.md` | 运动语言：3 条缓动曲线、时长刻度、循环进出方式、永不动的元素 |
| `tokens.ts` | 唯一数值真源：色板、字号、字重、缓动、时长、间距、安全区 |
| `STORYBOARD.md` | 镜头表：shot id、时长、fps、节拍、转场、验收帧 |
| `DECISIONS.md` | 每个含糊处的取舍与理由（当设置不明确时选更保守的并记录） |
| `ASSETS.md` | 素材来源与授权 |
| `HANDOFF.md` | 中断/换手时的交接：已完成、半成品 file:line、下三条命令 |
| `renders/` | 每镜头 MP4 + master + 验收静帧 |
| `kit/` | 可复用包：tokens、预设、模板、README |

## Procedure

### 1. 开工先锁 6 个输入变量

开工前和用户确认（缺的给默认并记 `DECISIONS.md`）：

- 工作目录/仓库：`{STUDIO}`
- 品牌：logo、字体、色板（进 `/assets` 只读）
- 渲染栈：Remotion / HTML+ffmpeg / Blender / Lottie / AE
- 需求书与素材：`BRIEF.md`、`/assets`
- 渲染命令：`{RENDER_CMD}`（一条命令能从源码渲出整片或单镜头）
- 导出规格：默认 16:9 1920×1080 + 9:16 1080×1920，30fps（用户另有要求从用户）

### 2. 七条创作原则（贯穿全程）

- **一个镜头一个想法**：简洁是邀请不是说明书，别在 3 秒里塞 5 件事
- **所有数值来自 tokens**：色板/字号/缓动/时长都从 `tokens.ts` 取，绝不临时发明一个
- **字体担情绪，运动造节奏**：先按那一拍的情绪选缓动曲线，再定时长
- **AI 出方向，人拍板**：3 个方向让人选；不替用户做审美决策
- **交付更好的原料**：除了片子还要交预设与模板，让别人能复用
- **系统要会学**：用户改了什么，记下来回写进 `kit/`
- **一切可修订**：每个镜头有版本、可回滚，没有「最终版」只有 commit

### 3. `MOTION.md` 必含内容

- 3 条缓动曲线（名字 + 参数 + 用在什么情绪）
- 时长刻度（快/中/慢各多少 ms，镜头最短/最长）
- 循环或进场/退场方式（怎么起、怎么收）
- **永不动的元素**（logo 位置、安全区、品牌底色等）

### 4. 每个任务的 Brief 七字段（派活给子代理或新会话也照抄）

- **GOAL**：一句话说清这镜头要干什么
- **SHOT**：id、时长、fps
- **FEELING**：一个词（紧/稳/跃/暖…）
- **REFERENCE**：静帧或短视频路径（不是文字形容）
- **DONE WHEN**：一条能通过的渲染命令 + 要检查的帧路径
- **DO NOT**：不可动的规则与 tokens
- **HANDOFF**：改了哪些文件、静帧路径、渲染日志尾、遗留疑点

### 5. 逐镜头规则

- 一个镜头一个子目录（或 git worktree），能单独渲染；镜头间只共享 `tokens.ts`
- 动 `tokens.ts` = 要回归全部镜头，改前先在 `DECISIONS.md` 记原因
- 每镜头完成必须产出 0%/50%/100% 三张验收静帧并 `vision_analyze` 自查

### 6. 评审表（对 STORYBOARD.md 逐项查）

| 字段 | 示例 |
|---|---|
| 时间码 | 00:07.4–00:08.1 |
| expected | 标题从下方 40px 进入，缓动 A |
| actual | 从左侧滑入，硬切，无缓动 |
| severity | 2（节奏偏了但不破版） |

severity 定义：**1**=破版/错字/跳帧/黑帧/超时；**2**=节奏或位置偏差肉眼可见；**3**=口味偏好。只修 1–2。

### 7. 工具与成本边界

- 优先用 CLI（Blender/`ffmpeg`/`gh`）走 `terminal`，不为一次性任务再加 MCP
- 读文件、渲静帧随便跑；**整片渲染、导出、发布要先报预计耗时/花费再跑**
- 每个工具结果只用 ok / empty / error 三种状态转述，渲染日志写文件，别整段倒进对话
- 图片与视频进上下文也是 token：只送静帧或短片断，别送整片
- 自主边界：常规渲染不打断用户；**花钱、删文件、授权素材、对外发布、或会改 brief 的歧义 → 停**

## Pitfalls

- 同一帧反复失败：提高检视力度（更细的帧对比/放慢看）或把失败尝试汇总成一条提示再试，不要原样重试第三次
- 两条缓动来回改打乒乓：停，写下试过什么，问用户
- 跑偏（配色/字体/logo 不对）：重读 `tokens.ts` 与 `MOTION.md`，不发明新值
- 预算或上下文快用完：写 `HANDOFF.md`（已完成 / 半成品带 file:line / 下三条命令）再停
- **渲染日志干净不算证据**：必须真的抽帧看像素
- 选方向前先做动画 = 返工重灾区，流程第三步不过不许进第四步

## Verification

- `vision_analyze` 对照分镜与参考抽查每镜头 0%/50%/100% 帧
- `ffprobe` 核对导出规格：分辨率、比例、帧率、时长、编码、音轨
- 切点无跳变、运动贴拍、安全区内无裁切、1x 尺寸下文字可读
- 三份文档（`MOTION.md`/`STORYBOARD.md`/`DECISIONS.md`）与实际渲染一致

## Delivery

`tokens.ts`、`MOTION.md`、`STORYBOARD.md`、`DECISIONS.md`、每镜头 MP4 + master MP4（16:9 与 9:16 各一套）、`kit/`（tokens/预设/模板/README）、一个带验收静帧的 draft PR + 三行 changelog。
