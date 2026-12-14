"""CLI: demo | check | report | generate."""
import argparse, json, sys, tempfile
from pathlib import Path
from .generate import write_dataset
from .report import run, to_markdown, DEFAULT_CONFIG

def _ensure_sample(base):
    d = Path(base)
    if not (d/"truth.json").exists():
        write_dataset(d)
        (d/"survivorship.json").write_text(json.dumps(DEFAULT_CONFIG, indent=2, sort_keys=True)+"\n")
    return d

def main(argv=None):
    ap = argparse.ArgumentParser(prog="merge_audit")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("demo","check","report"):
        p = sub.add_parser(name); p.add_argument("--data", default="data/sample"); p.add_argument("--out", default="")
    p = sub.add_parser("generate"); p.add_argument("--out", default="data/sample"); p.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)
    if args.cmd == "generate":
        write_dataset(args.out, args.seed)
        (Path(args.out)/"survivorship.json").write_text(json.dumps(DEFAULT_CONFIG, indent=2, sort_keys=True)+"\n")
        print(f"generated dataset in {args.out}"); return 0
    data = _ensure_sample(args.data)
    result = run(data)
    if args.cmd == "demo":
        print(to_markdown(result)); return 0
    if args.cmd == "report":
        out = Path(args.out) if args.out else Path("out"); out.mkdir(parents=True, exist_ok=True)
        (out/"audit_report.md").write_text(to_markdown(result))
        payload = {k: v for k, v in result.items() if k != "golden"}
        payload["golden"] = result["golden"]
        (out/"audit_report.json").write_text(json.dumps(payload, indent=2, sort_keys=True)+"\n")
        print(f"wrote {out}/audit_report.md and audit_report.json"); return 0
    if args.cmd == "check":
        bad = len(result["false_merges"]) + len(result["missed_merges"]) + len(result["survivorship_issues"])
        print(to_markdown(result))
        print(f"CHECK: {'FAIL' if bad else 'PASS'} ({bad} audit findings)")
        return 1 if bad else 0
    return 2

if __name__ == "__main__":
    sys.exit(main())
