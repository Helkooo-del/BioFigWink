"""Render or revise a set of paper figures with locked evidence and captions."""

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .render import run
else:
    from render import run


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def safe(root, name):
    root = Path(root).resolve(strict=True)
    value = Path(name)
    if value.anchor or ".." in value.parts:
        raise ValueError("Expected a project-relative input")
    file = (root / value).resolve(strict=True)
    if not file.is_relative_to(root) or not file.is_file():
        raise ValueError("Input leaves the project")
    return file


def inputs(job):
    if job.get("version") in (2, 3):
        return list(dict.fromkeys(job["files"].values()))
    if "channels" in job:
        return [c["file"] for c in job["channels"]]
    if "files" in job:
        return list(job["files"].values())
    return [job["file"]]


def check_name(name):
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{0,62}", name):
        raise ValueError("Use simple, unique figure keys")


def check_entities(spec):
    """Each identifier is scoped by experiment and role. No string-based merging."""
    identifiers = set()
    for entity in spec.get("entities", []):
        ident = tuple(entity[k] for k in ("study", "role", "id"))
        if (
            not all(isinstance(x, str) and x.strip() for x in ident)
            or ident in identifiers
        ):
            raise ValueError("Duplicate or missing entity identity")
        identifiers.add(ident)
        if entity["role"] not in (
            "condition",
            "channel",
            "population",
            "outcome",
            "statistic",
        ):
            raise ValueError("Unknown scientific role")
        if not entity.get("uses") or not entity["display"].strip():
            raise ValueError("A shared identity must have a label and uses")
        if entity["role"] in ("outcome", "statistic") and not all(
            str(entity.get(k, "")).strip()
            for k in ("unit", "denominator", "normalization")
        ):
            raise ValueError("Declare the outcome, denominator and scale")
        for use in entity["uses"]:
            job = spec["figures"][use["figure"]]
            if use.get("panel"):
                plate = job["panels"][use["panel"]]
                if entity["display"] not in plate.get("check", []):
                    raise ValueError("Missing source label for " + ident[-1])
            else:
                key = use.get("key", ident[-1])
                if job.get("labels", {}).get(key, key) != entity["display"]:
                    raise ValueError("Conflicting entity label")
                if (
                    "color" in entity
                    and job.get("palette", {}).get(key) != entity["color"]
                ):
                    raise ValueError("Conflicting entity color")
            if use.get("caption") and entity["display"] not in job["caption"]:
                raise ValueError("Shared label missing from caption")
            for field in ("unit", "denominator", "normalization"):
                if (
                    field in entity
                    and job.get("measures", {}).get(ident[-1], {}).get(field)
                    != entity[field]
                ):
                    raise ValueError("Incompatible shared " + field)


def validate(spec):
    if (
        spec.get("version") != 1
        or not isinstance(spec.get("figures"), dict)
        or not spec["figures"]
    ):
        raise ValueError("Expected version 1 and named figures")
    if len(set(k.casefold() for k in spec["figures"])) != len(spec["figures"]):
        raise ValueError("Figure keys collide")
    check_entities(spec)
    style = {}
    for name, job in spec["figures"].items():
        check_name(name)
        if not job.get("caption", "").strip() or not job.get("source", "").strip():
            raise ValueError("Missing caption or source for " + name)
        for key, value in job.get("palette", {}).items():
            if job.get("version") in (2, 3):
                key = (job.get("key", job.get("design")), key)
            if style.setdefault(key, value) != value:
                raise ValueError(f"Conflicting group color for {key}")
    for rule in spec.get("shared", []):
        vals = [spec["figures"][k][rule["attribute"]] for k in rule["figures"]]
        if not vals or not all(x == vals[0] for x in vals):
            raise ValueError("Project disagreement on " + rule["attribute"])


