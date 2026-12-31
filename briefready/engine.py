"""Extract recognizable requirements and preserve verbatim evidence.

The offline engine is deliberately conservative and does not claim to understand
every possible request. A model can propose extra quotes; the same validator
checks them. Never treat absence of an extraction as proof a client decided it.
"""
from __future__ import annotations
import re
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

Category = Literal["Deliverables", "Scope", "Features", "Constraints", "Timing", "Responsibilities", "Acceptance"]
Status = Literal["Confirmed", "Unclear", "Missing"]
Priority = Literal["Blocker", "Important", "Preference"]
CATEGORIES = ("Deliverables", "Scope", "Features", "Constraints", "Timing", "Responsibilities", "Acceptance")

class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: Category
    decision: str
    value: str
    status: Status
    source_quote: str = ""
    explanation: str
    checklist: bool = False

class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: Category
    decision: str = Field(min_length=1, max_length=100)
    source_quote: str = Field(min_length=1, max_length=2000)
    explicit: bool

class Extraction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[Candidate] = Field(max_length=50)

class Question(BaseModel):
    decision: str
    question: str
    priority: Priority
    impacts: list[str]
    reason: str

# The field checklist is more specific than the seven category summary.
FIELDS = {
    "Product / deliverable": ("Deliverables", "Blocker", "What exact deliverable(s) should be handed over?", "Defines the work to deliver."),
    "Scope": ("Scope", "Blocker", "Which pages, modules or tasks are included and excluded?", "Prevents scope creep and unclear estimates."),
    "Core features": ("Features", "Blocker", "Which features are required for the first release?", "Determines implementation and testing work."),
    "Budget": ("Constraints", "Important", "What budget or cost limit should we work within?", "Affects scope and technology choices."),
    "Technical constraints": ("Constraints", "Important", "Are there required platforms, integrations or technical restrictions?", "Determines architecture and compatibility."),
    "Deadline": ("Timing", "Blocker", "What is the exact delivery or launch date?", "Blocks reliable scheduling."),
    "Content / approvals": ("Responsibilities", "Important", "Who provides content and signs off on the work?", "Blocks content completion and review."),
    "Acceptance criteria": ("Acceptance", "Blocker", "What must be demonstrated or tested for the client to accept the deliverable?", "Defines when the work is finished."),
    "Design preferences": ("Features", "Preference", "What examples, style or design preferences should we follow?", "Affects visual decisions, not the entire scope."),
}

