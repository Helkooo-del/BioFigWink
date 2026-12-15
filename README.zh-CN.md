<p align="center">
  <img src="assets/brand/header-green-wink.png" width="392" alt="BioFigWink">
</p>
<p align="center">
  <a href="README.md">English</a>&nbsp;&nbsp;
  <a href="#快速开始">快速开始</a>&nbsp;&nbsp;
  <a href="examples/v3/README.md">真实数据图例</a>&nbsp;&nbsp;
  <a href="biofigwink/references/art-direction.md">绘图指南</a>&nbsp;&nbsp;
  <a href="assets/brand/README.zh-CN.md">品牌规范</a>&nbsp;&nbsp;
  <a href="LICENSE">MIT 许可</a>
</p>
<p align="center">
  <a href="https://github.com/Helkooo-del/BioFigWink/stargazers"><img src="https://img.shields.io/github/stars/Helkooo-del/BioFigWink?style=flat&amp;color=efba39&amp;label=stars" alt="GitHub 星标数"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases"><img src="https://img.shields.io/github/downloads/Helkooo-del/BioFigWink/total?style=flat&amp;color=56c68e&amp;label=downloads" alt="所有版本发布附件累计下载量"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/releases/latest"><img src="https://img.shields.io/github/v/release/Helkooo-del/BioFigWink?style=flat&amp;color=5d62ef&amp;label=release" alt="最新正式版本"></a>&nbsp;
  <a href="https://github.com/Helkooo-del/BioFigWink/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Helkooo-del/BioFigWink?style=flat&amp;color=78ad32&amp;label=license" alt="开源许可证"></a>
</p>

把数据、实验设计和你想回答的问题交给 AI。BioFigWink 帮助它选择图型、核对实验单位，并按论文栏宽交付 PNG、SVG、PDF 和图注。

