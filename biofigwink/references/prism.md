# 用 GraphPad Prism 生成并核对图形

Windows 环境先核对本机授权安装、版本和项目类型。用户要求 Prism 或已有适配模板的常规统计图，优先运行原生 Prism。缺少应用、合适模板或存在打开中的 Prism 会话时保存已有工作，说明具体限制。需要桌面调整时以用户项目副本为准。可先用其他栈出参考版并明确引擎。不要把近似风格说成原生输出。

## 准备与运行

- [prism.py](../scripts/prism.py) 使用 Windows 外部脚本接口，依赖 Python 标准库和另行安装的 GraphPad Prism。用 --exe 传入本机 Prism 程序，--project 为可信的项目或模板，--dest 传入新的 ASCII 临时目录。先确认数据表和图页、图与数据的关联、样本层级、单位及轴范围。软件、许可证和模板均由使用者另行提供。
- 省略 --source 时可直接导出现有项目图页。默认导入带两个英文表头、每行一个完整配对的 TSV。先按真实 ID 配对并保存映射。独立样本使用 --independent 和等长数值列，勿补齐不等长的组。必须选择匹配项目。出现 hold_for_template_review 时暂停交付，检查旧统计表、量纲、坐标和图注。
- 指定新数据或换色时只处理副本，保存 figure.prism 后重新打开。导入模式逐行核对读回的各列数据与表头。可选 --scheme 指定本机已有的颜色方案，不指定则保留模板配色。只接受简短 ASCII 方案名。对照原生 SVG、图例与实际颜色，不根据参数推断渲染成功。

```powershell
python scripts/prism.py --exe "$PrismExe" --project "$Template" --source "$Pairs" --dest "$RunDir" --sheet 1 --graph 1
```

使用原生导出 figure.svg、figure.pdf 和 figure.png。确认运行日志、版本、项目哈希、输出时间、文字、点数、单位、每条连线与裁切。原生 PNG 的 DPI 取决于 Prism 的设置，如需 600 dpi 另从矢量图渲染并说明。Prism 可能保留写死的旧标题或药物名，若图页与新数据不符，即使数值回读成功也必须修正并重新导出。复查项目中隐藏的数据表、旧结果、文件路径和身份信息，禁止把模板或含私人信息的工程自动打包公开。

若检测到超时，检查本次 PID、运行目录与日志，不强制关闭其他 Prism 会话。来源明确且可修时修正后用新目录重试。使用 Prism 10.6 Windows 实测过两列配对、保留原色及 Pearl；其他版本和复杂表型按实际结果核验。

[GraphPad 脚本入口](https://www.graphpad.com/guides/prism/10/user-guide/launching_a_prism_script_from_outside_prism_%28windows%29.htm)　[内置配色](https://www.graphpad.com/support/faq/prism-color-schemes/)
