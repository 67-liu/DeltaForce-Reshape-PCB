# 重塑 · 竖屏渲染工程

本目录保存生成 28 秒公开预览的场景、相机、着色器、时间映射、字幕和封面。两面图稿、3D 模型和板框共用仓库中的 [hardware/assets](../../hardware/assets/) 目录。请保留整个仓库的目录结构。

## 运行

在当前目录使用 Python 3.12。视频输出需要 FFmpeg、ffprobe、libx264 和 zscale，显卡驱动需要支持 OpenGL 4.3。字幕使用 Noto Sans SC 可变字体。Windows 默认路径为 `C:/Windows/Fonts/NotoSansSC-VF.ttf`，其他位置请将环境变量 `RESHAPE_FONT` 指向同款可变 TTF 文件。

```sh
python -m pip install -r requirements.txt
python qc_geometry.py
python 配乐剪辑/timing.py
python rebuild.py --stills
python rebuild.py --quick
python rebuild.py
python inspect_export.py
```

| 命令 | 输出 |
| --- | --- |
| `qc_geometry.py` | 对照 GLB 与双面图稿，逐帧检查取景和字幕位置，写入 `test/geometry.json` |
| `配乐剪辑/timing.py` | 检查相机变速曲线，确认第 1200 帧首次完整入画。帧号从 0 开始 |
| `rebuild.py --stills` | 九个镜头样张，保存到 `build/stills.jpg` |
| `rebuild.py --quick` | 360 × 640 全长预览，保存到 `build/preview.mp4` |
| `rebuild.py` | 1080 × 1920、60 fps、BT.709 无声视频，自带封面，保存到 `build/reshape-silent.mp4` |
| `inspect_export.py` | 逐帧解码仓库内的 28 秒与 8 秒视频，检查时长、帧率、黑帧、音轨、封面和转场 |
| `inspect_export.py build/reshape-silent.mp4` | 检查本次全分辨率输出 |

封面用 MP4 附图保存，不占用第一帧。公开预览的画面直接取自剪辑定稿。重渲时使用相同模型、分镜与时间曲线，显卡及编码器差异可能带来少量像素变化。

## 改动入口

- `story.py` 从正面 SVG 的 `nets` 分组读取 25 条折线，并控制追光、运镜和翻面。
- `配乐剪辑/timing.py` 将画面帧号换算成场景时间。`shaders/ink/` 只在第 965 至 1011 帧替换同名着色器，让第一处青色落在第 975 帧。
- `render.py` 加载模型，处理景深、光斑和多重采样。`titles.py` 负责「沉金」「双面彩印」及片尾「重塑」。
- `keyart.py` 可重出无字全貌和指环特写，保存在 `test/`。带标题的 [封面](../重塑_PCB复刻_封面.jpg) 是另行设计的宣传海报。
- `sound_design.py` 可在本地生成触点与转场音效，写入 `cache/`。视频渲染不依赖音频。公开仓库不含任何配乐、音轨或有声成片。

## 衔接实拍

[续拍素材](续拍素材/) 里有第 20 至 28 秒的无字翻面，以及第 20.5 秒的透明定位框。使用定位框时先对齐指环中心，再调模型的旋转角和大小。按以下命令可重建无字版。中间无损文件需要额外磁盘空间。

```sh
python film.py --job clean --start 5 --end 6
python publish.py
```

`match_frame.py` 可以重新生成透明定位框，会覆盖续拍素材中的同名 PNG。