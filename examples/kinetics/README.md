# Where is the gap largest?

[中文说明](#中文说明)　[Plotting code](render.py)　[Source data documentation](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/Puromycin.html)

The question is how the difference in initial reaction rate between treated and untreated conditions changes with substrate concentration. A second panel makes the difference directly readable.

![Puromycin measurements and differences between condition means at 180 mm](kinetics-180.png)

**a** Points show all 23 readings. Lines join the means at six measured concentrations, preserving the unequal intervals. The highest untreated concentration has one reading. Each of the other 11 combinations has two. **b** The treated mean minus the untreated mean reaches its observed maximum of 45 counts/min/min at 0.56 ppm. Each condition was run once. There are no between-experiment error bars or fitted curves.

### Reproduce both widths

From the repository root, with Arial, R and the [Python requirements](../../biofigwink/requirements.txt) installed, run the following in an empty output location. The script checks the six concentrations, readings per condition and all six differences against the source example.

```bash
Rscript --vanilla -e "write.csv(datasets::Puromycin, 'Puromycin.csv', row.names=FALSE)"
python examples/kinetics/render.py Puromycin.csv kinetics-output
```

The [89 mm layout](kinetics-89.png) stacks the panels. The [180 mm layout](kinetics-180.png) puts them side by side. Both export PNG, SVG, PDF and a local check report. The data come from Treloar (1974) via R's `datasets::Puromycin`.

## 中文说明

同一组数据分别画成[单栏](kinetics-89.png)和[双栏](kinetics-180.png)。单栏上下排，双栏左右排，横轴保留真实浓度间距。

**a** 两种状态下共 23 次读数，折线连接各浓度的均值。最高浓度的未处理组只有一次读数，其余各组合均为两次。**b** 处理组均值减去未处理组均值，在已测浓度中差值最大的是 0.56 ppm，差值为 45 counts/min/min。每种状态各做了一次实验，因此没有绘制实验间误差棒。上面的命令会用 R 自带的公开数据复现两种版式。
