"""Deterministic seeded generator of synthetic customer records.

Three sources (CRM, billing, web) describe the same fictional people.
A truth file records which person each source record really belongs to,
plus each person's current (true) attributes, so the audit can be graded.
Eight defects are planted deliberately; see DEFECTS in the truth output.
"""
import json, random
from pathlib import Path

FIRST = ["Amelia","Noah","Priya","Marcus","Sofia","Liam","Chen","Fatima","Owen","Isla","Diego","Hana","Victor","Lena","Omar","Tara","Felix","Ruth","Andre","Mina","Jonas","Clara","Ravi","Nadia","Peter","Anya","Silas","Dana","Hugo","Iris","Karl","Lila"]
LAST = ["Sharma","Johnson","Kim","Garcia","Novak","Brown","Wei","Haddad","Doyle","Frost","Mendez","Sato","Lindqvist","Kowalski","Aziz","Murphy","Brandt","Okafor","Costa","Park","Berg","Moreau","Iyer","Hassan","Novak","Petrova","Grant","Novak","Reyes","Falk","Berg","Nair"]

def _person(pid, first, last, email, key, address, phone, dob):
    return {"person_id": pid, "full_name": f"{first} {last}", "email": email,
            "declared_key": key, "current_address": address, "phone": phone, "dob": dob}

def _rec(rid, source, person, email=None, key=None, address=None, phone=None, name=None, updated="2024-06-01", dob=None):
    return {"record_id": rid, "source": source,
            "source_customer_id": f"{source[:3].upper()}-{rid}",
            "declared_key": (person["declared_key"] if key is None else key),
            "email": (person["email"] if email is None else email),
            "full_name": (person["full_name"] if name is None else name),
            "address": (person["current_address"] if address is None else address),
            "phone": (person["phone"] if phone is None else phone),
            "dob": (person["dob"] if dob is None else dob),
            "updated_at": updated}

