from __future__ import annotations

import html
import streamlit as st

from reqvanta.analyzer import analyze_request, apply_resolution, build_brief, readiness_label
from reqvanta.checklists import PROJECT_TYPES
from reqvanta.exporters import build_checklist_csv

st.set_page_config(page_title="ReqVanta | Project Review", page_icon="R", layout="wide", initial_sidebar_state="expanded")

# Visual system follows the supplied Round 1 reference. Existing page regions are retained.
st.markdown("""
<style>
:root { --navy:#071b31; --teal:#2ec4ce; --bg:#f1f5fb; --ink:#17324b; }
html, body, [data-testid="stAppViewContainer"] { background:var(--bg); color:var(--ink); }
[data-testid="stHeader"] { background:var(--navy); }
[data-testid="stSidebar"] { background:#e8eff8; border-right:1px solid #dce5ef; }
[data-testid="stSidebar"] > div:first-child { padding-top:1rem; }
.brandbar { background:var(--navy); color:#fff; margin:-1rem -1rem 1.25rem -1rem; padding:12px 22px; display:flex; align-items:center; justify-content:space-between; min-height:48px; }
.brand { color:var(--teal); font-weight:800; font-size:21px; letter-spacing:-.4px; }
.workspace { font-size:10px; color:#c8d4e0; letter-spacing:.3px; }
h1,h2,h3 { color:#17324b !important; } h3 { font-size:1.15rem !important; }
.card { background:#fff; border:1px solid #dce5ed; border-radius:12px; padding:16px 17px; box-shadow:0 1px 2px rgba(15,35,55,.04); }
.client-card { background:#fff; border:1px solid #dce5ed; border-radius:12px; padding:13px 16px; }
.metric { border-radius:12px; padding:14px 16px; min-height:74px; }
.metric.green { background:#e1f5ec; } .metric.yellow { background:#fff1d4; } .metric.red { background:#fce8e8; }
.metric .label { font-size:11px; font-weight:700; letter-spacing:.4px; }
.metric .number { font-size:26px; font-weight:800; line-height:1.25; color:#17324b; }
.metric .sub { font-size:10px; color:#6b7d8d; }
.status { font-size:10px; font-weight:800; letter-spacing:.35px; }
.status.confirmed { color:#19845b; } .status.unclear { color:#b87918; } .status.missing { color:#b64d55; }
.priority { display:inline-block; border-radius:5px; padding:4px 8px; font-size:9px; font-weight:800; }
.priority.high { background:#fff0d5; color:#a96a12; } .priority.medium { background:#ddf7f7; color:#138c94; } .priority.low { background:#edf1f6; color:#657589; }
.readiness { font-size:26px; font-weight:800; color:#b87918; }
.small-muted { color:#738397; font-size:10px; }
.stButton > button { border-radius:8px; border:0; font-weight:700; }
.stButton > button[kind="primary"] { background:#2ec4ce; color:#06243a; }
.bottom-actions { background:#0b2947; color:white; border-radius:9px; padding:10px; text-align:center; font-size:11px; font-weight:800; }
div[data-testid="stDataFrame"] { background:white; } hr { border-color:#dce5ed; }
section[data-testid="stMain"] > div { padding-top:0.5rem; }
@media (max-width: 900px) { .brandbar { margin-left:-.5rem; margin-right:-.5rem; } }
</style>
""", unsafe_allow_html=True)

DEFAULT_REQUEST = "Build a modern e-commerce website quickly with payment integration."
if "request_text" not in st.session_state:
    st.session_state.request_text = DEFAULT_REQUEST
if "project_type" not in st.session_state:
    st.session_state.project_type = "Website"
if "analysis" not in st.session_state:
    st.session_state.analysis = analyze_request(st.session_state.request_text, st.session_state.project_type)
if "page" not in st.session_state:
    st.session_state.page = "Requirements"
if "brief_text" not in st.session_state:
    st.session_state.brief_text = build_brief(st.session_state.analysis)
if "analysis_error" not in st.session_state:
    st.session_state.analysis_error = ""

with st.sidebar:
    st.markdown("### WORKSPACE")
    for page_name, icon in [("Overview", "◼"), ("Requirements", "▪"), ("Conflicts", "▪"), ("Questions", "▪"), ("Project brief", "▪")]:
        if st.button(f"{icon}  {page_name}", key=f"nav_{page_name}", use_container_width=True,
                     type="primary" if st.session_state.page == page_name else "secondary"):
            st.session_state.page = page_name
            st.rerun()
    st.markdown("<div style='height:220px'></div><div class='small-muted'>CURRENT PROJECT</div>" +
                f"<b style='font-size:12px'>{html.escape(st.session_state.project_type)}</b>", unsafe_allow_html=True)