# Ordered, concrete matches. These are examples, not a fixed list of supported projects.
PATTERNS = [
    ("Product / deliverable", r"\b(?:mobile[- ]friendly\s+)?(?:e[- ]?commerce|portfolio|business|restaurant|bakery|booking|responsive|informational|company)?\s*(?:website|web site|web app(?:lication)?|mobile app(?:lication)?|Android app|iOS app|dashboard|landing page|report|presentation|brochure|logo|API|prototype|platform|portal|chatbot|management system)\b", True),
    ("Core features", r"\b(?:contact form|booking form|registration form|feedback form|login(?: page)?|sign[- ]?up|authentication|user accounts?|online orders?|online ordering|order tracking|shopping cart|checkout|online payments?|payment(?: gateway| integration|s)?|search(?: bar)?|notifications?|email alerts?|admin panel|analytics|real[- ]time updates?|file upload|PDF export|download(?:able)? reports?|multilingual support|dark mode|mobile[- ]friendly|responsive design|inventory tracking|product catalog(?:ue)?|appointment booking|calendar|QR codes?|delivery tracking|role[- ]based access|password reset)\b", True),
    ("Scope", r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:pages?|screens?|modules?|features?|revisions?|languages?|reports?|products?)\b|\b(?:home\s*,\s*(?:about|services|products).{0,60}?contact)\b|\b(?:only|limited to|in scope|out of scope|phase (?:one|1)|first release)\b[^.!?;\n]{0,100}", False),
    ("Budget", r"(?:₹\s*[\d,]+(?:\.\d+)?|\$\s*[\d,]+(?:\.\d+)?|\b(?:INR|USD|Rs\.?|rupees)\s*[\d,]+(?:\.\d+)?|\b[\d,]+(?:\.\d+)?\s*(?:rupees|INR|USD)\b|\bbudget\s*(?:is|of|:|=|under|up to|around|about)?\s*(?:₹|\$|Rs\.?\s*)?\s*[\d,]+(?:\.\d+)?(?:\s*[kK]|\s*lakh)?\b)", False),
    ("Technical constraints", r"\b(?:React|MERN|Python|Streamlit|Node(?:\.js)?|MongoDB|WordPress|Shopify|Flutter|Django|FastAPI|Java|PHP|Firebase|WCAG\s*\d(?:\.\d)?|GDPR|HTTPS|offline[- ]first|mobile only|desktop only|Android only|iOS only|existing API|existing database)\b", False),
    ("Deadline", r"\b(?:\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{4}-\d{2}-\d{2}|\d{1,2}\s*(?:st|nd|rd|th)?\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)(?:\s+\d{4})?|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?|(?:within|in)\s+\d+\s+(?:days?|weeks?|months?|hours?)|ASAP|as soon as possible|soon|tomorrow|next\s+(?:week|month|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)|end of (?:this |the )?(?:week|month))\b", False),
    ("Content / approvals", r"\b(?:client|customer|we|our team|you|designer|developer|manager|owner|vendor)\s+(?:(?:will|must|shall|should|is to|are to)\s+)?(?:provide|supply|approve|review|sign off|write|deliver|send|create)\b[^.!?;\n]{0,130}", False),
    ("Acceptance criteria", r"\b(?:acceptance criteria|accepted when|complete when|done when|must pass|must (?:load|respond|work)\s+within|success means|success criteria|tested on|works on (?:all|both))\b[^.!?;\n]{0,150}", False),
    ("Design preferences", r"\b(?:modern|professional|clean|minimal(?:ist)?|simple|beautiful|creative|user[- ]friendly|attractive|sleek|intuitive|premium|similar to|like (?:Amazon|Instagram|Netflix)|brand colors?|brand colours?)\b", False),
]

UNCERTAIN = re.compile(r"\b(?:maybe|might|could|possibly|optional|perhaps|not sure|if possible|if needed|if we|if the|depending on|can wait|can be added later|later|consider|tentative|roughly|around|about|preferably|would be nice|to be decided|TBD|TBC)\b", re.I)
EXCLUSION = re.compile(r"\b(?:do not|don't|does not|doesn't|not required|no need|no online|no payment|without|exclude|excluded|out of scope|not needed|not include|never include)\b", re.I)
RELATIVE = re.compile(r"\b(?:ASAP|as soon as possible|soon|tomorrow|next|end of|within|in\s+\d+)\b", re.I)
DIRECTIVE = re.compile(r"\b(?:need|want|require|must|shall|will|build|create|make|design|develop|deliver|include|add|provide|use|launch|deadline|budget|should|have|is|are|on|complete|working)\b", re.I)

def clauses(source: str) -> list[str]:
    # Keep actual contiguous source spans, including punctuation and capitalization.
    return [m.group().strip() for m in re.finditer(r"[^\n;.!?]+(?:[.!?]+|$)|[^\n;.!?]+(?=[\n;])", source) if m.group().strip()]

def _item(decision, quote, status, explanation, checklist=False, value=None):
    category = FIELDS[decision][0] if decision in FIELDS else "Scope"
    return Item(category=category, decision=decision, value=value or quote, status=status, source_quote=quote,
                explanation=explanation, checklist=checklist and status=="Confirmed")

