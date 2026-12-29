# 成片落地：ffmpeg 帧精确拼接 → 响度达标 → 字幕对齐烧录 → 整片复核

适用：平台只出分段镜头（无服务端渲染），成片要在本机合成并达到 -14 LUFS / 真峰 ≤ -1 dBTP / 字幕与语音误差 ≤0.1 秒的交付线。参数为实测可跑值，照抄即可。

## 1. 帧精确拼接（每镜多出 1 帧是常态）

- 生成片实测比标称时长多 1 帧（12 s → 12.04 s / 24 fps）。交付总时长要卡整数：逐段 `trim=end_frame=N` 裁尾帧，N = 镜头秒数 × fps（120 s / 24 fps = 2880 帧）。
- 一段镜头用两个素材剪接（旧版前段 + 新版后段）：两段各设自己的 `trim=start_frame/end_frame`，起止都按整数帧算；两版切点差 1 帧就是对位准确，拼后抽帧目检色调 / 服装 / 黑帧。
- filter_complex 骨架（N 个输入都已 `-i` 引入）：
  `[k:v]trim=start_frame=A:end_frame=B,setpts=PTS-STARTPTS,fps=24,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p[vk]` … `concat=n=N:v=1:a=0[v]`
  `[k:a]atrim=start=A/24:end=B/24,asetpts=PTS-STARTPTS[ak]` … `concat=n=N:v=0:a=1[a]`
- 验收：ffprobe `nb_frames` == 秒 × fps；`blackdetect=d=0.2:pix_th=0.10` 与 `freezedetect=n=0.003:d=0.5` 都应 0 处。
- 中间片用 CRF 16 出 mov（视频 + pcm wav 各拆一份），字幕版对中间片只重编一次视频滤镜，别反复重编。

## 2. 响度达标（高波峰源片的关键坑）

- 段镜头源片常见约 -20 LUFS、真峰 +0.3 dBTP（波峰高、对白细）。要压到 -14 LUFS 且真峰 ≤ -1，必须削掉约 7 dB 瞬态。
- **两遍 loudnorm linear=true 到不了**：线性模式受 TP 约束自动降增益，输出停在 -14.5 LUFS 左右；硬加目标 I 只会更限幅、读数不动。单用动态 loudnorm 把 TP 目标调低来留余量，I 又会掉到 -15。
- 实测可用的三段链（对 pcm wav 跑，最后编码 AAC 192k / 48 kHz）：
  1. `loudnorm=I=-14:TP=-2.5:LRA=9:linear=false,aresample=48000` → 中间 wav（约 -15.8 / TP -2.1）
  2. `volume=3.2dB,alimiter=limit=0.72:level=false:attack=5:release=60,aresample=48000`
  3. `-c:a aac -b:a 192k -ar 48000`
- **一定要解码 AAC 后再量**（AAC 编码会带 0.3–0.8 dB 真峰过冲）；微调循环只量 I 与 Peak 两个数，别拿未编码的 wav 交差。
- 量法：`ffmpeg -hide_banner -nostats -i file -af ebur128=peak=true -f null -`，在 stderr 的 `Summary:` 之后抓 `I:` / `LRA:` / `Peak:`。

## 3. 字幕自动对齐（ASR 词级时间戳 → SRT / ASS）

- 文本源用提示词里的台词（不是 ASR 结果），ASR 只用来拿时间：whisper-medium 逐段带词级时间戳（`word_timestamps=True`）；small 精度不够，别用。
- 切条：按标点断句，单行 ≤16 汉字；同说话人相邻短句间隔 ≤0.45 秒且合并后 ≤16 字则并条；每条显示 1–7 秒。
- 三处实测修正：① 单个词时间戳跨度 >1.2 秒且中间无语音 → 是 whisper 拉伸误判，截到约 0.5 秒；② 语音 VAD 起点比词时间戳晚 0.22 秒以上 → 把条起点向 VAD 对齐（避免字幕早于开口）；③ 显示向前提前 0.05 秒、向后延留 0.20 秒，下限 1.0 秒、上限 7.0 秒。
- **条间不得重叠**：生成完跑一遍后处理 `for i: if e[i] > s[i+1]-0.02: e[i] = round(s[i+1]-0.02,3)`，再校验 `e[i] <= s[i+1]`、序号连续、start < end。
- 交付三件：硬字幕版 + 独立 SRT（UTF-8 BOM）+ 无字幕版。
- ASS 烧录：`ass='<abs>/subs.ass':fontsdir='C\:/Windows/Fonts'`（路径反斜杠转 `/`、盘符冒号转 `\:`）；Noto Sans SC 25 px / 描边 2.2 / 阴影 0.6，Alignment 2、MarginV 按画面高度定位在底部安全区（1080×1920 约 220–240）。

