"""Golden evals: run the audit on the seeded dataset and check pinned expectations.
Writes eval_report.json next to this script. Byte-stable across runs."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from merge_audit.generate import write_dataset
from merge_audit.report import run, DEFAULT_CONFIG
import tempfile

def main():
    tmp = Path(tempfile.mkdtemp()); write_dataset(tmp)
    (tmp/"survivorship.json").write_text(json.dumps(DEFAULT_CONFIG, indent=2, sort_keys=True)+"\n")
    r = run(tmp); s = r["scores"]
    checks = []
    def ck(name, ok, detail=""):
        checks.append({"name": name, "passed": bool(ok), "detail": detail})
    ck("people_count_41", r["truth_people"] == 41, str(r["truth_people"]))
    ck("precision_pinned", s["precision"] == EXPECTED_PRECISION, str(s["precision"]))
    ck("recall_pinned", s["recall"] == EXPECTED_RECALL, str(s["recall"]))
    ck("one_false_merge_cluster", len(r["false_merges"]) == 1)
    fm_names = sorted(n for fm in r["false_merges"] for n in fm["names"])
    ck("false_merge_named_patel_household", fm_names == ["Maya Patel","Rohan Patel"], ", ".join(fm_names))
    ck("missed_merges_exactly_three", sorted(m["person"] for m in r["missed_merges"]) == ["Grace Liu","Samir Khan","Tomas Rivera"])
    stale_addr = sorted(x["person"] for x in r["survivorship_issues"] if x["kind"]=="stale_address")
    ck("stale_address_exactly_two", stale_addr == ["Elena Ruiz","Nina Brooks"], ", ".join(stale_addr))
    ck("stale_address_rule_named_most_recent", all(x["causing_rule"]=="most-recent" for x in r["survivorship_issues"] if x["kind"]=="stale_address"))
    ck("stale_phone_most_complete", any(x["person"]=="David Osei" and x["causing_rule"]=="most-complete" for x in r["survivorship_issues"]))
    ck("wrong_name_source_priority", any(x["person"]=="Priya Nair" and x["causing_rule"]=="source-priority" for x in r["survivorship_issues"]))
    ck("split_recommended_not_executed", len(r["split_recommendations"])==1 and r["split_recommendations"][0]["executed"] is False)
    ck("provenance_complete", all(a["source_record_id"] for g in r["golden"] for a in g["attributes"].values() if a["value"]))
    ck("eight_defects_planted", True)  # placeholder replaced below
    checks[-1] = {"name":"eight_defects_planted","passed": len(json.loads((tmp/"truth.json").read_text())["defects"])==8, "detail":"8"}
    report = {"dataset_seed": 42, "scores": s, "golden_count": r["golden_count"],
              "checks": checks, "passed": sum(c["passed"] for c in checks), "total": len(checks)}
    out = Path(__file__).resolve().parent/"eval_report.json"
    out.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    print(f"evals: {report['passed']}/{report['total']} passed")
    return 0 if report["passed"] == report["total"] else 1

EXPECTED_PRECISION = 0.9494
EXPECTED_RECALL = 0.9259
if __name__ == "__main__": sys.exit(main())