def generate(seed=42):
    rng = random.Random(seed)
    people, records = [], []
    rid = [0]
    def add_rec(*a, **k):
        rid[0] += 1
        r = _rec(f"R{rid[0]:03d}", *a, **k); records.append(r); return r
    # 32 normal people: clean merges via personal email and/or declared key
    for i in range(32):
        first, last = FIRST[i], LAST[i]
        email = f"{first.lower()}.{last.lower()}@example.com"
        p = _person(f"P{i+1:03d}", first, last, email, f"CUST-{1000+i}",
                    f"{100+i} Main St, Austin, TX 7870{i%10}", f"512-555-{1000+i}", f"19{80+i%20}-0{(i%9)+1}-15")
        people.append(p)
        add_rec("crm", p, updated="2024-06-01")
        add_rec("billing", p, updated="2024-05-01")
        if i % 2 == 0:
            add_rec("web", p, key="", address="", phone="", updated="2024-04-01")
    # Household false merge: Maya and Rohan Patel are different people sharing one email
    maya = _person("P033","Maya","Patel","maya.patel@example.com","CUST-2001","21 Rosewood Dr, Houston, TX 77001","713-555-2001","1992-03-04")
    rohan = _person("P034","Rohan","Patel","rohan.patel@example.com","CUST-2002","21 Rosewood Dr, Houston, TX 77001","713-555-2002","1990-07-19")
    people += [maya, rohan]
    for p in (maya, rohan):
        add_rec("crm", p, email="patel.household@example.com")
        add_rec("billing", p, email="patel.household@example.com")
    # Stale address (most-recent rule picks a newer-but-stale CRM address)
    elena = _person("P035","Elena","Ruiz","elena.ruiz@example.com","CUST-2003","88 New River Rd, Dallas, TX 75201","214-555-2003","1988-11-02")
    people.append(elena)
    add_rec("crm", elena, address="12 Old Oak Ln, Dallas, TX 75202", updated="2025-01-15")
    add_rec("billing", elena, updated="2024-06-01")
    add_rec("web", elena, key="", updated="2024-03-01")
    nina = _person("P036","Nina","Brooks","nina.brooks@example.com","CUST-2004","400 Freshwater Ave, Fort Worth, TX 76102","817-555-2004","1995-05-27")
    people.append(nina)
    add_rec("crm", nina, address="9 Stale Court, Fort Worth, TX 76103", updated="2025-02-01")
    add_rec("billing", nina, updated="2024-07-01")
    # Missed merges: email changed / alternate email, and the stray record has no declared key
    samir = _person("P037","Samir","Khan","samir.khan@example.com","CUST-2005","77 Cedar St, Plano, TX 75023","972-555-2005","1985-09-09")
    people.append(samir)
    add_rec("crm", samir); add_rec("billing", samir)
    add_rec("web", samir, email="samir.khan.work@example.com", key="", address="", phone="")
    grace = _person("P038","Grace","Liu","grace.liu@example.com","CUST-2006","15 Willow Way, Irving, TX 75038","972-555-2006","1993-01-30")
    people.append(grace)
    add_rec("billing", grace); add_rec("web", grace, key="")
    add_rec("crm", grace, email="g.liu@example.com", key="")
    tomas = _person("P039","Tomas","Rivera","tomas.rivera@example.com","CUST-2007","230 Palm Blvd, Austin, TX 78704","512-555-2007","1991-12-12")
    people.append(tomas)
    add_rec("crm", tomas); add_rec("billing", tomas)
    add_rec("web", tomas, email="tom.rivera@example.com", key="", address="", phone="")
    # Stale phone: the most-complete record carries an old phone (phone rule = most-complete)
    david = _person("P040","David","Osei","david.osei@example.com","CUST-2008","61 Harbor St, Dallas, TX 75207","214-555-2008","1987-06-18")
    people.append(david)
    add_rec("crm", david, phone="214-555-9999", updated="2024-06-01")  # full record, old phone
    add_rec("billing", david, address="", updated="2024-05-01")          # sparse record, true phone
    # Abbreviated name: source-priority (CRM first) picks "Priya N." over the full name
    priya = _person("P041","Priya","Nair","priya.nair@example.com","CUST-2009","300 Lakeview Ter, Austin, TX 78746","512-555-2009","1994-08-23")
    people.append(priya)
    add_rec("crm", priya, name="Priya N.")
    add_rec("billing", priya)
    defects = [
        {"id":"D1","kind":"false_merge","people":["Maya Patel","Rohan Patel"],"detail":"Two different people share patel.household@example.com; the exact-email rule merges them."},
        {"id":"D2","kind":"stale_address","people":["Elena Ruiz"],"detail":"CRM address is newest by updated_at but stale; most-recent survivorship picks it."},
        {"id":"D3","kind":"stale_address","people":["Nina Brooks"],"detail":"CRM address is newest by updated_at but stale; most-recent survivorship picks it."},
        {"id":"D4","kind":"missed_merge","people":["Samir Khan"],"detail":"Web record uses a work email and has no declared key, so neither rule links it."},
        {"id":"D5","kind":"missed_merge","people":["Grace Liu"],"detail":"CRM record uses an alternate email and has no declared key, so neither rule links it."},
        {"id":"D6","kind":"missed_merge","people":["Tomas Rivera"],"detail":"Web record uses a nickname email and has no declared key, so neither rule links it."},
        {"id":"D7","kind":"stale_phone","people":["David Osei"],"detail":"The most-complete record carries an old phone; most-complete survivorship picks it."},
        {"id":"D8","kind":"incomplete_name","people":["Priya Nair"],"detail":"CRM carries an abbreviated name; source-priority survivorship picks it over the full billing name."},
    ]
    truth_people = {p["person_id"]: p for p in people}
    truth_records = {}
    # rebuild record->person mapping in creation order is implicit: regenerate mapping by matching creation sequence
    # Instead the generator tracks it directly below (filled by add_rec wrapper in build_truth).
    return people, records, defects

def build_dataset(seed=42):
    """Returns (sources dict, truth dict). Record->person truth is tracked during creation."""
    # generate() creates records in a known order; reconstruct ownership by replaying its structure:
    people, records, defects = generate(seed)
    # Ownership was not stored on records (by design, sources never see truth).
    # We reconstruct it from the deterministic creation order:
    owners = []
    idx = 0
    # normal people: crm, billing, (+web if even)
    for i in range(32):
        owners += [people[i]["person_id"]]* (3 if i % 2 == 0 else 2)
    owners += ["P033","P033","P034","P034"]          # household pair
    owners += ["P035"]*3                            # Elena
    owners += ["P036"]*2                            # Nina
    owners += ["P037"]*3                            # Samir
    owners += ["P038"]*3                            # Grace (billing, web, crm)
    owners += ["P039"]*3                            # Tomas
    owners += ["P040"]*2                            # David
    owners += ["P041"]*2                            # Priya
    assert len(owners) == len(records), (len(owners), len(records))
    truth_records = {r["record_id"]: owners[i] for i, r in enumerate(records)}
    sources = {s: [r for r in records if r["source"] == s] for s in ("crm","billing","web")}
    truth = {"people": {p["person_id"]: p for p in people},
             "record_person": truth_records, "defects": defects, "seed": seed}
    return sources, truth

def write_dataset(out_dir, seed=42):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    sources, truth = build_dataset(seed)
    for name, rows in sources.items():
        (out/f"{name}.json").write_text(json.dumps(rows, indent=2, sort_keys=True)+"\n")
    (out/"truth.json").write_text(json.dumps(truth, indent=2, sort_keys=True)+"\n")
    return sources, truth
