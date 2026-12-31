from pathlib import Path
from streamlit.testing.v1 import AppTest

def test_full_workflow_and_edited_copy():
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py",default_timeout=15).run()
    assert not app.exception
    app.text_area(key="request").set_value("We need a website. Maybe include payments later.").run()
    next(b for b in app.button if b.label=="Analyze request").click().run()
    assert not app.exception
    assert any(m.label=="Confirmed" for m in app.metric)
    app.text_area(key="edited_brief").set_value("CLIENT-REVIEWED DRAFT\nApproved edit.")
    next(b for b in app.button if b.label=="Apply edits").click().run()
    assert not app.exception
    assert any("CLIENT-REVIEWED DRAFT" in c.value for c in app.code)
    app.text_area(key="request").set_value("A new request.").run()
    assert not app.exception
    assert not any("CLIENT-REVIEWED DRAFT" in c.value for c in app.code)
