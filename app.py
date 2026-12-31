"""BriefReady AI - Round 2 working prototype."""
import os
import streamlit as st
from briefready.engine import analyze_rules, build_questions, brief_text, checklist_text, readiness
from briefready.provider import analyze_gemini, AnalysisError

st.set_page_config(page_title="BriefReady AI | Clarity Crew", page_icon="📝", layout="wide")
st.markdown("""<style>
.block-container{max-width:1320px;padding-top:2rem;padding-bottom:3rem}
.stApp{background:#F6F8FC}
.hero{border-radius:22px;background:linear-gradient(115deg,#102A43 0%,#1C4C63 72%,#087F83 100%);
 color:white;padding:30px 34px;margin-bottom:24px;box-shadow:0 12px 30px #142b4018}
.hero h1{font-size:2.45rem;color:white;margin:0;line-height:1.15;letter-spacing:-.06rem}
.hero p{font-size:1rem;color:#DCEBEF;margin:8px 0 0}
.badge{font-size:.72rem;font-weight:700;letter-spacing:.10em;color:#92E4D4;display:block;margin-bottom:10px}
.stButton>button[kind=primary]{background:#087F83;border:0;border-radius:10px;color:white}
[data-testid=stMetric]{background:#FFFFFF;border:1px solid #E0E7EF;border-radius:14px;padding:12px 14px}
[data-testid=stVerticalBlockBorderWrapper]{border-radius:15px}
div[data-testid="stTextArea"] textarea{border-radius:10px}
</style>""",unsafe_allow_html=True)
st.markdown('<div class="hero"><span class="badge">CLARITY CREW &nbsp; • &nbsp; CODEOFDUTY ROUND 2</span><h1>BriefReady AI</h1><p>From vague requests to evidence-grounded project briefs. Clarify before you commit.</p></div>',unsafe_allow_html=True)

SAMPLES = {
 "Bakery website": "We need a mobile-friendly website for our bakery. Maybe add online orders later. It should look modern. We want a contact form ASAP.",
 "Conflicting dates": "The client confirmed a booking form. It must launch on 15 March. Later: launch on 28 March instead? Payments can wait.",
 "Explicit decisions": "Build a portfolio website with three pages. Include a contact form. Budget is ₹15000. Use React. Launch on 15 March. Client will provide content. Accepted when the contact form passes tests."
}
def set_sample(sample):
    st.session_state.request=SAMPLES[sample]
    st.session_state.pop("analysis",None)
    st.session_state.pop("analysis_source",None)
    st.session_state.pop("edited_brief",None)
    st.session_state.pop("error",None)

def secret(name):
    val=os.environ.get(name,"")
    if val: return val
    try: return str(st.secrets.get(name,""))
    except Exception: return ""

for key,val in {"request":"","analysis":None,"analysis_source":"","analysis_mode":"","error":"","edited_brief":"","consent":False,"revision":0}.items():
    if key not in st.session_state: st.session_state[key]=val

key=secret("GEMINI_API_KEY"); model=secret("GEMINI_MODEL")
modes=["Offline rule-based review"] + (["Gemini AI + evidence review"] if key and model else [])
with st.sidebar:
    st.subheader("Workspace")
    st.caption("01  Paste request\n\n02  Review requirements\n\n03  Clarify and copy")
    selected=st.radio("Analysis mode",modes)
    if len(modes)==1:
        st.info("Offline mode works without an API key. Configure Gemini on the server to enable AI-assisted extraction.")
    else:
        st.caption("Gemini mode sends the request to Google's Gemini Developer API. Offline mode sends nothing externally.")
    st.divider()
    st.caption("No account or database. Inputs and outputs live only in this session. Do not paste sensitive client information.")
    st.caption("Drafts need human review; this is not an approval or cost estimate.")

st.caption("**01 / REQUEST INTAKE**")
col_request,col_right=st.columns([1,1],gap="large")
with col_request:
    st.subheader("Client request")
    st.caption("Paste one message or try a fictional example.")
    c1,c2,c3=st.columns(3)
    for column,sample in zip([c1,c2,c3],SAMPLES):
        column.button(sample,on_click=set_sample,args=(sample,),use_container_width=True)
    request=st.text_area("Original message",key="request",height=235,max_chars=7000,placeholder="Example: We need a mobile-friendly website. Maybe add online ordering later...")
    st.caption(f"{len(request):,} / 7,000 characters")
    if selected.startswith("Gemini"):
        st.checkbox("I have removed sensitive details and consent to sending this request to Google Gemini.",key="consent")
        st.caption("See [Gemini API terms](https://ai.google.dev/gemini-api/terms).")
    go=st.button("Analyze request",type="primary",use_container_width=True,disabled=not request.strip())
    if go:
        st.session_state.error=""
        # Preserve request, but discard the old result so failed analysis cannot masquerade as new.
        st.session_state.analysis=None
        st.session_state.analysis_source=""
        if selected.startswith("Gemini") and not st.session_state.consent:
            st.session_state.error="Please confirm redaction and consent, or use offline mode."
        else:
            try:
                with st.spinner("Reviewing the request and checking evidence..."):
                    items=analyze_gemini(request,key,model) if selected.startswith("Gemini") else analyze_rules(request)
                st.session_state.analysis=items
                st.session_state.analysis_source=request
                st.session_state.analysis_mode=selected
                st.session_state.edited_brief=brief_text(items)
                st.session_state.revision+=1
            except (AnalysisError,ValueError) as exc:
                st.session_state.error=str(exc)
            except Exception:
                st.session_state.error="Couldn't analyze this request. Your text is still here; try again."
    if st.session_state.error:
        st.error(st.session_state.error)

