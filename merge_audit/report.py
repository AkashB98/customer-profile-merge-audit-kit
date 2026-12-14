"""Load a dataset, run match + survivorship + audit, render JSON / markdown."""
import json
from pathlib import Path
from .match import match
from .survivorship import build_golden
from .audit import audit

DEFAULT_CONFIG = {"source_priority": ["crm","billing","web"],
                  "attributes": {"full_name":"source-priority","email":"most-recent",
                                 "address":"most-recent","phone":"most-complete","dob":"source-priority"}}

def load_dataset(data_dir):
    d = Path(data_dir); records = []
    for name in ("crm","billing","web"):
        records += json.loads((d/f"{name}.json").read_text())
    truth = json.loads((d/"truth.json").read_text())
    cfg_path = d/"survivorship.json"
    config = json.loads(cfg_path.read_text()) if cfg_path.exists() else DEFAULT_CONFIG
    return records, truth, config

def run(data_dir):
    records, truth, config = load_dataset(data_dir)
    by_id = {r["record_id"]: r for r in records}
    clusters, edges = match(records)
    golden = build_golden(clusters, by_id, config, edges)
    result = audit(golden, truth)
    result["golden"] = golden
    return result

def to_markdown(result):
    s = result["scores"]; lines = ["# Merge audit report", "",
        f"- Golden records: {result['golden_count']} for {result['truth_people']} true people",
        f"- Merge precision: {s['precision']}  |  recall: {s['recall']}  (pairwise, vs truth file)",
        "", "## False merges (by name)"]
    for fm in result["false_merges"]:
        lines.append(f"- {fm['golden_id']}: {' + '.join(fm['names'])} — merged via {', '.join(fm['merge_rules'])}; records {', '.join(fm['member_record_ids'])}")
    if not result["false_merges"]: lines.append("- None")
    lines += ["", "## Missed merges"]
    for m in result["missed_merges"]:
        lines.append(f"- {m['person']} ({m['person_id']}) split across {', '.join(m['golden_ids'])}")
    if not result["missed_merges"]: lines.append("- None")
    lines += ["", "## Survivorship issues"]
    for x in result["survivorship_issues"]:
        lines.append(f"- {x['person']}: {x['kind']} on {x['golden_id']} — picked '{x['picked_value']}' instead of '{x['true_value']}'; causing rule: {x['causing_rule']} (from {x['source_record_id']})")
    if not result["survivorship_issues"]: lines.append("- None")
    lines += ["", "## Split recommendations (recommended only — NOT executed)"]
    for sp in result["split_recommendations"]:
        groups = "; ".join(f"{g['person']}: {', '.join(g['record_ids'])}" for g in sp["proposed_groups"])
        lines.append(f"- {sp['golden_id']}: RECOMMEND_SPLIT, executed={sp['executed']} — {sp['reason']}. Proposed: {groups}. Provenance trail: {', '.join(sp['provenance_trail'])}")
    if not result["split_recommendations"]: lines.append("- None")
    return "\n".join(lines) + "\n"