def analyze_rules(source: str) -> list[Item]:
    if not source.strip() or len(source)>7000:
        raise ValueError("Paste a request between 1 and 7,000 characters.")
    all_items: list[Item] = []
    for clause in clauses(source):
        # Split contrast/conjunctions when the following span expressly modifies a decision.
        parts = re.split(r"\s+(?:but|however|whereas)\s+|(?:,\s*|\s+)(?=(?:maybe|perhaps|possibly|if possible|without|no need|not required)\b)", clause, flags=re.I)
        for part in parts:
            if not part.strip():
                continue
            uncertain = bool(UNCERTAIN.search(part)) or part.rstrip().endswith("?")
            negative = bool(EXCLUSION.search(part))
            if negative and not uncertain:
                all_items.append(_item("Scope", part.strip(), "Confirmed", "Explicit exclusion; not a deliverable.", value="Excluded: "+part.strip()))
                continue
            found=False
            # A mention of an existing asset or third-party example is not a request.
            reference=bool(re.search(r"\b(?:already have|existing|currently have|saw|example of|reference|competitor|similar to)\b",part,re.I))
            for decision, pattern, check in PATTERNS:
                for match in re.finditer(pattern, part, flags=re.I):
                    quote=match.group().strip()
                    if not quote: continue
                    found=True
                    vague = decision=="Design preferences" or (decision=="Deadline" and bool(RELATIVE.search(quote)))
                    status = "Unclear" if uncertain or negative or vague or (reference and check) else "Confirmed"
                    explanation = "Tentative, conditional, or posed as a question." if uncertain else "Negation or exclusion needs review." if negative else "Mentions an existing asset or example; confirm whether it is required." if reference and check else "Needs a specific, measurable decision." if vague else "Recognized explicit wording in the request; review with the client."
                    # Preserve the entire context for uncertainty/negation. For definite,
                    # concrete phrases the matched quote is exact and value is not expanded.
                    ev = part.strip() if uncertain or negative else quote
                    all_items.append(_item(decision,ev,status,explanation,check,value=quote))
            if not found and part.strip():
                all_items.append(_item("Unclassified wording", part.strip(),"Unclear","Review this wording manually; the offline rules did not classify it."))
    return finalize(source, all_items)

def finalize(source: str, items: list[Item]) -> list[Item]:
    out=[]; seen=set()
    for item in items:
        if item.status=="Missing" or not item.source_quote or item.source_quote not in source:
            continue
        key=(item.decision, item.value.casefold(), item.source_quote.casefold())
        if key in seen: continue
        seen.add(key)
        out.append(item)
    # Different dates in the same request may represent separate milestones, but the
    # prototype never assumes which is authoritative. Ask the client to distinguish.
    deadlines=[x for x in out if x.decision=="Deadline"]
    if len({re.sub(r"\s+", " ", x.value).casefold() for x in deadlines})>1:
        out=[x.model_copy(update={"status":"Unclear","checklist":False,"explanation":"Multiple dates are mentioned. Confirm which date is binding or whether these are separate milestones."}) if x.decision=="Deadline" else x for x in out]
    budgets=[x for x in out if x.decision=="Budget"]
    if len({x.value.casefold() for x in budgets})>1:
        out=[x.model_copy(update={"status":"Unclear","checklist":False,"explanation":"Multiple budget figures are mentioned. Confirm the applicable amount."}) if x.decision=="Budget" else x for x in out]
    present={x.decision for x in out}
    # Excluding something does not necessarily define the positive scope.
    has_scope=any(x.decision=="Scope" and not x.value.startswith("Excluded:") for x in out)
    if not has_scope: present.discard("Scope")
    for field,(category,_,_,_) in FIELDS.items():
        if field not in present:
            out.append(Item(category=category,decision=field,value="To be confirmed",status="Missing",explanation="No explicit answer identified; review the original and ask the client."))
    return out

