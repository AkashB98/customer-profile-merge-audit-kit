"""Survivorship: pick each golden attribute from member records per a declared rule.

Rules: most-recent (max updated_at), source-priority (config order),
most-complete (fewest empty fields, tie-break most-recent).
Every pick records the source record and the rule that made it.
"""
FIELDS = ["full_name","email","address","phone","dob"]

def _completeness(r):
    return sum(1 for f in FIELDS if str(r.get(f,"")).strip())

def pick(records, field, rule, source_priority):
    cands = [r for r in records if str(r.get(field,"")).strip()]
    if not cands: return {"value": "", "source_record_id": None, "rule": rule}
    if rule == "most-recent":
        chosen = max(cands, key=lambda r: (r["updated_at"], r["record_id"]))
    elif rule == "source-priority":
        rank = {s: i for i, s in enumerate(source_priority)}
        chosen = min(cands, key=lambda r: (rank.get(r["source"], 99), r["record_id"]))
    elif rule == "most-complete":
        chosen = max(cands, key=lambda r: (_completeness(r), r["updated_at"], r["record_id"]))
    else:
        raise ValueError(f"unknown survivorship rule: {rule}")
    return {"value": chosen[field], "source_record_id": chosen["record_id"], "rule": rule}

def build_golden(clusters, by_id, config, edges):
    rules_used = {}
    for e in edges:
        for rid in e["records"]: rules_used.setdefault(rid, set()).add(e["rule"])
    golden = []
    for i, ids in enumerate(clusters, 1):
        recs = [by_id[r] for r in ids]
        attrs = {f: pick(recs, f, config["attributes"][f], config.get("source_priority", []))
                 for f in FIELDS}
        golden.append({"golden_id": f"G{i:03d}", "member_record_ids": ids,
                       "merge_rules": sorted({e["rule"] for e in edges if e["records"][0] in ids or e["records"][1] in ids}),
                       "attributes": attrs,
                       "name": attrs["full_name"]["value"]})
    return golden
