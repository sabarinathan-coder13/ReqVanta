
from __future__ import annotations

import pandas as pd
import streamlit as st

from reqvanta.analyzer import (
    analyze_request,
    apply_resolution,
    build_brief,
    readiness_label,
)

st.set_page_config(
    page_title="ReqVanta | Project Review",
    page_icon="R",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
:root {
    --navy:#071b31;
    --teal:#2ec4ce;
    --bg:#f1f5fb;
    --ink:#17324b;
}
html, body, [data-testid="stAppViewContainer"] {
    background:var(--bg);
    color:var(--ink);
}
[data-testid="stHeader"] { background:var(--navy); }
[data-testid="stSidebar"] {
    background:#e8eff8;
    border-right:1px solid #dce5ef;
}
[data-testid="stSidebar"] > div:first-child { padding-top:1rem; }
.brandbar {
    background:var(--navy);
    color:#fff;
    margin:-1rem -1rem 1.25rem -1rem;
    padding:12px 22px;
    display:flex;
    align-items:center;
    justify-content:space-between;
    min-height:48px;
}
.brand {
    color:var(--teal);
    font-weight:800;
    font-size:21px;
    letter-spacing:-.4px;
}
.workspace {
    font-size:10px;
    color:#c8d4e0;
    letter-spacing:.3px;
}
h1,h2,h3 { color:#17324b !important; }
h3 { font-size:1.15rem !important; }
.card {
    background:#fff;
    border:1px solid #dce5ed;
    border-radius:12px;
    padding:16px 17px;
    box-shadow:0 1px 2px rgba(15,35,55,.04);
}
.client-card {
    background:#fff;
    border:1px solid #dce5ed;
    border-radius:12px;
    padding:13px 16px;
}
.metric {
    border-radius:12px;
    padding:14px 16px;
    min-height:74px;
}
.metric.green { background:#e1f5ec; }
.metric.yellow { background:#fff1d4; }
.metric.red { background:#fce8e8; }
.metric .label {
    font-size:11px;
    font-weight:700;
    letter-spacing:.4px;
}
.metric .number {
    font-size:26px;
    font-weight:800;
    line-height:1.25;
    color:#17324b;
}
.metric .sub {
    font-size:10px;
    color:#6b7d8d;
}
.status {
    font-size:10px;
    font-weight:800;
    letter-spacing:.35px;
}
.status.confirmed { color:#19845b; }
.status.unclear { color:#b87918; }
.status.missing { color:#b64d55; }
.priority {
    display:inline-block;
    border-radius:5px;
    padding:4px 8px;
    font-size:9px;
    font-weight:800;
}
.priority.high { background:#fff0d5; color:#a96a12; }
.priority.medium { background:#ddf7f7; color:#138c94; }
.priority.low { background:#edf1f6; color:#657589; }
.readiness {
    font-size:26px;
    font-weight:800;
    color:#b87918;
}
.small-muted { color:#738397; font-size:10px; }
.stButton > button {
    border-radius:8px;
    border:0;
    font-weight:700;
}
.stButton > button[kind="primary"] {
    background:#2ec4ce;
    color:#06243a;
}
.bottom-actions {
    background:#0b2947;
    color:white;
    border-radius:9px;
    padding:10px;
    text-align:center;
    font-size:11px;
    font-weight:800;
}
div[data-testid="stDataFrame"] { background:white; }
hr { border-color:#dce5ed; }
section[data-testid="stMain"] > div { padding-top:0.5rem; }
@media (max-width: 900px) {
    .brandbar {
        margin-left:-.5rem;
        margin-right:-.5rem;
    }
}
</style>
""", unsafe_allow_html=True)


# SESSION STATE
if "request_text" not in st.session_state:
    st.session_state.request_text = (
        "Build a modern e-commerce website quickly with payment integration."
    )

if "analysis" not in st.session_state:
    st.session_state.analysis = analyze_request(
        st.session_state.request_text,
        "E-commerce website"
    )

if "project_type" not in st.session_state:
    st.session_state.project_type = "E-commerce website"

if "page" not in st.session_state:
    st.session_state.page = "Requirements"

if "brief_text" not in st.session_state:
    st.session_state.brief_text = ""


# SIDEBAR
with st.sidebar:
    st.markdown("### WORKSPACE")

    for p, ico in [
        ("Overview", "◼"),
        ("Requirements", "▪"),
        ("Conflicts", "▪"),
        ("Questions", "▪"),
        ("Project brief", "▪"),
    ]:
        if st.button(
            f"{ico}  {p}",
            key=f"nav_{p}",
            use_container_width=True,
            type=(
                "primary"
                if st.session_state.page == p
                else "secondary"
            ),
        ):
            st.session_state.page = p
            st.rerun()

    st.markdown(
        """
        <div style='height:300px'></div>
        <div class='small-muted'>DEMO PROJECT</div>
        <b style='font-size:12px'>E-commerce website</b>
        """,
        unsafe_allow_html=True,
    )


# HEADER
st.markdown(
    """
    <div class='brandbar'>
        <span class='brand'>ReqVanta</span>
        <span class='workspace'>
            WORKSPACE&nbsp; / &nbsp;PROJECT REVIEW
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("### Requirement review")


# CLIENT REQUEST INPUT
with st.container():
    st.markdown(
        "<div class='client-card'>",
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(
        [5, 1.05],
        vertical_alignment="center",
    )

    with c1:
        st.markdown(
            "<div class='small-muted' style='font-weight:800'>CLIENT REQUEST</div>",
            unsafe_allow_html=True,
        )

        request = st.text_area(
            "Client request",
            value=st.session_state.request_text,
            height=56,
            label_visibility="collapsed",
            key="request_input",
        )

    with c2:
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

        reanalyse = st.button(
            "RE-ANALYSE",
            type="primary",
            use_container_width=True,
        )

    st.markdown("</div>", unsafe_allow_html=True)


# RE-ANALYSE
if reanalyse:
    try:
        st.session_state.request_text = request

        project_type = (
            "E-commerce website"
            if (
                "e-commerce" in request.lower()
                or " ecommerce" in request.lower()
            )
            else "Website"
        )

        st.session_state.project_type = project_type

        st.session_state.analysis = analyze_request(
            request,
            project_type,
        )

        st.session_state.brief_text = build_brief(
            st.session_state.analysis
        )

        st.rerun()

    except ValueError as error:
        st.error(str(error))


# CURRENT ANALYSIS
result = st.session_state.analysis
counts = result["counts"]
score = result["readiness"]
label = readiness_label(result)


# METRICS
m1, m2, m3 = st.columns(3, gap="small")

for col, cls, title, number, sub in [
    (
        m1,
        "green",
        "CONFIRMED",
        counts["Confirmed"],
        "Supported by source text",
    ),
    (
        m2,
        "yellow",
        "UNCLEAR",
        counts["Unclear"],
        "Needs clarification",
    ),
    (
        m3,
        "red",
        "MISSING",
        counts["Missing"],
        "Not stated in request",
    ),
]:
    with col:
        st.markdown(
            f"""
            <div class='metric {cls}'>
                <div class='label'>{title}</div>
                <div style='display:flex;align-items:end;justify-content:space-between'>
                    <div class='number'>{number:02d}</div>
                    <div class='sub'>{sub}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


st.write("")


# OVERVIEW AND REQUIREMENTS
if st.session_state.page in ("Overview", "Requirements"):

    left, right = st.columns(
        [1.65, 1],
        gap="small",
    )

    with left:
        st.markdown(
            "<div class='card'>",
            unsafe_allow_html=True,
        )

        st.markdown(
            "**Requirement checklist** "
            "<span class='small-muted' style='float:right'>STATUS + EVIDENCE</span>",
            unsafe_allow_html=True,
        )

        for item in result["requirements"]:
            status = item["status"].lower()

            st.markdown(
                f"""
                <div style='padding:8px 0;border-bottom:1px solid #edf1f5'>
                    <div style='display:flex;justify-content:space-between;gap:8px'>
                        <b style='font-size:12px'>{item['field']}</b>
                        <span class='status {status}'>
                            {item['status'].upper()}
                        </span>
                    </div>
                    <div class='small-muted'>
                        {item['evidence'] if item['evidence'] else 'Not provided'}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown(
            "<div class='card'>",
            unsafe_allow_html=True,
        )

        st.markdown("**Readiness**")

        st.markdown(
            f"""
            <div class='readiness'>
                {score:.0f}%
                <span class='small-muted' style='font-size:10px;font-weight:500'>
                    {label.upper()}
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.progress(score / 100)

        st.markdown(
            f"""
            <div class='small-muted'>
                {counts['Confirmed']} confirmed +
                {counts['Unclear']} unclear +
                {counts['Missing']} missing
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("</div>", unsafe_allow_html=True)

        high = next(
            (
                q for q in result["questions"]
                if q["priority"] == "High"
            ),
            None,
        )

        if high:
            st.markdown(
                """
                <div style='height:12px'></div>
                <div class='card' style='background:#fff1d4;border:0'>
                """,
                unsafe_allow_html=True,
            )

            st.markdown("**OPEN QUESTION · HIGH**")
            st.markdown(high["question"])
            st.markdown("</div>", unsafe_allow_html=True)

    st.write("")

    c1, c2 = st.columns(
        [1, 1],
        gap="small",
    )

    with c1:
        st.markdown(
            "<div class='card'>",
            unsafe_allow_html=True,
        )

        st.markdown("**Conflict detector**")

        unresolved_conflicts = [
            conflict
            for conflict in result["conflicts"]
            if not conflict.get("resolved", False)
        ]

        if unresolved_conflicts:
            for conflict in unresolved_conflicts:
                st.markdown(
                    "<span class='priority high'>HIGH PRIORITY</span>",
                    unsafe_allow_html=True,
                )

                st.write(conflict["description"])

                st.caption(
                    "Evidence: " + " / ".join(conflict["phrases"])
                )

                st.markdown(
                    "**Ask:** " + conflict["question"]
                )

        else:
            st.markdown(
                "<span class='small-muted'>"
                "No unresolved conflicts. Resolved conflicts remain in the audit trail."
                "</span>",
                unsafe_allow_html=True,
            )

        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown(
            "<div class='card'>",
            unsafe_allow_html=True,
        )

        st.markdown("**Clarification queue**")

        for q in result["questions"]:
            st.markdown(
                f"""
                <div style='display:flex;gap:12px;padding:7px 0'>
                    <span class='priority {q['priority'].lower()}'>
                        {q['priority'].upper()}
                    </span>
                    <span style='font-size:11px'>
                        {q['question']}
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        if not result["questions"]:
            st.caption("No clarification questions generated.")

        st.markdown("</div>", unsafe_allow_html=True)


# CONFLICTS PAGE
elif st.session_state.page == "Conflicts":

    st.markdown("### Conflict detector")

    unresolved_conflicts = [
        conflict
        for conflict in result["conflicts"]
        if not conflict.get("resolved", False)
    ]

    if not unresolved_conflicts:
        st.success(
            "No unresolved conflicts. Resolved conflicts remain "
            "available in the project brief audit record."
        )

    for conflict in unresolved_conflicts:

        with st.container(border=True):

            st.markdown(
                f"""
                **{conflict['field']}** ·
                <span class='priority high'>HIGH PRIORITY</span>
                """,
                unsafe_allow_html=True,
            )

            st.write(conflict["description"])

            st.write(
                "Evidence: " + "  |  ".join(conflict["phrases"])
            )

            st.write("**Question:** " + conflict["question"])

            options = conflict["resolution_options"]

            choice = st.radio(
                "Choose the value to use in the editable brief",
                options,
                key="resolve_" + conflict["id"],
            )

            if st.button(
                "Apply resolution",
                key="apply_" + conflict["id"],
            ):

                try:
                    st.session_state.analysis = apply_resolution(
                        st.session_state.analysis,
                        conflict["id"],
                        choice,
                    )

                    st.session_state.brief_text = build_brief(
                        st.session_state.analysis
                    )

                    st.success(
                        "Resolution applied. The selected value is confirmed; "
                        "original evidence is preserved in the audit record."
                    )

                    st.rerun()

                except ValueError as error:
                    st.error(str(error))


# QUESTIONS PAGE
elif st.session_state.page == "Questions":

    st.markdown("### Clarification queue")

    st.caption(
        "Maximum seven questions · High, then Medium, then Low"
    )

    for i, q in enumerate(result["questions"], 1):

        with st.container(border=True):

            st.markdown(
                f"""
                **{i}.**
                <span class='priority {q['priority'].lower()}'>
                    {q['priority'].upper()}
                </span>
                """,
                unsafe_allow_html=True,
            )

            st.write(q["question"])

    questions_text = "\n".join(
        f"{q['priority']}: {q['question']}"
        for q in result["questions"]
    )

    st.text_area(
        "Copy questions",
        value=questions_text,
        height=160,
    )


# PROJECT BRIEF PAGE
elif st.session_state.page == "Project brief":

    st.markdown("### Project brief")

    if not st.session_state.brief_text:
        st.session_state.brief_text = build_brief(result)

    st.caption(
        "Editable draft · unresolved items remain marked To be confirmed"
    )

    st.session_state.brief_text = st.text_area(
        "Edit project brief",
        value=st.session_state.brief_text,
        height=420,
    )

    st.download_button(
        "DOWNLOAD BRIEF (.txt)",
        st.session_state.brief_text,
        file_name="reqvanta_project_brief.txt",
        mime="text/plain",
    )


# BOTTOM ACTIONS
st.write("")

st.markdown(
    """
    <div class='bottom-actions'>
        EDIT BRIEF　·　EXPORT CHECKLIST　·　COPY QUESTIONS
    </div>
    """,
    unsafe_allow_html=True,
)

a1, a2, a3 = st.columns(3)

with a1:
    if st.button("EDIT BRIEF", use_container_width=True):
        st.session_state.page = "Project brief"

        if not st.session_state.brief_text:
            st.session_state.brief_text = build_brief(result)

        st.rerun()

with a2:
    csv = pd.DataFrame(
        result["requirements"]
    ).to_csv(index=False).encode("utf-8")

    st.download_button(
        "EXPORT CHECKLIST",
        csv,
        file_name="reqvanta_checklist.csv",
        mime="text/csv",
        use_container_width=True,
    )

with a3:
    qtxt = "\n".join(
        f"{q['priority']}: {q['question']}"
        for q in result["questions"]
    )

    st.code(
        qtxt or "No questions",
        language=None,
    )