def merge_model(source: str, proposals: Extraction) -> list[Item]:
    base=analyze_rules(source)
    existing=[x for x in base if x.status!="Missing"]
    for c in proposals.items:
        quote=c.source_quote.strip()
        if quote not in source: continue  # never display fabricated evidence
        # Match to a full source clause for context. A short quote cannot prove intent
        # in isolation, especially if elsewhere in that sentence it was negated.
        context=next((cl for cl in clauses(source) if quote in cl),quote)
        uncertain=bool(UNCERTAIN.search(context)) or bool(EXCLUSION.search(context)) or context.rstrip().endswith("?")
        if any(x.source_quote==quote or x.value.casefold()==quote.casefold() for x in existing): continue
        decision = c.decision if c.decision in FIELDS and FIELDS[c.decision][0]==c.category else c.category+" (AI review)"
        # For new AI-only items require human review; never infer a promise solely
        # from the model's confidence. Exact quote is the proposed value, not a paraphrase.
        existing.append(Item(category=c.category,decision=decision,value=quote,status="Unclear",
            source_quote=quote,explanation="AI-suggested evidence; verify client intent." if not uncertain else "AI-suggested evidence occurs in tentative or negative wording; verify intent.",checklist=False))
    return finalize(source, existing)

def readiness(items: list[Item]) -> dict[str,bool]:
    return {cat:any(i.category==cat and i.status=="Confirmed" for i in items)
            and not any(i.category==cat and i.status!="Confirmed" and i.decision!="Design preferences" for i in items)
            for cat in CATEGORIES}

def build_questions(items: list[Item]) -> list[Question]:
    deliverables=list(dict.fromkeys(i.value for i in items if i.status=="Confirmed" and i.category=="Deliverables"))
    impacts=deliverables or ["Project deliverable (not yet specified)"]
    result=[]; seen=set()
    for item in items:
        if item.status=="Confirmed" or item.decision in seen: continue
        seen.add(item.decision)
        _, priority, question, reason=FIELDS.get(item.decision,(item.category,"Important",f'Could you clarify what you mean by "{item.source_quote}"?', "Prevents assumptions about client intent."))
        if item.decision=="Core features" and item.status=="Unclear":
            terms=", ".join(dict.fromkeys(x.value for x in items if x.decision==item.decision and x.status=="Unclear"))
            question=f"Are these in scope for the first release, optional, or excluded: {terms}?"
        if item.decision=="Deadline" and item.status=="Unclear":
            dates=", ".join(dict.fromkeys(x.value for x in items if x.decision=="Deadline"))
            question=f"Please confirm the exact delivery date. The request mentions: {dates}."
        result.append(Question(decision=item.decision,question=question,priority=priority,impacts=impacts,reason=reason))
    order={"Blocker":0,"Important":1,"Preference":2}
    return sorted(result,key=lambda q:order[q.priority])

def checklist_text(items: list[Item]) -> str:
    lines=list(dict.fromkeys(i.value for i in items if i.status=="Confirmed" and i.checklist))
    return "\n".join(f"- [ ] {x}" for x in lines) or "No confirmed deliverable or feature identified. Confirm scope with the client."

def brief_text(items: list[Item], questions: list[Question] | None=None) -> str:
    lines=["PROJECT BRIEF — DRAFT FOR CLIENT REVIEW","", "Confirmed requirements"]
    confirmed=[i for i in items if i.status=="Confirmed"]
    lines += [f"- {i.value} ({i.category})" for i in confirmed] or ["- To be confirmed"]
    lines += ["","Unresolved decisions"]
    for i in items:
        if i.status!="Confirmed":
            lines.append(f"- {i.decision}: To be confirmed" + (f' (wording: "{i.source_quote}")' if i.source_quote else ""))
    lines += ["","Deliverables checklist",checklist_text(items),"","Client questions"]
    lines += [f"- [{q.priority}] {q.question}" for q in (questions if questions is not None else build_questions(items))]
    return "\n".join(lines)
