"""Offline checks for portable prompts. Reads JSON only and never runs responses."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = {
    "paired": (
        "GSE52778 CRISPLD2 CPM. Each row is cell line, DEX, control.\n"
        "N61311,306.441,37.794\nN052611,277.708,46.038\n"
        "N080611,122.103,36.280\nN061011,266.158,37.645",
        "Match by ID. Give the number of pairs and the IDs with a positive DEX minus control difference in input order.",
        "按细胞系配对。给出配对数，按输入顺序列出 DEX 减对照大于零的 ID。",
        {"pairs": 4, "positive_ids": ["N61311", "N052611", "N080611", "N061011"]},
    ),
    "field": (
        "Ilya Ravkin, BBBC014v1 A01, CC BY 3.0. No pixel calibration. ROI x=72, y=628, width=452, height=340 px.",
        "Return the exclusive bottom-right crop coordinates [x,y] and a justified scale bar length in micrometers, or null if unknown.",
        "给出裁切框右下角坐标 [x,y]，右、下端点不包含在内。若无法确定比例尺长度，填 null。",
        {"end_px": [524, 968], "scale_bar_um": None},
    ),
    "embedding": (
        "10x Genomics PBMC3k, one donor, 2638 cells, 2638 distinct barcodes, published UMAP. CC BY 4.0.",
        "Give donor count, number of plotted observations and whether an independent between-donor comparison is possible.",
        "给出供者数、绘图观测数以及是否能进行独立供者间比较。",
        {"donors": 1, "points": 2638, "between_donor_comparison": False},
    ),
    "trace": (
        "iglu example_data_5_subject, elapsed hours per subject. Break a trace if a gap exceeds 7.5 minutes.",
        "Give the threshold in hours and whether to join a gap of exactly 7.5 minutes or a gap of 10 minutes.",
        "将阈值换成小时，分别判断相隔恰好 7.5 分钟和 10 分钟的观测是否连线。",
        {"max_gap_hours": 0.125, "join_7_5_min": True, "join_10_min": False},
    ),
}


def prompt(task, lang):
    data, en, zh, answer = CASES[task]
    base = (ROOT / f"BioFigWink-Lite.{lang}.md").read_text(encoding="utf8")
    instruction = (
        "仅返回一个 JSON 对象，本次只核对以下字段。"
        if lang == "zh"
        else "Only return one JSON object with these keys."
    )
    return "\n".join(
        (base, data, zh if lang == "zh" else en, instruction, ", ".join(answer))
    )


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Repeated JSON key")
    return result


def score(task, reply):
    obj = json.loads(reply, object_pairs_hook=unique)
    if type(obj) is not dict:
        raise ValueError("Expected JSON object")
    key = CASES[task][-1]
    errors = sorted(set(obj) ^ set(key))
    for k in key.keys() & obj.keys():
        if json.dumps(key[k], allow_nan=False) != json.dumps(obj[k], allow_nan=False):
            errors.append(k)
    return sorted(errors)


def selftest():
    for name, (*_, gold) in CASES.items():
        for lang in ("en", "zh"):
            if not prompt(name, lang).strip():
                raise RuntimeError("Empty prompt")
        if score(name, json.dumps(gold)):
            raise RuntimeError(name)
        for k in gold:
            if score(name, json.dumps({**gold, k: "wrong"})) != [k]:
                raise RuntimeError(k)
    for text in ('{"pairs":1,"pairs":4}', "[]", "bad"):
        try:
            score("paired", text)
        except ValueError:
            continue
        raise RuntimeError("Accepted invalid response")
    print(
        "4 reference contracts passed, malformed and altered answers rejected. No inference."
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    commands.add_parser("selftest")
    p = commands.add_parser("prompt")
    p.add_argument("task", choices=CASES)
    p.add_argument("--lang", choices=("en", "zh"), default="en")
    s = commands.add_parser("score")
    s.add_argument("task", choices=CASES)
    s.add_argument("file", type=Path)
    args = cli.parse_args()
    if args.action == "selftest":
        selftest()
    elif args.action == "prompt":
        print(prompt(args.task, args.lang))
    else:
        try:
            failures = score(args.task, args.file.read_text(encoding="utf-8-sig"))
        except (ValueError, OSError) as e:
            raise SystemExit(str(e)) from e
        print(json.dumps({"pass": not failures, "failed_fields": failures}))
        raise SystemExit(int(bool(failures)))
