"""False-merge audit: grade golden records against the planted truth file."""
from itertools import combinations

def pairwise_scores(clusters, truth_map):
    pred_pairs, truth_pairs = set(), set()
    for c in clusters:
        for a, b in combinations(sorted(c), 2): pred_pairs.add((a, b))
    by_person = {}
    for rid, pid in truth_map.items(): by_person.setdefault(pid, []).append(rid)
    for ids in by_person.values():
        for a, b in combinations(sorted(ids), 2): truth_pairs.add((a, b))
    tp = len(pred_pairs & truth_pairs)
    precision = tp / len(pred_pairs) if pred_pairs else 1.0
    recall = tp / len(truth_pairs) if truth_pairs else 1.0
    return {"precision": round(precision, 4), "recall": round(recall, 4),
            "true_positive_pairs": tp, "predicted_pairs": len(pred_pairs), "truth_pairs": len(truth_pairs)}

def audit(golden, truth):
    people, tmap = truth["people"], truth["record_person"]
    by_id_golden = {}
    false_merges, stale, missed, splits = [], [], [], []
    cluster_of = {}
    for g in golden:
        for rid in g["member_record_ids"]: cluster_of[rid] = g["golden_id"]
        pids = sorted({tmap[r] for r in g["member_record_ids"]})
        if len(pids) > 1:
            names = [people[p]["full_name"] for p in pids]
            false_merges.append({"golden_id": g["golden_id"], "person_ids": pids,
                                 "names": names, "member_record_ids": g["member_record_ids"],
                                 "merge_rules": g["merge_rules"]})
            # Recommend a split (by true identity subgroup) -- recommend only, never execute.
            groups = {}
            for r in g["member_record_ids"]: groups.setdefault(tmap[r], []).append(r)
            splits.append({"golden_id": g["golden_id"], "action": "RECOMMEND_SPLIT",
                           "executed": False,
                           "reason": "Cluster contains more than one distinct person: " + ", ".join(names),
                           "proposed_groups": [{"person": people[p]["full_name"], "record_ids": sorted(v)}
                                               for p, v in sorted(groups.items())],
                           "provenance_trail": g["member_record_ids"]})
        # survivorship stale checks: address / phone / name vs truth current values
        if len(pids) == 1:
            person = people[pids[0]]
            checks = (("address","current_address","stale_address"), ("phone","phone","stale_phone"), ("full_name","full_name","wrong_name"))
            for field, tfield, kind in checks:
                got = g["attributes"][field]
                if got["value"] and got["value"] != person[tfield]:
                    stale.append({"golden_id": g["golden_id"], "person": person["full_name"],
                                  "kind": kind, "field": field, "picked_value": got["value"],
                                  "true_value": person[tfield], "causing_rule": got["rule"],
                                  "source_record_id": got["source_record_id"]})
    by_person = {}
    for rid, pid in tmap.items(): by_person.setdefault(pid, []).append(rid)
    for pid, ids in sorted(by_person.items()):
        goldens = sorted({cluster_of[r] for r in ids})
        if len(goldens) > 1:
            missed.append({"person": people[pid]["full_name"], "person_id": pid,
                           "golden_ids": goldens, "record_ids": sorted(ids)})
    clusters = [g["member_record_ids"] for g in golden]
    return {"scores": pairwise_scores(clusters, tmap), "false_merges": false_merges,
            "missed_merges": missed, "survivorship_issues": stale,
            "split_recommendations": splits,
            "golden_count": len(golden), "truth_people": len(people)}
