    (m3,"red","MISSING",counts["Missing"],"Not stated in request")]:
    with col:
        st.markdown(f"<div class='metric {cls}'><div class='label'>{title}</div><div style='display:flex;align-items:end;justify-content:space-between'><div class='number'>{n:02d}</div><div class='sub'>{sub}</div></div></div>", unsafe_allow_html=True)

st.write("")
if st.session_state.page in ("Overview","Requirements"):
    left, right = st.columns([1.65,1], gap="small")
    with left:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**Requirement checklist** <span class='small-muted' style='float:right'>STATUS + EVIDENCE</span>", unsafe_allow_html=True)
        for item in result["requirements"]:
            status = item["status"].lower()
            st.markdown(f"""
            <div style='padding:8px 0;border-bottom:1px solid #edf1f5'>
              <div style='display:flex;justify-content:space-between;gap:8px'>
                <b style='font-size:12px'>{item['field']}</b><span class='status {status}'>{item['status'].upper()}</span>
              </div>
              <div class='small-muted'>{item['evidence'] if item['evidence'] else 'Not provided'}</div>
            </div>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**Readiness**")
        st.markdown(f"<div class='readiness'>{score:.0f}% <span class='small-muted' style='font-size:10px;font-weight:500'>{label.upper()}</span></div>", unsafe_allow_html=True)
        st.progress(score/100)
        st.markdown(f"<div class='small-muted'>{counts['Confirmed']} confirmed + {counts['Unclear']} unclear + {counts['Missing']} missing</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        high = next((q for q in result["questions"] if q["priority"]=="High"), None)
        if high:
            st.markdown("<div style='height:12px'></div><div class='card' style='background:#fff1d4;border:0'>", unsafe_allow_html=True)
            st.markdown("**OPEN QUESTION · HIGH**")
            st.markdown(high["question"])
            st.markdown("</div>", unsafe_allow_html=True)
    st.write("")
    c1,c2 = st.columns([1,1], gap="small")
    with c1:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**Conflict detector**")
        unresolved_conflicts = [
            conflict for conflict in result["conflicts"]
            if not conflict.get("resolved", False)
        ]
        if unresolved_conflicts:
            for conflict in unresolved_conflicts:
                st.markdown("<span class='priority high'>HIGH PRIORITY</span>", unsafe_allow_html=True)
                st.write(conflict["description"])
                st.caption("Evidence: " + " / ".join(conflict["phrases"]))
                st.markdown("**Ask:** " + conflict["question"])
        else:
            st.markdown("<span class='small-muted'>No supported conflict detected in this request.</span>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with c2:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**Clarification queue**")
        for q in result["questions"]:
            st.markdown(f"<div style='display:flex;gap:12px;padding:7px 0'><span class='priority {q['priority'].lower()}'>{q['priority'].upper()}</span><span style='font-size:11px'>{q['question']}</span></div>", unsafe_allow_html=True)
        if not result["questions"]:
            st.caption("No clarification questions generated.")
        st.markdown("</div>", unsafe_allow_html=True)

elif st.session_state.page == "Conflicts":
    st.markdown("### Conflict detector")
    unresolved_conflicts = [
        conflict for conflict in result["conflicts"]
        if not conflict.get("resolved", False)
    ]

    if not unresolved_conflicts:
        st.success("No unresolved conflicts. Resolved conflicts remain available in the project brief audit record.")

    for conflict in unresolved_conflicts:
        with st.container(border=True):
            st.markdown(f"**{conflict['field']}** · <span class='priority high'>HIGH PRIORITY</span>", unsafe_allow_html=True)
            st.write(conflict["description"])
            st.write("Evidence: " + "  |  ".join(conflict["phrases"]))
            st.write("**Question:** " + conflict["question"])
            options = conflict["resolution_options"]
            choice = st.radio("Choose the value to use in the editable brief", options, key="resolve_"+conflict["id"])
            if st.button("Apply resolution", key="apply_"+conflict["id"]):
                st.session_state.analysis = apply_resolution(st.session_state.analysis, conflict["id"], choice)
                st.session_state.brief_text = build_brief(st.session_state.analysis)
                st.success("Resolution applied. The selected value is confirmed; original evidence is preserved in the audit record.")
                st.rerun()

elif st.session_state.page == "Questions":
    st.markdown("### Clarification queue")
    st.caption("Maximum seven questions · High, then Medium, then Low")
    for i,q in enumerate(result["questions"],1):
        with st.container(border=True):
            st.markdown(f"**{i}.** <span class='priority {q['priority'].lower()}'>{q['priority'].upper()}</span>", unsafe_allow_html=True)
            st.write(q["question"])
    questions_text = "\n".join(f"{q['priority']}: {q['question']}" for q in result["questions"])
    st.text_area("Copy questions", value=questions_text, height=160)

elif st.session_state.page == "Project brief":
    st.markdown("### Project brief")
    if not st.session_state.brief_text:
        st.session_state.brief_text = build_brief(result)
    st.caption("Editable draft · unresolved items remain marked To be confirmed")
    st.session_state.brief_text = st.text_area("Edit project brief", value=st.session_state.brief_text, height=420)
    st.download_button("DOWNLOAD BRIEF (.txt)", st.session_state.brief_text, file_name="reqvanta_project_brief.txt", mime="text/plain")

# Bottom actions preserve the screenshot's dark full-width action bar.
st.write("")
st.markdown("<div class='bottom-actions'>EDIT BRIEF　·　EXPORT CHECKLIST　·　COPY QUESTIONS</div>", unsafe_allow_html=True)
a1,a2,a3 = st.columns(3)
with a1:
    if st.button("EDIT BRIEF", use_container_width=True):
        st.session_state.page = "Project brief"
        if not st.session_state.brief_text: st.session_state.brief_text = build_brief(result)
        st.rerun()
with a2:
    csv = pd.DataFrame(result["requirements"]).to_csv(index=False).encode("utf-8")
    st.download_button("EXPORT CHECKLIST", csv, file_name="reqvanta_checklist.csv", mime="text/csv", use_container_width=True)
with a3:
    qtxt = "\n".join(f"{q['priority']}: {q['question']}" for q in result["questions"])
    st.code(qtxt or "No questions", language=None)