st.markdown("<div class='brandbar'><span class='brand'>ReqVanta</span><span class='workspace'>WORKSPACE&nbsp; / &nbsp;PROJECT REVIEW</span></div>", unsafe_allow_html=True)
st.markdown("### Requirement review")

with st.container():
    st.markdown("<div class='client-card'>", unsafe_allow_html=True)
    left, right = st.columns([4, 1.4], vertical_alignment="center")
    with left:
        st.markdown("<div class='small-muted' style='font-weight:800'>CLIENT REQUEST</div>", unsafe_allow_html=True)
        request = st.text_area("Client request", value=st.session_state.request_text, height=86,
                               label_visibility="collapsed", key="request_input",
                               placeholder="Paste the client's project description here...")
    with right:
        st.markdown("<div class='small-muted' style='font-weight:800'>PROJECT TYPE</div>", unsafe_allow_html=True)
        selected_type = st.selectbox("Project type", PROJECT_TYPES,
                                     index=PROJECT_TYPES.index(st.session_state.project_type),
                                     label_visibility="collapsed", key="project_type_input")
        st.caption("The selected checklist is applied when you analyse the request.")
        analyse = st.button("ANALYSE REQUEST", type="primary", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

if analyse:
    try:
        new_result = analyze_request(request, selected_type)
        st.session_state.request_text = request.strip()
        st.session_state.project_type = selected_type
        st.session_state.analysis = new_result
        st.session_state.brief_text = build_brief(new_result)
        st.session_state.brief_editor = st.session_state.brief_text
        st.session_state.analysis_error = ""
    except ValueError as exc:
        st.session_state.analysis_error = str(exc)
    except Exception:
        st.session_state.analysis_error = "ReqVanta could not analyse this request. Please review the input and try again."
    st.rerun()

if st.session_state.analysis_error:
    st.error(st.session_state.analysis_error)

result = st.session_state.analysis
counts = result["counts"]
score = result["readiness"]
label = readiness_label(result)

m1, m2, m3 = st.columns(3, gap="small")
for col, css_class, title, number, subtitle in [
    (m1, "green", "CONFIRMED", counts["Confirmed"], "Supported by source text"),
    (m2, "yellow", "UNCLEAR", counts["Unclear"], "Needs clarification"),
    (m3, "red", "MISSING", counts["Missing"], "Not stated in request")]:
    with col:
        st.markdown(f"<div class='metric {css_class}'><div class='label'>{title}</div><div style='display:flex;align-items:end;justify-content:space-between'><div class='number'>{number:02d}</div><div class='sub'>{subtitle}</div></div></div>", unsafe_allow_html=True)

st.write("")
if st.session_state.page in ("Overview", "Requirements"):
    left, right = st.columns([1.65, 1], gap="small")
    with left:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**Requirement checklist** <span class='small-muted' style='float:right'>STATUS + EVIDENCE</span>", unsafe_allow_html=True)
        for item in result["requirements"]:
            status = item["status"].lower()
            field = html.escape(item["field"])
            evidence = html.escape(item["evidence"] or "Not provided")
            st.markdown(f"<div style='padding:8px 0;border-bottom:1px solid #edf1f5'><div style='display:flex;justify-content:space-between;gap:8px'><b style='font-size:12px'>{field}</b><span class='status {status}'>{status.upper()}</span></div><div class='small-muted'>{evidence}</div></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**Readiness**")
        st.markdown(f"<div class='readiness'>{score:.0f}% <span class='small-muted' style='font-size:10px;font-weight:500'>{html.escape(label.upper())}</span></div>", unsafe_allow_html=True)
        st.progress(min(1.0, max(0.0, score / 100)))
        st.markdown(f"<div class='small-muted'>{counts['Confirmed']} confirmed + {counts['Unclear']} unclear + {counts['Missing']} missing</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        high = next((q for q in result["questions"] if q["priority"] == "High"), None)
        if high:
            st.markdown("<div style='height:12px'></div><div class='card' style='background:#fff1d4;border:0'>", unsafe_allow_html=True)
            st.markdown("**OPEN QUESTION · HIGH**")
            st.write(high["question"])
            st.markdown("</div>", unsafe_allow_html=True)
    st.write("")
    c1, c2 = st.columns([1, 1], gap="small")
    with c1:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**Conflict detector**")
        if result["conflicts"]:
            for conflict in result["conflicts"]:
                st.markdown(f"<span class='priority high'>{html.escape(conflict['severity'].upper())} PRIORITY</span>", unsafe_allow_html=True)
                st.write(conflict["description"])
                st.caption("Evidence: " + " / ".join(conflict["phrases"]))
                st.markdown("**Ask:** " + conflict["question"])
        else:
            st.caption("No supported conflict detected in this request.")
        st.markdown("</div>", unsafe_allow_html=True)
    with c2:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**Clarification queue**")
        for question in result["questions"]:
            st.markdown(f"<div style='display:flex;gap:12px;padding:7px 0'><span class='priority {question['priority'].lower()}'>{question['priority'].upper()}</span><span style='font-size:11px'>{html.escape(question['question'])}</span></div>", unsafe_allow_html=True)
        if not result["questions"]:
            st.caption("No clarification questions generated. Review the checklist before proceeding.")
        st.markdown("</div>", unsafe_allow_html=True)

elif st.session_state.page == "Conflicts":
    st.markdown("### Conflict detector")
    if not result["conflicts"]:
        st.info("No supported conflict detected. This does not guarantee the request is contradiction-free.")
    for conflict in result["conflicts"]:
        with st.container(border=True):
            st.markdown(f"**{conflict['field']}** · <span class='priority {conflict['severity'].lower()}'>{conflict['severity'].upper()} PRIORITY</span>", unsafe_allow_html=True)
            st.write(conflict["description"])
            st.write("Evidence: " + "  |  ".join(conflict["phrases"]))
            st.write("**Question:** " + conflict["question"])
            if conflict.get("resolved"):
                st.success("Resolved by user: " + conflict.get("selected_value", ""))
            else:
                options = conflict["resolution_options"]
                choice = st.radio("Choose the value to use in the editable brief", options, key="resolve_" + conflict["id"])
                if st.button("Apply resolution", key="apply_" + conflict["id"]):
                    try:
                        st.session_state.analysis = apply_resolution(st.session_state.analysis, conflict["id"], choice)
                        st.session_state.brief_text = build_brief(st.session_state.analysis)
                        st.session_state.brief_editor = st.session_state.brief_text
                        st.success("Resolution applied. Original evidence remains in the conflict audit.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

elif st.session_state.page == "Questions":
    st.markdown("### Clarification queue")
    st.caption("Prioritized questions · High, then Medium, then Low")
    if not result["questions"]:
        st.info("No open clarification questions. Check that the request contains enough detail before starting work.")
    for index, question in enumerate(result["questions"], 1):
        with st.container(border=True):
            st.markdown(f"**{index}.** <span class='priority {question['priority'].lower()}'>{question['priority'].upper()}</span>", unsafe_allow_html=True)
            st.write(question["question"])
    questions_text = "\n".join(f"{q['priority']}: {q['question']}" for q in result["questions"])
    if questions_text:
        st.text_area("Copy clarification questions", value=questions_text, height=160)

elif st.session_state.page == "Project brief":
    st.markdown("### Project brief")
    st.caption("Editable draft · unresolved items remain marked for confirmation")
    edited = st.text_area("Edit project brief", value=st.session_state.brief_text or build_brief(result), height=420, key="brief_editor")
    st.session_state.brief_text = edited
    st.download_button("DOWNLOAD BRIEF (.md)", edited, file_name="reqvanta_project_brief.md", mime="text/markdown")

# All bottom actions perform real operations; copy uses Streamlit's native code-copy affordance.
st.write("")
st.markdown("<div class='bottom-actions'>EDIT BRIEF　·　EXPORT CHECKLIST　·　COPY QUESTIONS</div>", unsafe_allow_html=True)
a1, a2, a3 = st.columns(3)
with a1:
    if st.button("EDIT BRIEF", use_container_width=True):
        st.session_state.page = "Project brief"
        st.rerun()
with a2:
    checklist_csv = build_checklist_csv(result["requirements"])
    st.download_button("EXPORT CHECKLIST", checklist_csv, file_name="reqvanta_checklist.csv", mime="text/csv", use_container_width=True)
with a3:
    questions_text = "\n".join(f"{q['priority']}: {q['question']}" for q in result["questions"])
    st.code(questions_text or "No open questions.", language=None)

st.caption("ReqVanta is a decision-support checklist. Confirm ambiguous evidence and resolve conflicts with the client before development.")