[**v3.0.0**](https://github.com/Helkooo-del/BioFigWink/releases/tag/v3.0.0)　[技能包](https://github.com/Helkooo-del/BioFigWink/releases/download/v3.0.0/BioFigWink-3.0.0-skill.zip)　[中英文通用包](https://github.com/Helkooo-del/BioFigWink/releases/download/v3.0.0/BioFigWink-3.0.0-portable.zip)　[可编辑图集](https://github.com/Helkooo-del/BioFigWink/releases/download/v3.0.0/BioFigWink-3.0.0-Figures.zip)　[校验值](https://github.com/Helkooo-del/BioFigWink/releases/download/v3.0.0/SHA256SUMS.txt)

**同一批肾脏细胞核，怎样同时看清细胞类型、基因定位和标志物特异性？**

[![肾脏单核图谱、四个基因的表达定位与标志物矩阵](examples/v3/KidneyAtlas.png)](examples/v3/README.md#kidney-cell-atlas)

[Lake 等，Nature，2023](https://doi.org/10.1038/s41586-023-05769-3) 的 172,847 个细胞核分为 16 类。四张表达图保留同一套 UMAP 坐标。气泡面积表示检出比例，颜色表示包含零值的平均表达。

**从一个研究发现到图文摘要**

<img src="examples/v3/Overview.png" width="615" alt="人气道平滑肌细胞中 CRISPLD2 敲低与 IL6、IL8 表达">

图中只保留 [Himes 等](https://doi.org/10.1371/journal.pone.0099625) 的一项发现。在 IL-1β 刺激下，敲低 CRISPLD2 后，IL6 和 IL8 的 mRNA 诱导幅度高于非靶向对照。[查看证据和配置](biofigwink/references/overview-example)

[浏览 15 张示例图](examples/v3/README.md)　[按科研问题选图](biofigwink/references/release.md)　[查看图型索引](biofigwink/references/view-index.json)

## 快速开始

覆盖 50 类读图任务和 153 套方案，支持跨工具组图、最终字号回读和整篇论文局部改稿。[既有项目入口](biofigwink/references/pipeline.md)继续可用。

[技能入口](biofigwink/SKILL.md)　[通用指令](portable/README.md)　[运行依赖](DEPENDENCIES.md)

| 使用环境 | 使用方式 |
| --- | --- |
| Codex | 将仓库内的 [biofigwink](biofigwink/) 文件夹安装到技能目录。用 `$biofigwink` 调用，附上数据和问题。 |
| 其他 AI 助手 | 粘贴[精简版](portable/BioFigWink-Lite.zh.md)或上传[完整版](portable/BioFigWink-Universal.zh.md)。按助手的文件读取、看图和运行代码能力[选择用法](portable/README.md)。 |
| Python | 安装 Arial 字体后运行下方示例。输入数据和配置已包含在仓库中。 |

```bash
git clone https://github.com/Helkooo-del/BioFigWink.git
cd BioFigWink
python -m pip install -r biofigwink/requirements.txt
python biofigwink/scripts/doctor.py
python biofigwink/scripts/render.py examples/geo/paired-v3.json geo-output
python biofigwink/scripts/render.py biofigwink/references/overview-example/job.json abstract-output
```

打开 `geo-output/figure.pdf`，核对四组配对数据。输出目录还包含 PNG、可编辑 SVG、图注和检查报告。再次运行时请使用新的输出目录。

<details>
<summary>在 Codex 中安装技能</summary>

在仓库根目录运行适用于当前系统的命令。已有本地修改时先备份。

**macOS 或 Linux**

```bash
mkdir -p ~/.codex/skills
cp -R biofigwink ~/.codex/skills/
```

**Windows PowerShell**

```powershell
New-Item -ItemType Directory -Force "$HOME/.codex/skills" | Out-Null
Copy-Item -Recurse biofigwink "$HOME/.codex/skills/"
```

必要时重启 Codex。可用仓库中的[真实数据](examples/geo/GSE52778.csv)试试这条指令。

> $biofigwink 四个气道平滑肌细胞系分别在对照和地塞米松处理条件下测量了基因表达。请用 examples/geo/GSE52778.csv 展示各细胞系的 CRISPLD2 表达如何变化。

</details>

## 如何选择画法

同一批配对样本可以看原始水平，也可以看每个对象的变化量。对纵向数据，先确认时间间隔、实验单位与缺测，再决定展示个体轨迹、组均值或观测矩阵。[图型库](biofigwink/references/view-index.json)记录每个方案的输入条件和适用问题。153 个方案各用两份不同输入在本机运行，共 306 例。

[文献索引](biofigwink/references/atlas.md)收录 26 种期刊的 1,000 篇论文和 1,100 张整图的[分图阅读记录](biofigwink/references/readings.json)。其中 14 条已关联到具体绘图规则，1,044 条用于设计对照，42 条保留待核。公开库仅提供归纳和索引。

## 从一张图到整篇论文

![同一研究的发育时间、免疫印迹、表达和表型](examples/v3/Development.png)

这组图把同一项研究的原始条带、R 绘制的表达曲线和表型统计放到一起。调整配套图的宽度后，主图和冻结的补充图保持不变。[Brunner 等的原始数据](https://doi.org/10.5281/zenodo.20787133)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[配套图与补充图](examples/v3/README.md#companion-figure)

- [跨工具组图与改稿](biofigwink/references/release.md)支持带嵌入字体的 PDF、静态 SVG 及原始图像。跨工具拼版需另装 PyMuPDF。
- [Prism](biofigwink/references/prism.md) 可复核导回数值、轴名和模板残留。v3 实测中四对数据回读正确，图页因残留旧标签被拦截。
- [Origin](biofigwink/references/alpha2.md#origin) 已核对两份交接表的 62 个均值。原生执行需要有授权的 Origin 安装，本次未实测原生工程。

## 验证与适用范围

<a href="https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml"><img src="https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml/badge.svg?branch=main" alt="绘图检查"></a>

- **开发验证**　本次更新通过 205 项本地 Python 测试和 4 项离线指令检查。各平台结果见[持续集成记录](https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml)。[历次真实数据回放](benchmarks/real/README.md)记录了导出和改稿检查。
- **文献复核**　从不同期刊和图型中抽取 100 篇，由其他 AI 会话交叉复读。39 篇论文的 42 条记录有来源冲突或关键定义待核，已单独标记。采用前请核对原始分图。
- **首稿表现**　一次单人三题盲评发现，免疫荧光图仍可能出现多余的通道色块。交付前需按最终尺寸检查通道标注。该评测仅用于发现具体问题。[盲评方法](benchmarks/reader/README.zh-CN.md)
- **隐私与科研判断**　Python 绘图工具安装后可在本地运行。分享检查报告前请检查文件路径和样本标识。科学解释及最终审图由研究者确认。

[配置示例](examples/jobs/README.md)　[Python 工具](biofigwink/references/tools.md)　[期刊规范核对](biofigwink/references/journal-specs.md)　[依赖说明](DEPENDENCIES.md)　[更新记录](CHANGELOG.md)　[参与贡献](CONTRIBUTING.md)
