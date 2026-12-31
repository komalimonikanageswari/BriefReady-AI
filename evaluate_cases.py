"""Synthetic Round 2 review: 20 requests with explicit expected outcomes.
Run from project root: python evaluate_cases.py
This is a small regression check, not a measure of general model accuracy.
"""
from briefready.engine import analyze_rules, checklist_text

CASES = [
("Simple web","Build a website with a contact form.",["website","contact form"],[],["Budget"]),
("Optional orders","Build a bakery website. Maybe add online orders later.",["bakery website"],["online orders"],["Budget"]),
("Conflicting date","Build a booking website with a booking form. It must launch on 15 March. Later: launch on 28 March instead? Payments can wait.",["booking website","booking form"],["15 March","28 March","Payments"],["Budget"]),
("Explicit exclusion","Build a website without online payments.",["website"],[],["Budget"]),
("Vague design","Create a modern portfolio website ASAP.",["portfolio website"],["modern","ASAP"],["Budget"]),
("Existing asset","We already have a website. We need a mobile app.",["mobile app"],["website"],["Budget"]),
("Explicit budget","Make a mobile app. Budget is ₹15000.",["mobile app","₹15000"],[],["Deadline"]),
("Conflicting budgets","Build a website. Budget is ₹15000. Budget is ₹25000.",["website"],["₹15000","₹25000"],["Deadline"]),
("Conditional feature","Develop a dashboard. Notifications if possible.",["dashboard"],["Notifications"],["Budget"]),
("Scope","Build a website with three pages. Include a login.",["website","three pages","login"],[],["Budget"]),
("Role","Build a landing page. Client will provide content.",["landing page","Client will provide content"],[],["Budget"]),
("Acceptance","Build a contact form. Accepted when the contact form passes tests.",["contact form","Accepted when the contact form passes tests"],[],["Budget"]),
("Platform","Develop a mobile app. Use Flutter.",["mobile app","Flutter"],[],["Budget"]),
("Relative deadline","Build a website by next week.",["website"],["next week"],["Budget"]),
("Question","Could we add a shopping cart?",[],["shopping cart"],["Product / deliverable"]),
("Vague only","Make something nice for our club.",[],["Make something nice for our club."],["Product / deliverable"]),
("Multiple features","Build a web app with login and notifications.",["web app","login","notifications"],[],["Budget"]),
("Exclusion statement","Build a dashboard. Online payments are not required.",["dashboard"],[],["Budget"]),
("Absolute date","Build a landing page. Launch on 8 January.",["landing page","8 January"],[],["Budget"]),
("Reference example","We saw a dashboard at another company. We need a report.",["report"],["dashboard"],["Budget"])
]

def run():
    passed=0
    grounded=0
    evidence_count=0
    for n,(label,source,expected,unclear,missing) in enumerate(CASES,1):
        out=analyze_rules(source)
        conf=[i.value for i in out if i.status=="Confirmed"]
        unc=[i.value for i in out if i.status=="Unclear"]
        mis=[i.decision for i in out if i.status=="Missing"]
        def contains(v,values): return any(v.casefold() in w.casefold() for w in values)
        failures=[f"confirmed:{x}" for x in expected if not contains(x,conf)]+[f"unclear:{x}" for x in unclear if not contains(x,unc)]+[f"missing:{x}" for x in missing if x not in mis]
        evidenced=[i for i in out if i.status!="Missing"]
        evidence_count+=len(evidenced)
        grounded+=sum(bool(i.source_quote) and i.source_quote in source for i in evidenced)
        if not all(i.source_quote in source and i.source_quote for i in evidenced): failures.append("quote containment")
        if label in ("Explicit exclusion","Exclusion statement") and "payments" in checklist_text(out).lower(): failures.append("excluded payments entered checklist")
        if any(contains(x,conf) for x in unclear): failures.append("unclear marked confirmed")
        passed+=not failures
        print(f"{n:02d} {label}: {'PASS' if not failures else 'FAIL '+str(failures)}")
    print(f"Passed {passed}/{len(CASES)} case assertions; verbatim evidence {grounded}/{evidence_count} non-missing items.")
    return passed==len(CASES)
if __name__=="__main__":
    raise SystemExit(0 if run() else 1)
