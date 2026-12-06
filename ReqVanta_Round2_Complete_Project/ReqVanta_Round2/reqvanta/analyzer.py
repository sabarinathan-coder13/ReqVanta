"""Deterministic, evidence-first MVP analysis for ReqVanta."""
from __future__ import annotations
import re
from datetime import date
from copy import deepcopy

FIELDS = [
    ("R01", "Page list"),
    ("R02", "Features and functionality"),
    ("R03", "Design reference"),
    ("R04", "Payment / integration"),
    ("R05", "Content owner"),
    ("R06", "Delivery deadline"),
    ("R07", "Budget"),
    ("R08", "Hosting and domain"),
    ("R09", "Revisions"),
    ("R10", "Acceptance criteria"),
]

def _matches(text, pattern, flags=re.I):
    return list(re.finditer(pattern, text, flags))

def _snips(text, matches):
    return list(dict.fromkeys(m.group(0).strip() for m in matches))

def _money(text):
    pat = r"(?:INR|Rs\.?|₹|USD|EUR|GBP|\\$)\s*[\d,]+(?:\.\d{1,2})?"
    return _matches(text, pat)

def _dates(text):
    patterns = [
        r"\b\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}\b",
        r"\b\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b",
        r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2}(?:,\s*\d{4})?\b",
        r"\b\d{4}-\d{2}-\d{2}\b",
    ]
    found = []
    for p in patterns: found.extend(_matches(text,p))
    # retain non-overlapping matches in source order
    out=[]; used=set()
    for m in sorted(found,key=lambda x:x.start()):
        key=(m.start(),m.end())
        if key not in used and not any(a < m.end() and m.start() < b for a,b in used):
            out.append(m); used.add(key)
    return out

