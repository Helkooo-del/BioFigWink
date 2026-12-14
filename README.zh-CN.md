# BioFigWink

[English](README.md)　[示例与复现说明](examples/README.md)　[MIT 许可证](LICENSE)

一套面向生命科学研究者的 Codex 科研绘图技能和 Python 工具。从原始观测与实验设计出发，选择图型、排列证据、检查成图，导出可编辑的 PDF、SVG 和高清 PNG。

![单细胞转录组示例](examples/singlecell.png)

**单细胞转录组**　模拟 3,600 个细胞和 120 个基因。UMAP、气泡图和四张表达图来自同一计数矩阵。细胞身份来自模拟设定。点面积表示检出比例，颜色表示平均对数归一化表达量。

## 真实数据实例

![GEO 配对数据对照](examples/geo.png)

GSE52778 中 4 个气道平滑肌细胞系的 8 个样本。左图由 Prism 10.6 原生导出，右图用 Python 独立绘制。两者使用相同 CPM 和纵轴范围，保留三个接近的对照值。查看[基因计数与复现说明](examples/geo/README.md)以及 [Prism 调用说明](biofigwink/references/prism.md)。Prism 需另行安装并使用合适的项目模板。

## 安装

在独立 Python 环境中运行，推荐 Python 3.12。

```bash
git clone https://github.com/Helkooo-del/BioFigWink.git
cd BioFigWink
python -m pip install -r biofigwink/requirements.txt
```

将内层 biofigwink 文件夹复制到本地 Codex 技能目录。Windows PowerShell 默认位置如下。已有同名自定义版本时先单独备份。

```powershell
New-Item -ItemType Directory -Force "$HOME/.codex/skills" | Out-Null
Copy-Item -Recurse biofigwink "$HOME/.codex/skills/"
```

macOS 和 Linux 可用 `mkdir -p ~/.codex/skills && cp -R biofigwink ~/.codex/skills/`。需要时重新启动 Codex。尝试以下指令。

> $biofigwink 请用 examples/synthetic.csv 画配对数据，按 id 匹配处理前后观测。保留每个样本的原始水平和变化方向，按 85 mm 栏宽比较方案，核对数据后交付成图和源码。

## 生命科学示例

以下示例均为程序模拟。数值和图像仅用于演示图形设计及数据核对。

### 免疫学

![模拟流式细胞术](examples/flow.png)

左侧为第一对样本在 CD3+ 父群中的 CD4 与 CD8 四象限分布，右侧为 8 对样本中 CD8 单阳性细胞占父群的百分比。每个条件每个样本模拟 6,500 个事件。

### 细胞生物学

![模拟荧光与核质比](examples/imaging.png)

左侧为第一对模拟视野，青色为 DNA，红色为报告信号，白色标尺代表模拟空间中的 10 μm。右侧每个点代表一个视野中 12 个细胞核质比的中位数。共 6 对视野，配对单位为模拟样本。

### 生物传感器

![模拟传感器数据](examples/sensor.png)

六支传感器的时间响应、平台电流、各传感器相对同浓度均值的偏差，以及浓度从 0 升至 40 μM 的电流变化。

### 配对数据的两种画法

<img src="examples/paired.png" width="47%" alt="配对水平"><img src="examples/changes.png" width="47%" alt="配对变化量">

左图保留原始水平和个体变化方向，右图更容易定位唯一下降的样本。

## 离线复现

从仓库根目录运行。每次使用空输出目录。首次计算 UMAP 需等待编译。

```bash
python -m unittest discover -s biofigwink/tests -v
python biofigwink/scripts/demo.py demo-pairs
python examples/gallery.py demo-output/gallery
python -m pip install -r examples/requirements.txt
python examples/biology.py demo-output/biology
```

[工具接口](biofigwink/references/tools.md)　[选图方法](biofigwink/references/data-design.md)　[视觉复核](biofigwink/references/review.md)

数值脚本可以独立运行。由助手查阅文献时需要相应访问权限。自动检测提供疑点，实验单位、证据强度和最终版面仍需复核。公开质检记录前请移除本地路径和敏感标签。