## 4. 验收方法坑

- **VLM 核字幕文字必须用原分辨率裁切**（只裁底部条带，拼 3×2）：缩到 240 宽小格的联络表 OCR 会错字（把正常台词读成乱句），误判成烧录错误。
- 后台 ASR 任务若都写同一个 `asr_*.json`，后完成的会覆盖先完成的 —— 每次独立输出名，或完成后按键 merge 回总文件（`m=dict(a); m.update(b); json.dump`）。
- 响度 / 时长 / 帧数 / 字幕条数全是硬断言：交付报告每条都要附实测数字（旧值 → 新值），别写「已达标」。

## 5. 穿帮复核（整片顺看，逐镜质检替代不了）

1. **全镜 1 帧/秒联络表**：每镜一张，7 列网格、格宽约 270；每格左上角画 `S{镜} t={秒}` 时间码（`ffmpeg -ss {t} -i 成片 -frames:v 1 -q:v 2 tmp.jpg` → PIL 拼格）。只取成片（烧字幕前的无字幕版）抽，避免字幕遮住下半画面。
2. **可疑段 0.25–0.4 秒细抽**：10–15 格、每格 300 宽，定位到帧时间码作为证据图；「贴叠 / 遮挡」与「真穿模」要分开写（VLM 只报看得见的，最终以人眼复看为准）。
3. **五问固定提问模板**（每张表问一遍，要求逐格时间码）：① 群演 / 背景人物时代与服化是否和场景一致（现代戏里有没有古装）② 有没有同一角色重复进场或穿过他人身体 ③ 同框有没有重复人物（注意画框边缘只露头纱 / 肩的半个）④ 主角形象（服装款式 / 袖型 / 领型、发型、脸型）跨镜是否漂移，尤其最后 2–3 镜 ⑤ 动作 / 位移是否在同镜循环或跨镜重演。
4. **缺陷清单落盘**：每条写 位置（镜 · 时间码）/ 复核所见（证据图文件名）/ 根因（提示词写了两遍入场、没挂群演参考图、没写死服饰、没锁主体参考…）/ 修法（改提示词 / 剪辑 / 重生成 + 成本估算）。
5. **估算重生成预算**：按镜秒数 × 每档单价逐镜相加；报预算时给出币种与单价，别只报点数。

## 6. 初剪审计：每镜 1 fps 拼图 → 逐镜决策

- 模板（源视频任意尺寸，输出 1080×1920）：
  `ffmpeg -y -loglevel error -i clip.mp4 -vf "fps=1,scale=270:480:flags=lanczos,drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':text='%{pts\:hms}':x=6:y=6:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.75:boxborderw=3,tile=4x4:padding=4:margin=4:color=0x202020" -frames:v 1 -q:v 3 sheet.jpg`
- 16 格从左上到右下、逐秒一帧；判 1 秒等待、镜内换装、与下一镜是否重复都够用。文件名 `epNN_NN_s<shotId>.jpg`，按集分目录。
- 决策字段：`{ep,board,shotId,expected,observed,changeTimes:[],headTrim,tailTrim,overlapWithNext:{flag,prevTailCut,nextHeadCut},confidence,note}`；`headTrim` / `tailTrim` 用 0.25 秒精度（24 fps = 6 帧）。
- `headTrim` 只剪全员站定 / 无表演的头部等待，不剪正在发生的动作、口型或关键构图；`tailTrim` 剪演完呆立 / 等喊停；`overlapWithNext.flag` 记「本镜尾部与下一镜开头演同一段相似剧情」，主剪上一镜尾部，下一镜头部只做最小修。
- 汇总分开报：服装错镜 / 镜内变装、各类 trim 条数与总秒数、overlap 镜对；`unclear` 单独报，不可默认当 ok。