def _page_conflict(text):
    count_matches = _matches(text, r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:pages?|screens?)\b")
    names = []
    for m in _matches(text, r"\b(?:Home|About|Services|Contact|Products|Pricing|Projects|Portfolio|Blog|FAQ|Checkout|Cart)\b"):
        names.append(m)
    # Avoid counting same repeated page name.
    unique = list(dict.fromkeys(m.group(0).title() for m in names))
    if count_matches and len(unique) >= 2:
        words={"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,"eight":8,"nine":9,"ten":10}
        raw=count_matches[0].group(0).lower().split()[0]
        stated=int(raw) if raw.isdigit() else words.get(raw)
        if stated and stated != len(unique):
            return count_matches[0], unique, stated
    return None

def _budget_conflict(text, money_matches):
    if len(money_matches) < 2: return None
    # MVP only compare explicit cap/maximum against approved/final budget statements.
    cap = None; approved = None
    for m in money_matches:
        before=text[max(0,m.start()-55):m.start()].lower()
        after=text[m.end():min(len(text),m.end()+45)].lower()
        if any(k in before for k in ["approved","final","project budget is","budget is"]): approved=m
        elif any(k in before for k in ["not exceed","maximum","max","cap","must not"]): cap=m
    if cap and approved and cap.group(0) != approved.group(0):
        return cap, approved
    return None

def _date_conflict(text, dates):
    if len(dates) < 2: return None
    # Only compare dates when both are explicitly linked to launch/delivery.
    relevant=[]
    for m in dates:
        around=text[max(0,m.start()-45):min(len(text),m.end()+35)].lower()
        if any(k in around for k in ["launch","deliver","delivery","deadline","finish","due"]):
            relevant.append(m)
    if len(relevant)>=2 and relevant[0].group(0).lower()!=relevant[1].group(0).lower():
        return relevant[0],relevant[1]
    return None

def analyze_request(text: str, project_type: str = "Website") -> dict:
    text=(text or "").strip()
    if not text:
        raise ValueError("Please enter a client request before analysing.")
    if len(text)>12000:
        raise ValueError("Please keep the request under 12,000 characters.")
    reqs=[]
    def add(field, status, matches=None, reason=""):
        matches=matches or []
        evidence="; ".join(_snips(text,matches))
        reqs.append({"id":next(fid for fid,name in FIELDS if name==field),"field":field,
                     "value":evidence,"status":status,"evidence":evidence,"reason":reason,
                     "source_spans":[{"start":m.start(),"end":m.end(),"text":m.group(0)} for m in matches]})

    # Page list
    page_count=_matches(text,r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:pages?|screens?)\b")
    page_names=_matches(text,r"\b(?:Home|About|Services|Contact|Products|Pricing|Projects|Portfolio|Blog|FAQ|Checkout|Cart)\b")
    page_conf=_page_conflict(text)
    if page_conf:
        add("Page list","Unclear",[page_conf[0]]+page_names,"Stated page count differs from named pages.")
    elif page_count or page_names:
        add("Page list","Confirmed",page_count+page_names)
    else: add("Page list","Missing",reason="No page names or page count stated.")

    # Features
    feature_terms=r"\b(login|sign[- ]?up|search|cart|checkout|booking|dashboard|contact form|project gallery|gallery|upload|chat|wishlist|filter|payment gateway|email notification)\b"
    fm=_matches(text,feature_terms)
    if fm: add("Features and functionality","Confirmed",fm)
    else: add("Features and functionality","Missing",reason="No specific functions described.")

    # Design
    dm=_matches(text,r"\b(modern|minimal|clean|professional|responsive|dark|light|colour scheme|color scheme|theme|layout|design reference|reference website|inspiration)\b|https?://\S+")
    vague=_matches(text,r"\b(modern|beautiful|attractive|quickly|ASAP|soon|user[- ]friendly)\b")
    if dm:
        if _matches(text,r"https?://\S+|specific style|colour scheme|color scheme|layout and colours|layout and colors|design system",re.I):
            add("Design reference","Confirmed",dm)
        else: add("Design reference","Unclear",dm,"Subjective design language needs a concrete reference.")
    else: add("Design reference","Missing",reason="No design reference stated.")

    # Payment/integration
    pm=_matches(text,r"\b(payment|pay(?:ment)? integration|checkout|Razorpay|Stripe|gateway|UPI|API|integration)\b")
    if pm: add("Payment / integration","Confirmed",pm)
    else: add("Payment / integration","Missing",reason="No payment or integration requirement stated.")

    # Content owner
    cm=_matches(text,r"\b(?:I|we|client|you)\s+(?:will|shall)\s+(?:provide|supply)|\b(?:content|text|copy|images|photos|product descriptions)\s+(?:will be )?(?:provided|supplied) by\b|\b(?:provide|supply)\s+(?:all )?(?:the )?(?:content|text|copy|images|photos)\b")
    if cm: add("Content owner","Confirmed",cm)
    else: add("Content owner","Missing",reason="No content responsibility stated.")

    # Deadline
    dates=_dates(text)
    urgency=_matches(text,r"\b(quickly|ASAP|soon|as soon as possible|urgent|next week|next month)\b")
    deadline_context = any(k in text.lower() for k in ["deliver","delivery","deadline","launch","finish","due"])
    if dates and deadline_context:
        add("Delivery deadline","Confirmed",dates)
    elif urgency:
        add("Delivery deadline","Unclear",urgency,"Urgency is stated without a measurable date.")
    elif dates:
        add("Delivery deadline","Unclear",dates,"A date appears, but its delivery meaning is not explicit.")
    else: add("Delivery deadline","Missing",reason="No delivery date stated.")

    # Budget
    money=_money(text)
    if money:
        add("Budget","Confirmed",money)
    else: add("Budget","Missing",reason="No amount and currency stated.")

    # Hosting/domain
    hm=_matches(text,r"\b(hosting|hosted|deploy|deployment|domain|DNS|server|Vercel|Netlify|AWS|Cloudflare)\b")
    if hm: add("Hosting and domain","Confirmed",hm)
    else: add("Hosting and domain","Missing",reason="No hosting or domain responsibility stated.")

    # Revisions
    rm=_matches(text,r"\b(?:\d+|one|two|three|four|five|unlimited)\s+revision(?:s| rounds?)?\b|\brevision policy\b")
    if rm: add("Revisions","Confirmed",rm)
    else: add("Revisions","Missing",reason="No revision count or policy stated.")

    # Acceptance
    am=_matches(text,r"\b(approved when|acceptance criteria|sign[- ]?off|must pass|complete when|finished when|work is approved|success criteria|all .* work|all .* function)\b")
    if am: add("Acceptance criteria","Confirmed",am)
    else: add("Acceptance criteria","Missing",reason="No testable approval conditions stated.")

    conflicts=[]
    if page_conf:
        m,names,stated=page_conf
        conflicts.append({"id":"C01","field":"Page list","description":f"Quantity mismatch: {stated} pages stated, {len(names)} page names listed.",
          "phrases":[m.group(0),", ".join(names)],"question":f"Should the website contain {stated} or {len(names)} pages?",
          "resolution_options":[f"{stated} pages",f"{len(names)} pages"],"type":"page_count","resolved":False})
    bc=_budget_conflict(text,money)
    if bc:
        conflicts.append({"id":"C02","field":"Budget","description":"Budget cap and approved amount disagree.",
          "phrases":[bc[0].group(0),bc[1].group(0)],"question":f"Which budget should the brief use: {bc[0].group(0)} or {bc[1].group(0)}?",
          "resolution_options":[bc[0].group(0),bc[1].group(0)],"type":"budget","resolved":False})
    dc=_date_conflict(text,dates)
    if dc:
        conflicts.append({"id":"C03","field":"Delivery deadline","description":"Two different dates are tied to the delivery milestone.",
          "phrases":[dc[0].group(0),dc[1].group(0)],"question":"Which delivery date is correct?",
          "resolution_options":[dc[0].group(0),dc[1].group(0)],"type":"date","resolved":False})

    for c in conflicts:
        for item in reqs:
            if item["field"]==c["field"]:
                item["status"]="Unclear"
                item["reason"]=c["description"]
                item["evidence"]="; ".join(c["phrases"])
                item["conflict_ref"]=c["id"]

    questions=[]
    def q(priority, question, key):
        if question and not any(x["key"]==key for x in questions):
            questions.append({"priority":priority,"question":question,"key":key})
    for c in conflicts: q("High",c["question"],c["id"])
    if any(x["field"]=="Delivery deadline" and x["status"]=="Unclear" for x in reqs):
        q("High","What is the exact delivery date? What date do you mean by the stated urgency?","deadline")
    if any(x["field"]=="Payment / integration" and x["status"]=="Confirmed" for x in reqs):
        q("High","Which payment provider and payment methods are required?","payment_provider")
    if any(x["field"]=="Acceptance criteria" and x["status"]=="Missing" for x in reqs):
        q("High","What must be true for you to approve the finished website?","acceptance")
    if any(x["field"]=="Page list" and x["status"]=="Missing" for x in reqs) or any(x["field"]=="Features and functionality" and x["status"]=="Missing" for x in reqs):
        q("Medium","Which pages and specific functions are required at launch?","scope")
    if any(x["field"]=="Content owner" and x["status"]=="Missing" for x in reqs):
        q("Medium","Who will provide the text, images and other content?","content")
    if any(x["field"]=="Budget" and x["status"]=="Missing" for x in reqs):
        q("Medium","What budget and currency should the estimate use?","budget")
    if any(x["field"]=="Design reference" and x["status"]=="Unclear" for x in reqs):
        q("Low","What does the design description mean? Can you share one or two reference websites?","design")
    if any(x["field"]=="Hosting and domain" and x["status"]=="Missing" for x in reqs):
        q("Low","Who will provide the hosting and domain, and who will handle deployment?","hosting")
    if any(x["field"]=="Revisions" and x["status"]=="Missing" for x in reqs):
        q("Low","How many revision rounds are included?","revisions")
    rank={"High":0,"Medium":1,"Low":2}
    questions=sorted(questions,key=lambda x:rank[x["priority"]])[:7]
    for x in questions: x.pop("key",None)

    counts={s:sum(1 for x in reqs if x["status"]==s) for s in ["Confirmed","Unclear","Missing"]}
    readiness=(counts["Confirmed"]+0.5*counts["Unclear"])/10*100
    return {"project_type":project_type,"original_request":text,"requirements":reqs,"conflicts":conflicts,
            "questions":questions,"counts":counts,"readiness":readiness,"resolutions":[]}

def readiness_label(result):
    unresolved=any(not c.get("resolved") for c in result["conflicts"])
    open_high=any(q["priority"]=="High" for q in result["questions"])
    score=result["readiness"]
    if score>=80 and not unresolved and not open_high: return "Ready for user review"
    if score>=50: return "Needs clarification"
    return "Incomplete"

def apply_resolution(result, conflict_id, choice):
    data=deepcopy(result)
    for c in data["conflicts"]:
        if c["id"]==conflict_id:
            c["resolved"]=True; c["selected_value"]=choice
            data["resolutions"].append({"conflict_id":conflict_id,"selected_value":choice})
            for item in data["requirements"]:
                if item["field"]==c["field"]:
                    item["value"]=choice
                    item["status"]="Confirmed"
                    item["reason"]="User-selected resolution; original conflict evidence retained."
    # Remove the resolved conflict question, but retain the audit record.
    resolved_ids={c["id"] for c in data["conflicts"] if c.get("resolved")}
    data["questions"]=[q for q in data["questions"] if not any(q["question"]==c["question"] for c in data["conflicts"] if c["id"] in resolved_ids)]
    data["counts"]={s:sum(1 for x in data["requirements"] if x["status"]==s) for s in ["Confirmed","Unclear","Missing"]}
    data["readiness"]=(data["counts"]["Confirmed"]+0.5*data["counts"]["Unclear"])/10*100
    return data

def build_brief(result):
    lines=[f"# {result['project_type']} — Project Brief","",
      "## Original client request",result["original_request"],"",
      "## Requirements review"]
    for item in result["requirements"]:
        value=item["value"] or "To be confirmed"
        lines.append(f"- **{item['field']} — {item['status']}:** {value}")
    lines += ["","## Open clarification questions"]
    if result["questions"]:
        lines += [f"- **{q['priority']}:** {q['question']}" for q in result["questions"]]
    else: lines.append("- No open questions.")
    if result["conflicts"]:
        lines += ["","## Conflict audit"]
        for c in result["conflicts"]:
            lines.append(f"- {c['field']}: {'Resolved — '+c.get('selected_value','') if c.get('resolved') else 'Unresolved'}; evidence: {' / '.join(c['phrases'])}")
    lines += ["",f"## Readiness",f"{result['readiness']:.0f}% — {readiness_label(result)}","",
      "_Draft for human review. ReqVanta does not approve scope or invent missing details._"]
    return "\n".join(lines)
