"""Deliberately boring matching: exactly two rules, nothing else.

1. exact-email  -- records sharing a non-empty lowercased email merge.
2. declared-key -- records sharing a non-empty declared customer key merge.

No fuzzy, probabilistic, name, address or phone matching anywhere.
Union-find over record ids; merge edges record which rule fired.
"""

class DSU:
    def __init__(self, items):
        self.p = {x: x for x in items}
    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]; x = self.p[x]
        return x
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb: self.p[max(ra, rb)] = min(ra, rb)

def match(records):
    dsu = DSU([r["record_id"] for r in records])
    edges = []
    for rule, keyfn in (("exact-email", lambda r: r.get("email","").strip().lower()),
                        ("declared-key", lambda r: r.get("declared_key","").strip())):
        groups = {}
        for r in records:
            k = keyfn(r)
            if k: groups.setdefault(k, []).append(r["record_id"])
        for k, ids in sorted(groups.items()):
            for other in ids[1:]:
                if dsu.find(ids[0]) != dsu.find(other):
                    dsu.union(ids[0], other)
                    edges.append({"rule": rule, "key": k, "records": [ids[0], other]})
    clusters = {}
    for r in records: clusters.setdefault(dsu.find(r["record_id"]), []).append(r["record_id"])
    out = sorted((sorted(v) for v in clusters.values()), key=lambda v: v[0])
    return out, edges