items=st.session_state.analysis
if items and request!=st.session_state.analysis_source:
    items=None
    st.warning("The input changed. Analyze the new request to get an up-to-date brief.")
with col_right:
    st.subheader("Review overview")
    if not items:
        with st.container(border=True):
            st.markdown("### Your brief starts here")
            st.write("Analyze a request to see which requirements are explicit, which need clarification and which decisions are missing.")
            st.markdown("**Confirmed** · Exact evidence  \n**Unclear** · Needs clarification  \n**Missing** · No answer identified")
            st.caption("No invented requirements. No automatic messages to your client.")
    else:
        st.caption(f"Analysis: {st.session_state.analysis_mode}")
        st.caption("Read the original request on the left beside these results.")
        metrics=st.columns(3)
        for column, status in zip(metrics,["Confirmed","Unclear","Missing"]):
            column.metric(status,sum(i.status==status for i in items))
        checks=readiness(items)
        count=sum(checks.values())
        st.markdown(f"**Readiness checklist: {count} / 7 categories have no unresolved essential fields**")
        st.progress(count/7)
        st.caption("This is a coverage indicator, not a quality score or client approval. Verify against the original.")
        with st.expander("View category coverage"):
            for cat,ready in checks.items():
                st.write(("✅ Ready for manual review: " if ready else "⚠️ Needs clarification: ")+cat)

if items:
    st.divider()
    st.caption("**02 / REQUIREMENT REVIEW**")
    cols=st.columns([1,1,1],gap="medium")
    for column,status,symbol in zip(cols,["Confirmed","Unclear","Missing"],["🟢","🟠","⚪"]):
        with column:
            st.subheader(f"{symbol} {status}")
            listing=[i for i in items if i.status==status]
            if not listing: st.caption("None identified.")
            for i in listing:
                with st.container(border=True):
                    st.caption(i.category.upper())
                    st.text(i.value)
                    if i.source_quote:
                        st.caption("Exact source evidence")
                        st.text('“'+i.source_quote+'”')
                    else:
                        st.caption(i.decision)
                    st.caption(i.explanation)
    st.divider()
    st.caption("**03 / CLARIFY & EDIT**")
    st.subheader("Decision-impact map")
    st.caption("Every open decision has a question and a reason. You can change the suggested priority.")
    questions=build_questions(items)
    for n,q in enumerate(questions):
        with st.container(border=True):
            left,right=st.columns([4,1])
            with left:
                st.text(q.question)
                st.caption("Blocks / affects: "+", ".join(q.impacts))
                st.caption(q.reason)
            with right:
                priority=st.selectbox("Priority",["Blocker","Important","Preference"],index=["Blocker","Important","Preference"].index(q.priority), key=f"priority_{st.session_state.revision}_{n}")
                q.priority=priority
    questions.sort(key=lambda x:["Blocker","Important","Preference"].index(x.priority))
    st.subheader("Your editable project brief")
    st.caption("Edit freely, preserving the difference between source evidence and your own client clarifications. Use Apply edits to refresh the copyable text.")
    if st.button("Rebuild draft from current priorities",help="Replaces your manual edits with the newly generated draft."):
        st.session_state.edited_brief=brief_text(items,questions)
    with st.form("brief_edit"):
        draft=st.text_area("Edit your brief",key="edited_brief",height=380)
        st.form_submit_button("Apply edits",type="primary")
    st.caption("Copy the edited brief using the copy icon on the next block, or download a text file.")
    st.code(draft,language=None,wrap_lines=True)
    st.download_button("Download edited brief (.txt)",draft,file_name="briefready_project_brief.txt",mime="text/plain",use_container_width=True)
    left,right=st.columns(2,gap="large")
    with left:
        st.subheader("Confirmed-only checklist")
        st.code(checklist_text(items),language=None,wrap_lines=True)
        st.caption("Tentative or excluded features are not added.")
    with right:
        st.subheader("Client questions")
        st.code("\n".join(f"[{q.priority}] {q.question}" for q in questions),language=None,wrap_lines=True)
        st.caption("The copy icon copies the prioritized questions.")
st.divider()
st.caption("BRIEFREADY AI • CLARITY CREW | Human-reviewed intake, not automatic approval. | Prototype • Offline rules / optional Gemini")
