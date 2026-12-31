import json
import pytest
from briefready.engine import analyze_rules,build_questions,brief_text,checklist_text,readiness,Extraction,merge_model
from briefready.provider import analyze_gemini,AnalysisError

def get(items, decision, status=None):
    return [i for i in items if i.decision==decision and (status is None or i.status==status)]

def test_bakery():
    s="We need a mobile-friendly website for our bakery. Maybe add online orders later. It should look modern. We want a contact form ASAP."
    items=analyze_rules(s)
    assert get(items,"Product / deliverable","Confirmed")
    assert any(i.value=="online orders" for i in get(items,"Core features","Unclear"))
    assert get(items,"Budget","Missing")
    assert get(items,"Deadline","Unclear")
    assert "contact form" in checklist_text(items)
    assert "online orders" not in checklist_text(items)
    assert all(i.source_quote in s for i in items if i.status!="Missing")

def test_conflicting_dates():
    s="The client confirmed a booking form. It must launch on 15 March. Later: launch on 28 March instead? Payments can wait."
    items=analyze_rules(s)
    assert not get(items,"Deadline","Confirmed")
    assert len(get(items,"Deadline","Unclear"))==2
    assert "booking form" in checklist_text(items)
    assert "Payments" not in checklist_text(items)
    assert any("15 March" in q.question and "28 March" in q.question for q in build_questions(items))

def test_explicit_exclusion():
    items=analyze_rules("Build a website. We do not need online payments.")
    assert "website" in checklist_text(items)
    assert "payments" not in checklist_text(items)
    assert get(items,"Scope","Confirmed")

def test_complete():
    s="Build a portfolio website with three pages. Include a contact form. Budget is ₹15000. Use React. Launch on 15 March. Client will provide content. Accepted when the contact form passes tests."
    items=analyze_rules(s)
    assert get(items,"Budget","Confirmed")
    assert get(items,"Scope","Confirmed")
    assert get(items,"Technical constraints","Confirmed")
    assert get(items,"Content / approvals","Confirmed")
    assert get(items,"Acceptance criteria","Confirmed")
    assert len(readiness(items))==7

def test_empty():
    with pytest.raises(ValueError): analyze_rules(" ")

def test_source_not_invented():
    s="Create a dashboard."
    p=Extraction.model_validate({"items":[{"category":"Features","decision":"Core features","source_quote":"payments","explicit":True}]})
    assert not any(i.source_quote=="payments" for i in merge_model(s,p))

def test_model_negated_quote_review():
    s="Build a website. We do not need payment integration."
    p=Extraction.model_validate({"items":[{"category":"Features","decision":"Core features","source_quote":"payment integration","explicit":True}]})
    result=merge_model(s,p)
    assert "payment integration" not in checklist_text(result)
    assert any(i.source_quote=="payment integration" and i.status=="Unclear" for i in result)

def test_model_malformed_fails_without_fake_result():
    calls=[]
    def transport(request):
        calls.append(request);return b'{"invalid":true}'
    with pytest.raises(AnalysisError): analyze_gemini("Build a website.","dummy","gemini-test",transport)
    assert len(calls)==2

def test_model_valid_mock():
    data={"items":[{"category":"Scope","decision":"Scope","source_quote":"four sections","explicit":True}]}
    returned={"candidates":[{"content":{"parts":[{"text":json.dumps(data)}]}}]}
    items=analyze_gemini("Build a website with four sections.","dummy","gemini-test",lambda req:json.dumps(returned).encode())
    assert any(i.source_quote=="four sections" and i.status=="Unclear" for i in items)
    assert "website" in checklist_text(items)

def test_question_priority():
    q=build_questions(analyze_rules("Create a modern website."))
    assert q[0].priority=="Blocker"
    assert q[-1].priority=="Preference"
    assert all(v.impacts for v in q)

def test_brief_open_fields():
    text=brief_text(analyze_rules("Build a website."))
    assert "To be confirmed" in text and "Budget" in text

def test_compound_exclusion():
    items=analyze_rules("Build a website without online payments.")
    assert "website" in checklist_text(items)
    assert "payments" not in checklist_text(items)

def test_existing_asset_is_not_new_work():
    items=analyze_rules("We already have a website. We need a mobile app.")
    assert "website" not in checklist_text(items)
    assert "mobile app" in checklist_text(items)

def test_suffix_condition_remains_uncertain():
    items=analyze_rules("Develop a dashboard. Notifications if possible.")
    assert any(i.value=="Notifications" and i.status=="Unclear" for i in items)
    assert "Notifications" not in checklist_text(items)

def test_suffix_exclusion_not_confirmed_deliverable():
    items=analyze_rules("Build a dashboard. Online payments are not required.")
    assert "dashboard" in checklist_text(items)
    assert "payments" not in checklist_text(items).lower()
