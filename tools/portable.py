"""Build standalone chat prompts from the skill's two language editions."""

import argparse
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root / "portable"


def generate(check=False):
    for lang in ("en", "zh"):
        src = root / "biofigwink" / "references" / f"portable.{lang}.md"
        full = src.read_text(encoding="utf-8").strip()
        lite, sep, rest = full.partition("\n## ")
        if not sep or not rest:
            raise ValueError(f"Missing full section in {src}")
        for kind, content in (("Universal", full), ("Lite", lite)):
            file = out / f"BioFigWink-{kind}.{lang}.md"
            expected = content.strip() + "\n"
            if check:
                if file.read_text(encoding="utf-8") != expected:
                    raise SystemExit(f"Outdated {file.name}")
            else:
                out.mkdir(exist_ok=True)
                file.write_text(expected, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
