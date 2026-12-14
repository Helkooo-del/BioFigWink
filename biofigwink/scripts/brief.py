"""Review figure briefs before drawing. Build mode excludes internal checks and ideas.

Plain text matches are prompts for review, not judgments of scientific merit.
No networking or model call. Run "python brief.py --help" for usage.
"""

import argparse
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

# Look for common prescriptions in a coordinator's prose, not the data itself.
_PATTERNS = {
    "layout": (
        r"(?:单|双|多|两|[一二三四五六七八九\d]+)\s*(?:个|张)?\s*(?:面板|分图)"
        r"|(?:另[一作画加]|左右|上下)(?:个|张)?(?:面板|分图|定量图)"
        r"|\b(?:single|two|three|four|multi|\d+)[ -]panels?\b"
        r"|\b(?:left|right|second|separate|additional) panel\b"
    ),
    "numeric_labels": (
        r"(?:列出|印出|标出|标注|标明|写出|附上|列成|呈现|列全|列示)"
        r"[^。；\n]{0,42}?(?:在险人数|在险表|风险表|百分数|百分比|数值|原始值|精确值|小数|置信区间上下限)"
        r"|(?:曲线|面板|图)(?:下方|下部|旁边|内|上方)[^。；\n]{0,16}(?:表格|数字|人数表)"
        r"|\b(?:list|print|label|display|show|add|put|(?<!data )(?<!files )include)\b[^.;\n]{0,60}?"
        r"\b(?:numbers? at risk|risk table|percentages?|numeric values?|exact values?|decimal places?)\b"
    ),
    "sample_labels": (
        r"(?:图中|图上|逐[个只道]|每[个条道]|标[明注出]|列出)[^。；\n]{0,16}"
        r"(?:样本号|泳道号|小鼠编号|孔号|样本\s*ID|供者编号)"
        r"|\b(?:label|print|list|display|show)\b[^.;\n]{0,40}?"
        r"\b(?:sample|donor|mouse|lane|well|patient)\s+(?:IDs?|numbers?)\b"
    ),
    "treatment_labels": (
        r"(?:图[内上中]|行标|列标|组名)[^。；\n]{0,16}(?:浓度|剂量|ng/mL|μM|µM)"
        r"|\b(?:row|column|group|panel) labels?\b[^.;\n]{0,30}\b(?:dose|concentration|duration)s?\b"
    ),
    "plot_choice": (
        r"(?:必须|一律|统一|只能|指定|请用|采用|改成|画成|绘制)"
        r"[^。；，\n]{0,12}(?:柱状图|条形图|小提琴图|箱线图|饼图|森林图|热图|散点图)"
        r"|用点和区间表示|\b(?:use|draw|make|require)\b[^.;\n]{0,24}?"
        r"\b(?:bar chart|bar plot|violin plot|box plot|pie chart|forest plot|heatmap|scatter plot)s?\b"
    ),
}
RULES = {
    name: re.compile(pattern, re.IGNORECASE) for name, pattern in _PATTERNS.items()
}


def scan(text):
    """Return possible imposed choices with local context for human review."""
    return [
        {"line": i, "rule": rule, "match": m.group()}
        for i, line in enumerate(text.splitlines(), 1)
        for rule, pattern in RULES.items()
        for m in pattern.finditer(line)
    ]


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Expected nonempty text in {name}")
    return value.strip()


def validate(spec):
    allowed = {
        "question",
        "structure",
        "meaning",
        "experiment",
        "significance",
        "evidence",
        "delivery",
        "fixed",
        "checks",
        "ideas",
        "watch",
    }
    if not isinstance(spec, dict) or set(spec) - allowed:
        raise ValueError("Unknown brief fields or invalid format")
    if any(k in spec for k in ("structure","meaning","experiment","significance")) and (
        "evidence" in spec or "delivery" in spec
    ):
        raise ValueError("Keep delivery settings separate from the scientific brief")
    for key in ("fixed", "checks", "ideas", "watch"):
        if not isinstance(spec.get(key, []), list):
            raise TypeError(f"Expected a list in {key}")
        if key != "fixed":
            for value in spec.get(key, []):
                _text(value, key)


def build(spec):
    """Return the worker text only. Never concatenate the entire plan into a prompt."""
    validate(spec)
    simple = any(k in spec for k in ("structure","meaning","experiment","significance"))
    fields = (
        ("structure", "meaning", "question")
        if simple
        else ("question", "evidence", "delivery")
    )
    if "experiment" in spec or "significance" in spec:
        fields = [k for k in ("structure","meaning","experiment","question","significance")
                  if k in spec or k in ("structure","question")]
    parts = [_text(spec.get(k), k) for k in fields]
    issues = scan("\n\n".join(parts))
    if issues:
        rules = ", ".join(sorted({i["rule"] for i in issues}))
        raise ValueError(
            f"Review unsourced design choices in the public text ({rules})"
        )
    for entry in spec.get("fixed", []):
        if not isinstance(entry, dict) or set(entry) != {"source", "basis", "text"}:
            raise ValueError("Each fixed requirement needs source, basis and text")
        if entry["source"] not in ("user", "project", "journal", "integrity"):
            raise ValueError("Model preferences are not fixed requirements")
        _text(entry["basis"], "basis")
        parts.append(_text(entry["text"], "text"))
    return "\n\n".join(parts) + "\n"


def _normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def review_svg(spec, path):
    """Find review terms in editable text. Do not infer visibility or edit the art."""
    validate(spec)
    if not spec.get("watch"):
        raise ValueError("Provide watch terms for SVG review")
    root = ET.parse(path).getroot()
    if root.tag.rsplit("}", 1)[-1] != "svg":
        raise ValueError("Expected SVG")
    labels = [
        _normalize("".join(el.itertext()))
        for el in root.iter()
        if el.tag.rsplit("}", 1)[-1] == "text"
    ]
    if not any(labels):
        raise ValueError("No editable text. Inspect the rendered figure manually")
    matches = []
    for original in spec["watch"]:
        term = _normalize(original)
        # Avoid matching numeric fragments, e.g. 5 in 15, 5.1 or 0.5.
        left = r"(?<!\d[.,])(?<!\d)" if term[0].isdigit() else r"(?<![a-z])"
        right = r"(?!\d|[.,]\d)" if term[-1].isdigit() else r"(?![a-z])"
        rx = re.compile(left + re.escape(term) + right)
        count = sum(bool(rx.search(label)) for label in labels)
        if count:
            matches.append({"term": original, "text_nodes": count})
    return matches


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 draft text or JSON plan")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--build",
        type=Path,
        metavar="NEW_FILE",
        help="Build a new worker brief from a JSON plan",
    )
    mode.add_argument(
        "--svg",
        type=Path,
        help="Review editable SVG text against watch terms in a JSON plan",
    )
    args = parser.parse_args(argv)
    try:
        raw = args.input.read_text(encoding="utf-8-sig")
        if args.build is None:
            issues = (
                scan(raw) if args.svg is None else review_svg(json.loads(raw), args.svg)
            )
            print(json.dumps(issues, ensure_ascii=False, indent=2))
            return int(bool(issues))
        content = build(json.loads(raw))
        with args.build.open("x", encoding="utf-8", newline="\n") as out:
            out.write(content)
        return 0
    except (OSError, ValueError, TypeError, ET.ParseError) as exc:
        print(f"Brief review failed. {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
