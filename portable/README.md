# BioFigWink 5.0.0 for chat, coding assistants and local models

Choose an entry point by the tools available in the session. The same model may have different access in another client. Copy the instructions into the current conversation or attach the file as project guidance. Attach a de-identified table and the question separately.

| Environment | Start here | What to ask for |
|---|---|---|
| Local Qwen or another short-context chat | [Lite 中文](BioFigWink-Lite.zh.md) or [Lite English](BioFigWink-Lite.en.md) | Send one comparison with column roles and a few rows. Confirm ID, order, units and missing values first. Then request one runnable script. |
| DeepSeek or another text model handling a long task | [Universal 中文](BioFigWink-Universal.zh.md) or [Universal English](BioFigWink-Universal.en.md) | Return a compact analysis contract followed by the script and checks. For JSON mode request only the specified fields. Send machine errors back with the locked contract. |
| ChatGPT, Claude, Gemini or another image-capable chat | Universal and a final-size proof if the client can inspect it | Ask for precise panel and label locations. Supply original calibration and crop coordinates independently. |
| Codex, Claude Code, Gemini CLI, Cursor or another coding host | Universal plus the [repository](https://github.com/Helkooo-del/BioFigWink) | Grant a project folder. Check dependencies and fonts, run locally, reopen exports, and return the exact command with artifacts. Use the installed skill when supported. |
| Structured local endpoint or unattended pipeline | [Four contract tasks](check.py) | Request plain JSON. Validate it locally before any rendering. Never run response text as code. |

These are routing suggestions. The test matrix covers Python on three operating systems. Qwen and DeepSeek have no recorded inference results for 1.0. No other model is rated. The package makes no model requests, downloads no weights and needs no API token.

## 中文使用方法

短对话用精简版，每次交付一项任务。长上下文用完整版，附上原始数据说明与期刊目标。能运行代码时，先核对环境和数据，再检查成图。仅能对话时，交付脚本和待核对事项。若切换助手，把相对路径、输入指纹、样本单位、条件顺序、颜色映射和图注一起交接。改稿时只改指定字段。

## Offline compatibility exercise

Run from this directory with Python 3.11 or later. Use `--lang zh` or `--lang en`. Each prompt combines Lite and a public case. Save one reply verbatim per task as UTF-8 JSON. Run each task in a new session. Record the exact model ID, host, context settings and tool access with the results. Keep failed attempts.

```bash
python check.py prompt paired --lang zh
python check.py score paired paired-reply.json
python check.py prompt field --lang en
python check.py prompt embedding --lang en
python check.py prompt trace --lang en
python check.py selftest
```

The self-test uses fixed reference answers and intentionally broken answers. Scores check the specified scientific fields only. They cannot assess execution, visual design or biological interpretation. See [case provenance](https://github.com/Helkooo-del/BioFigWink/tree/v1.0.0/benchmarks/real).