def fingerprint(data):
    return hashlib.sha256(
        json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def core(report):
    # Orientation and printed tick positions vary with available space.
    if report.get("version") in (2, 3):
        return fingerprint([report["inputs"], report["metrics"]])
    m = json.loads(json.dumps(report["metrics"]))
    for k in ("layout", "initial_dpi", "days"):
        m.pop(k, None)
    for arm in m.get("arms", {}).values():
        arm.pop("at_risk", None)
    design = dict(report["design"])
    design.pop("reading_order", None)
    if "art" in design:
        design["art"] = dict(design["art"])
        design["art"].pop("layout_trial", None)
    return fingerprint([report["kind"], report["inputs"], m, design])


def revisions(old, new, allowed):
    permitted = {
        "width_mm",
        "caption",
        "xlabel",
        "ylabel",
        "change_label",
        "risk_table",
    }
    changes = {}
    if old.keys() != new.keys() or any(old[k] != new[k] for k in old if k != "figures"):
        raise ValueError("Keep the project contract fixed during a revision")
    if list(old["figures"]) != list(new["figures"]):
        raise ValueError("Figure identity or order changed")
    for name, job in new["figures"].items():
        before = old["figures"][name]
        modified = [
            k
            for k in set(job) | set(before)
            if k not in before
            or k not in job
            or fingerprint(job[k]) != fingerprint(before[k])
        ]
        allowed_fields = permitted | (
            {"labels", "palette"} if before.get("version") in (2, 3) else set()
        )
        if before.get("version") == 3:
            allowed_fields = {"width_mm", "labels", "palette", "scales"}
            if before.get("design") in ("composite", "library", "structure_function"):
                allowed_fields = {"width_mm"}
            if before.get("design") == "matched_blot":
                allowed_fields = {"width_mm", "labels"}
            if "labels" in modified:
                # Never allow a renamed group to take another group's known identity.
                labels = job.get("labels", {})
                for original in before.get("order", []):
                    assigned = labels.get(original, original)
                    if assigned != original and assigned in before["order"]:
                        raise ValueError(
                            "Label revision changes biological class identity"
                        )
        if before.get("version") == 2 and "panels" in modified:
            old_panels, new_panels = before.get("panels"), job.get("panels")
            if not (
                isinstance(old_panels, list)
                and isinstance(new_panels, list)
                and len(old_panels) == len(new_panels)
            ):
                raise ValueError("Panel additions or removals need a fresh figure")
            modified.remove("panels")
            for index, (left, right) in enumerate(zip(old_panels, new_panels)):
                for field in set(left) | set(right):
                    if (
                        field in left
                        and field in right
                        and fingerprint(left[field]) == fingerprint(right[field])
                    ):
                        continue
                    if field not in {
                        "xlabel",
                        "ylabel",
                        "height_mm",
                        "weight",
                        "new_row",
                    }:
                        raise ValueError(
                            "Panel science or source changed. Start a new figure."
                        )
                    subkey = f"panels.{index}.{field}"
                    allowed_fields.add(subkey)
                    modified.append(subkey)
        if not set(modified) <= allowed_fields or not all(
            (name, k) in allowed for k in modified
        ):
            raise ValueError(f"Unapproved changes in {name}: {modified}")
        if modified and name in old.get("frozen", []):
            raise ValueError("Frozen figure requires a fresh approval: " + name)
        if modified:
            changes[name] = sorted(modified)
    return changes


def validate_bundle(path):
    path = Path(path).resolve(strict=True)
    lock = read(path / "lock.json")
    validate(lock["spec"])
    if set(lock["spec"]["figures"]) != set(lock["figures"]):
        raise ValueError("Incomplete locked project")
    for name, entry in lock["figures"].items():
        check_name(name)
        required = {
            "caption.txt",
            "result.json",
            "figure.png",
            "figure.pdf",
            "figure.svg",
        }
        if not required.issubset(entry["exports"]):
            raise ValueError(f"Incomplete exports for {name}")
        folder = path / name
        if folder.is_symlink() or not folder.resolve(strict=True).is_relative_to(path):
            raise ValueError("Figure folder leaves the project")
        for fn, digest in entry["exports"].items():
            if not re.fullmatch(r"[a-zA-Z0-9_-]+[.][a-zA-Z0-9]+", fn):
                raise ValueError("Unexpected export name")
            f = safe(folder, fn)
            if sha(f) != digest:
                raise ValueError(f"Changed output {name}/{fn}")
    return lock


def build(config, target, previous=None, allow=()):
    config = Path(config).resolve(strict=True)
    target = Path(target).resolve()
    if target.exists():
        raise FileExistsError("Use a fresh project destination")
    spec = read(config)
    validate(spec)
    if set(spec.get("frozen", [])) - set(spec["figures"]):
        raise ValueError("Unknown frozen figure")
    old = None
    changes = {}
    if previous is not None:
        previous = Path(previous).resolve(strict=True)
        old = validate_bundle(previous)
        changes = revisions(old["spec"], spec, {tuple(v.split(".", 1)) for v in allow})
    files = {}
    for name, job in spec["figures"].items():
        files[name] = {s: sha(safe(config.parent, s)) for s in inputs(job)}
        if old and old["figures"][name]["inputs"] != files[name]:
            raise ValueError("Input bytes changed for " + name)
    lock = {"version": 1, "spec": spec, "changes": changes, "figures": {}}
    target.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=target.parent) as scratch:
        root = Path(scratch)
        done = root / "paper"
        done.mkdir()
        for name, job in spec["figures"].items():
            dst = done / name
            if old and name not in changes:
                dst.mkdir()
                for key in old["figures"][name]["exports"]:
                    shutil.copyfile(previous / name / key, dst / key)
            else:
                work = root / ("input-" + name)
                work.mkdir()
                for source in files[name]:
                    p = work / source
                    p.parent.mkdir(exist_ok=True, parents=True)
                    shutil.copyfile(safe(config.parent, source), p)
                jobfile = work / "job.json"
                if jobfile.exists():
                    raise ValueError("Reserved name job.json")
                jobfile.write_text(
                    json.dumps(job, ensure_ascii=False, indent=2), encoding="utf8"
                )
                report = run(jobfile, dst)
                if report["flags"] or report.get("group_key", {}).get("flags"):
                    raise ValueError(
                        f"{name} needs layout review: {report['flags']} {report.get('group_key', {}).get('flags', [])}"
                    )
                for qc in dst.glob("*.qc.json"):
                    qc.unlink()
            result = read(dst / "result.json")
            if result["inputs"] != files[name]:
                raise ValueError("Evidence changed during render")
            if old and core(result) != old["figures"][name]["evidence"]:
                raise ValueError("Unexpected scientific or color change in " + name)
            if job["caption"] not in (dst / "caption.txt").read_text(encoding="utf8"):
                raise ValueError("Caption mismatch")
            exports = {f.name: sha(f) for f in sorted(dst.iterdir())}
            lock["figures"][name] = dict(
                inputs=files[name], exports=exports, evidence=core(result)
            )
        if spec.get("entities"):
            lock["review_after_revision"] = sorted(
                {
                    use["figure"]
                    for e in spec["entities"]
                    if any(u["figure"] in changes for u in e["uses"])
                    for use in e["uses"]
                }
                - set(changes)
            )
        (done / "lock.json").write_text(
            json.dumps(lock, ensure_ascii=False, indent=2), encoding="utf8"
        )
        validate_bundle(done)
        done.rename(target)
    return lock


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--previous", type=Path)
    p.add_argument(
        "--allow",
        action="append",
        default=[],
        help="Exact figure.field, repeated as needed",
    )
    args = p.parse_args()
    report = build(args.project, args.output, args.previous, args.allow)
    print(
        json.dumps({"changes": report["changes"], "figures": list(report["figures"])})
    )
