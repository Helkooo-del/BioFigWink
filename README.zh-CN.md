<p align="center">
  <img src="assets/brand/header-green-wink.png" width="320" alt="BioFigWink">
</p>

<p align="center"><strong>把生物实验数据画成可编辑的论文图，从实验设计到数值核对。</strong></p>

<p align="center">
  <a href="README.md">English</a>&nbsp;&nbsp;
  <a href="#快速开始">快速开始</a>&nbsp;&nbsp;
  <a href="examples/v5/README.md">真实数据示例</a>&nbsp;&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases/latest">下载最新版</a>
</p>

<p align="center">
  <a href="https://github.com/Helkooo-del/BioFigWink/stargazers"><img src="https://img.shields.io/github/stars/Helkooo-del/BioFigWink?style=flat&amp;color=efba39&amp;label=stars" alt="GitHub 星标数"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases"><img src="https://img.shields.io/github/downloads/Helkooo-del/BioFigWink/total?style=flat&amp;color=56c68e&amp;label=downloads" alt="所有版本发布附件累计下载量"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases/latest"><img src="https://img.shields.io/github/v/release/Helkooo-del/BioFigWink?style=flat&amp;color=5d62ef&amp;label=release&amp;logo=github" alt="最新正式版本"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Helkooo-del/BioFigWink?style=flat&amp;color=78ad32&amp;label=license" alt="开源许可证"></a>
</p>

只看均值，可能会漏掉个体反应。把分图排得一样大，关键差异也可能被挤到角落。把数据、实验设计和科学问题交给 AI，**BioFigWink** 会引导它选择合适的画法，核对图上的数值，交付可编辑的成图。

- **从实验设计选图。** 核对配对关系、重复测量、缺失访视和各组分母。
- **按投稿尺寸试排。** 用同一份数据和统计结果比较不同布局，检查最小字号、图例及关键差异。
- **支持 Python 和 R。** 可以自由组合图层，也可以用 R 原生绘制 24 种图并重开对象核查。
- **参考主刊分图。** 从 Cell、Nature 和 Science 的 [41 篇论文](biofigwink/references/cns_atlas.json)中提取具体画法，说明适用条件。
- **检查实际成图。** 将支持核对的图层与原表逐项比对，分别检查科学内容、视觉表达和导出质量。

**[下载 v5.0.0](https://github.com/Helkooo-del/BioFigWink/releases/tag/v5.0.0)** / [技能包](https://github.com/Helkooo-del/BioFigWink/releases/download/v5.0.0/BioFigWink-5.0.0-skill.zip) / [中英文通用指令](https://github.com/Helkooo-del/BioFigWink/releases/download/v5.0.0/BioFigWink-5.0.0-portable.zip) / [可编辑图集](https://github.com/Helkooo-del/BioFigWink/releases/download/v5.0.0/BioFigWink-5.0.0-Figures.zip) / [完整源码](https://github.com/Helkooo-del/BioFigWink/releases/download/v5.0.0/BioFigWink-5.0.0-source.zip)

## 一份数据，两个观察角度

> 我们测量了 200 只岩蟹的后缘宽和背甲宽。不同性别和色型的岩蟹，在绝对尺寸和相对比例上有什么差异？

[![岩蟹的原始宽度测量与后缘宽占背甲宽的比例](examples/v5/Crabs.png)](examples/v5/Crabs.svg)

前两幅图共用坐标范围，右图按个体计算比例。圆点和三角形分别表示两种色型，黑白打印后仍能区分。[数据与脚本](examples/v5/README.md) / [可编辑 SVG](examples/v5/Crabs.svg) / [PDF](examples/v5/Crabs.pdf)

## 快速开始

**Codex 用户**将技能包解压，把里面的 `biofigwink` 文件夹放进 `~/.codex/skills/`。有自定义内容时先单独备份。开启新会话，附上 [expression.csv](examples/v5/expression.csv)，试试下面这句话。

> $biofigwink 我们测了四株气道平滑肌细胞在对照和地塞米松处理下的 CRISPLD2 表达量。请画出每株细胞的变化，看看四株的变化方向是否一致。

**其他 AI 助手**可直接粘贴[简版指令](portable/BioFigWink-Lite.zh.md)，或附上[完整版指令](portable/BioFigWink-Universal.zh.md)。根据当前环境能否运行代码、查看图片，选择[使用方式](portable/README.md)。

**本地复现**需要 Python 3.11 或 3.12 和 Arial 字体。仓库已提供[配置](examples/v5/request.json)和原始输入表。

```bash
git clone --branch v5.0.0 --depth 1 https://github.com/Helkooo-del/BioFigWink.git
cd BioFigWink
python -m pip install -r biofigwink/requirements.txt
python biofigwink/scripts/studio.py render examples/v5/request.json airway-output
```

<a href="examples/v5/Airway.svg"><img src="examples/v5/Airway.png" width="340" alt="四株细胞的配对表达量均上升"></a>

四株细胞的表达量均升高。程序将 SVG 中的 8 个端点与 GSE52778 数据表逐一核对。打开 `airway-output/figure.pdf` 即可查看结果。再次运行时请使用新的输出目录。[原始研究](https://doi.org/10.1371/journal.pone.0099625)

## 更多绘图示例

**植物气体交换**  细线代表单株植物，粗线代表组均值。在较高 CO₂ 浓度下，密西西比种群的两个处理组相差更大。

[![两个种群中对照组与冷处理组的光合响应](examples/v5/Uptake.png)](examples/v5/Uptake.svg)

**R 原生绘制纵向数据**  三组大鼠共用体重刻度，横轴保留实际测量间距。重新打开 R 对象后，逐项核对 176 条测量记录。

[![16 只大鼠在 11 个观测日的体重变化](examples/v5/Growth.png)](examples/v5/Growth.svg)

[复现本版图集](examples/v5/README.md) / [单细胞示例](examples/v3/README.md#kidney-cell-atlas) / [图文摘要](biofigwink/references/ga-review.md) / [往期实验图](examples/v4/README.md)

## 工作原理

[图型索引](biofigwink/references/view-index.json)涵盖 50 类任务和 153 种画法。遇到需要重新构图的问题时，助手可以使用[自由绘图接口](biofigwink/scripts/figure_book.py)，用独立计算的结果核对实际图层。新版重点分析的 41 篇论文来自项目已有的 [1,000 篇文献库](biofigwink/references/atlas.md)。

整篇论文可统一组别标识和颜色，修改一幅图时锁定已确认的其他图。R 和专业软件需要独立安装。详见 [v5 工作流](biofigwink/references/v5.md)、[软件接入](biofigwink/references/adapter.md)和[依赖说明](DEPENDENCIES.md)。

## 验证与适用范围

[![自动检查](https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml)

正式版在本机通过 296 项测试。程序能核对的内容取决于所选操作和已绑定的图层。投稿前请查看最终文件，确认科学解释和目标期刊要求。共享检查报告前，请检查路径和样本标识。

[技能入口](biofigwink/SKILL.md) / [构图与验收](biofigwink/references/visual-reasoning.md) / [期刊要求](biofigwink/references/journal-specs.md) / [更新记录](CHANGELOG.md) / [参与贡献](CONTRIBUTING.md) / [品牌](assets/brand/README.md) / [MIT 许可证](LICENSE)
