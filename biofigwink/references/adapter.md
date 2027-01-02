# Native software adapters

For the R integration and current execution path, see the [v5 guide](v5.md). The interfaces below remain available for existing projects.

## Contract

Ask for the scientific comparison, study design and source material. The host constructs a request, inspects the available columns and records the actual software path. Static UI screenshots and file extensions alone cannot establish native execution. Read [the studio guide](studio.md) and run the CLI only with task-relevant input. A plain chat host can reason about the figure and provide scripts without claiming they ran.

Use a fresh working directory. Refuse untrusted callbacks and imported scripts. Never attach to a running commercial session. Pass typed values in JSON. A worker may open only the trusted intermediate it just generated. Record hashes, software version, source, parameters, output and stage. Require two different real inputs, an independent check and a damaged counterpart before advertising an adapter as tested. Keep the scope limited to the tested objects and environment.

## Adding a reader

Implement inspect, prepare, an optional execute stage and verify. Add a registry entry to doctor.py, a small public example and a failure case. Test column order, source identity, endpoint values, dimensions, labels and one silent failure specific to the application. Distinguish missing prerequisites, unsupported input, execution failure, incorrect output, numerical verification and author review. Preserve source and thresholds on every retry.

A minimal handoff for a CSV with the header x,y follows. Supply a researcher-approved source and units.

```json
{
 "version":4,
 "prompt":"How does measured current change over time?",
 "source":"T. Rebis et al., doi:10.5281/zenodo.22942809, Fig. 6A",
 "files":{"signal":"chrono.csv"},
 "backend":"matlab",
 "data":{"header_rows":1,"index":"x","names":["y"],"xlabel":"Time (s)","ylabel":"Current (uA)","gap":0.21}
}
```

Run `python scripts/studio.py plan request.json`, then `python scripts/studio.py render request.json handoff`. The latter prepares only. MATLAB execution uses `python scripts/source_bridge.py request.json NEW --execute`. Keep local data off public runners. For conventional charts use files.table and the column mappings in the studio guide. SVG/PNG export from an external label layer is an edited derivative.

## 参与贡献

报告问题时提供最少的脱敏材料。保留输入结构、设计、希望读者比较的对象、期望结果、程序实际行为、操作系统和版本。可用公开数据复现后再提交。移除患者标识、私有路径、访问令牌、商业模板和未授权图像。新增后端应逐项说明原生执行、重开、复算、故意破坏后的拦截情况和未测范围。项目维护者应在发布前复核许可、不同语言入口与示例是否一致。
