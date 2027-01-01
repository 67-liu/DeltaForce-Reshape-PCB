# 重塑 · PCB 复刻

把《三角洲行动》里的「重塑」做成一块 22 厘米长的双面彩印 PCB。刀身保留青紫渐变，握柄用细密的折线勾出电路纹理，指环周围的 33 个沉金点随视角反光。

<p align="center">
  <a href="film/重塑_无声预览.mp4"><img src="film/重塑_PCB复刻_封面.jpg" width="31%" alt="三角洲行动重塑 PCB 复刻海报"></a>
  <a href="film/重塑_指环微距封面.jpg"><img src="film/重塑_指环微距封面.jpg" width="31%" alt="指环沉金点与走线特写"></a>
  <a href="film/重塑_全貌图.jpg"><img src="film/重塑_全貌图.jpg" width="31%" alt="R2 正面工程渲染"></a>
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/67-liu/DeltaForce-Reshape-PCB/main/film/重塑_无声预览.mp4"><b>看 28 秒无声短片</b></a> ·
  <a href="hardware/preview.html">离线 3D 预览</a> ·
  <a href="hardware/eda/">EDA 工程</a> ·
  <a href="hardware/fabrication/NEXUS-B220-R2-1p6mm-COLOR.zip">R2 制板包</a>
</p>

## 先看模型

下载 [preview.html](hardware/preview.html) 后用浏览器打开，可以拖动模型，也可以直接看正面、背面、侧边和圆孔。页面自带图稿和几何数据，断网也能用。1.6 mm 是本版板厚，2.0 mm 仅供视觉比较。

![R2 正反面图案、板框和开窗参考](hardware/reference/重塑_R2_正反面参考.png)

| B220 R2 | 设计值 |
| --- | --- |
| 板材与外形 | FR-4 双层板，220 × 34.22 × 1.6 mm |
| 中心圆孔 | 内径约 19.15 mm，孔到外缘最窄处约 4.22 mm |
| 表面 | 白色阻焊、双面彩色丝印、局部沉金 |
| 每面沉金开窗 | 46 个，其中 33 个围绕指环，另有 13 个分布在板面 |
| 图稿 | 正反各 5940 × 924 像素，带 SVG 源稿 |

这是平面展示模型。走线、齿纹和高光来自图案设计，板上没有电子元件或供电电路。封面的背景芯片和短片里的流光是视觉效果。实物颜色、对位、板边和沉金反射以样品为准。

## 找到需要的文件

| 用途 | 文件和操作 |
| --- | --- |
| 改设计 | 嘉立创 EDA 专业版打开 [桌面工程 .eprj2](hardware/eda/NEXUS-B220-1p6mm.eprj2)，或导入 [便携工程 .epro2](hardware/eda/NEXUS-B220-1p6mm.epro2) |
| 查看板厂文件 | [双面彩色制板 ZIP](hardware/fabrication/NEXUS-B220-R2-1p6mm-COLOR.zip) 供 PCB 打样入口读取。请从仓库中单独取出这个 ZIP，保持内层压缩包完整 |
| 修改图案 | [正面 SVG](hardware/assets/ART_T.svg) · [背面 SVG](hardware/assets/ART_B.svg) · [双面彩图和几何数据](hardware/assets/) |
| 看尺寸和握持 | [A4 原尺寸试孔卡](hardware/reference/重塑_R2_原尺寸试孔与握持卡.pdf) 横向按 100% 打印，先核对 50 mm 标线 · [手持概念图](hardware/reference/重塑_R2_手持示意.png) |
| 做 3D 与视频 | [GLB 模型](hardware/assets/NEXUS-B220-1p6mm.glb) · [渲染和复核方法](film/制作工程/README.md) · [8 秒无字翻面和实拍对位框](film/制作工程/续拍素材/) |

### 制板前核对

1. 用专业版打开 `Reshape-B220`，在预览中查看彩色丝印，逐面检查图案、文字和指环。背面源图按板坐标存储，工程已处理翻面，修改前先看[正反面参考](hardware/reference/重塑_R2_正反面参考.png)。
2. 保留专用彩印文件 `FCTS`、`FCBS`、`FCBO` 和 `FCBM`。只看常规 Gerber 的黑白丝印层无法判断彩色效果。
3. 在板厂页面单独核对板厚、白色阻焊、双面彩印和沉金。确认生产稿时，重点看边缘、圆孔、金点和背面字标。当前设计无需 SMT 和钢网。

## 短片

25 条折线逐笔亮起，镜头掠过指环，16.25 秒开始铺彩，20 秒出现完整轮廓。最后八秒从正面翻到背面，再回到正面，片尾只留「重塑」。公开预览为 1080 × 1920、60 fps，无音轨。

[独立封面 JPG](film/重塑_PCB复刻_封面.jpg) 适合竖屏发布。主视觉使用内置 ImageGen，根据工程渲染的全貌和指环特写制作。[封面源图和提示词](film/制作工程/封面工程/) 与实际工程图分开保存。

## 复核硬件数据

推荐使用 Python 3.12，在仓库根目录运行以下命令。

```sh
python -m pip install -r hardware/requirements.txt
python hardware/verify.py
python hardware/mesh.py
```

`verify.py` 核对工程内的两张彩图、板厚、板框、孔径、铜面及阻焊开窗。`mesh.py` 用解析出的几何和已保存的 UV 贴图重建 GLB，结果写入 `hardware/build/`。如要替换贴图，将合成后的 5940 × 924 像素 PNG 放在该目录，分别命名为 `uv_T.png` 和 `uv_B.png`。

本项目是玩家制作的非官方展示模型。游戏名称、标识及相关美术归各自权利方所有。