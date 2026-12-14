import pytest

from reqvanta.analyzer import (
    analyze_request, apply_resolution, build_brief, readiness_label,
    normalize_text, MAX_REQUEST_LENGTH,
)
from reqvanta.checklists import PROJECT_TYPES, CHECKLISTS
from reqvanta.exporters import build_checklist_csv


def by_field(result, field):
    return next(item for item in result["requirements"] if item["field"] == field)


def test_round2_proposal_baseline_remains_20_percent():
    result = analyze_request("Build a modern e-commerce website quickly with payment integration.", "Website")
    assert result["counts"] == {"Confirmed": 1, "Unclear": 2, "Missing": 7}
    assert result["readiness"] == 20
    assert readiness_label(result) == "Incomplete"


@pytest.mark.parametrize("project_type", PROJECT_TYPES)
def test_each_project_type_has_ten_dedicated_checklist_items(project_type):
    result = analyze_request("Please build a project with a modern design and finish by 15 June 2027.", project_type)
    assert len(result["requirements"]) == len(CHECKLISTS[project_type])
    assert [item["field"] for item in result["requirements"]] == [x[1] for x in CHECKLISTS[project_type]]
    assert result["project_type"] == project_type


def test_mobile_app_specific_requirements_are_classified():
    result = analyze_request("Create an Android and iOS app with push notifications, offline mode and Firebase API integration.", "Mobile Application")
    assert by_field(result, "Platforms and device support")["status"] == "Confirmed"
    assert by_field(result, "Notifications and device capabilities")["status"] == "Confirmed"
    assert by_field(result, "Backend and API integration")["status"] == "Confirmed"


def test_portfolio_checklist_recognizes_projects_resume_and_social_links():
    result = analyze_request("Create my portfolio with an about me, project case studies, skills, resume download and LinkedIn link.", "Portfolio")
    assert by_field(result, "Profile and introduction")["status"] == "Confirmed"
    assert by_field(result, "Projects and case studies")["status"] == "Confirmed"
    assert by_field(result, "Resume and downloadable files")["status"] == "Confirmed"
    assert by_field(result, "Contact and social links")["status"] == "Confirmed"


def test_branding_checklist_recognizes_identity_and_guidelines():
    result = analyze_request("Create a logo, colour palette, typography system and brand guidelines for young customers.", "Branding Project")
    assert by_field(result, "Logo and visual identity")["status"] == "Confirmed"
    assert by_field(result, "Colour palette and typography")["status"] == "Confirmed"
    assert by_field(result, "Brand guidelines and usage")["status"] == "Confirmed"
    assert by_field(result, "Audience and positioning")["status"] == "Confirmed"


def test_synonyms_and_spelling_variants_are_recognized_with_original_evidence():
    result = analyze_request("The mobil app needs account creation and notifcation alerts; delivary by 2027-05-10.", "Mobile Application")
    assert by_field(result, "Core app features")["status"] == "Confirmed"
    assert "notifcation" in by_field(result, "Notifications and device capabilities")["evidence"]
    assert "delivary" in by_field(result, "Delivery deadline")["evidence"]


def test_relative_deadline_is_recognized():
    result = analyze_request("Deliver the Android application within 3 weeks.", "Mobile Application")
    assert by_field(result, "Delivery deadline")["status"] == "Confirmed"
    assert "within 3 weeks" in by_field(result, "Delivery deadline")["evidence"].lower()


def test_date_without_delivery_context_is_unclear_not_confirmed():
    result = analyze_request("The client meeting is on 15 June 2027.", "Website")
    assert by_field(result, "Delivery deadline")["status"] == "Unclear"


def test_date_conflict_is_detected():
    result = analyze_request("Launch by 15 June 2027. Delivery is required by 20 June 2027.", "Website")
    assert any(c["type"] == "deadline" for c in result["conflicts"])


def test_scope_conflict_is_detected():
    result = analyze_request("Build five pages: Home, About, Services, Contact, Products and Pricing.", "Website")
    assert any(c["type"] == "scope" for c in result["conflicts"])


def test_feature_contradiction_is_detected():
    result = analyze_request("Do not include login. The app must have login for every customer.", "Mobile Application")
    assert any(c["type"] == "feature" for c in result["conflicts"])


def test_feature_requirement_without_contradiction_is_not_flagged():
    result = analyze_request("The app must have login and profile management.", "Mobile Application")
    assert not any(c["type"] == "feature" for c in result["conflicts"])


def test_ownership_conflict_is_detected():
    result = analyze_request("The client will own the final source code. The developer will own all source code and deliverables.", "Website")
    assert any(c["type"] == "ownership" for c in result["conflicts"])


def test_budget_conflict_is_detected():
    result = analyze_request("The project budget must not exceed INR 20,000. The approved project budget is INR 30,000.", "Website")
    assert any(c["type"] == "budget" for c in result["conflicts"])


def test_invalid_or_empty_input_is_rejected_cleanly():
    with pytest.raises(ValueError):
        analyze_request("   ", "Website")
    with pytest.raises(ValueError):
        analyze_request(None, "Website")
    with pytest.raises(ValueError):
        analyze_request("hello", "Unsupported type")


def test_oversized_input_is_rejected_cleanly():
    with pytest.raises(ValueError, match="12,000"):
        analyze_request("x" * (MAX_REQUEST_LENGTH + 1), "Website")


def test_resolution_is_idempotent_and_keeps_audit_evidence():
    result = analyze_request("Do not include login. The app must have login.", "Mobile Application")
    conflict = next(c for c in result["conflicts"] if c["type"] == "feature")
    choice = conflict["resolution_options"][0]
    once = apply_resolution(result, conflict["id"], choice)
    twice = apply_resolution(once, conflict["id"], choice)
    assert once == twice
    assert once["conflicts"][0]["resolved"] is True
    assert once["conflicts"][0]["phrases"] == conflict["phrases"]


def test_resolution_rejects_unknown_conflict_and_invalid_choice():
    result = analyze_request("Launch by 15 June. Delivery by 20 June.", "Website")
    conflict = result["conflicts"][0]
    with pytest.raises(ValueError):
        apply_resolution(result, "missing", "anything")
    with pytest.raises(ValueError):
        apply_resolution(result, conflict["id"], "not an option")


def test_brief_contains_type_conflicts_and_clarification_questions():
    result = analyze_request("The client owns source files; the developer owns source files. Deliver by 15 June.", "Branding Project")
    brief = build_brief(result)
    assert "Branding Project" in brief
    assert "Conflicts and decisions" in brief
    assert "Open clarification questions" in brief


def test_repeated_analysis_is_deterministic():
    request = "Create a mobile app with login, push notifications and delivery within 2 weeks."
    assert analyze_request(request, "Mobile Application") == analyze_request(request, "Mobile Application")


def test_source_evidence_spans_point_to_original_input():
    request = "Build a mobil app with notifcation alerts."
    result = analyze_request(request, "Mobile Application")
    item = by_field(result, "Notifications and device capabilities")
    for span in item["source_spans"]:
        assert request[span["start"]:span["end"]] == span["text"]


def test_normalization_handles_known_spelling_variants():
    assert "mobile app" in normalize_text("mobil app")
    assert "notification" in normalize_text("notifcation")


def test_scope_conflict_with_two_explicit_quantities_is_detected():
    result = analyze_request("The first estimate says five pages; the final brief says seven pages.", "Website")
    assert any(c["type"] == "scope" for c in result["conflicts"])


def test_ordinal_and_weekday_deadlines_are_recognized():
    ordinal = analyze_request("The website must launch by 15th June 2027.", "Website")
    weekday = analyze_request("Deliver the mobile app by next Friday.", "Mobile Application")
    assert by_field(ordinal, "Delivery deadline")["status"] == "Confirmed"
    assert by_field(weekday, "Delivery deadline")["status"] == "Confirmed"


def test_all_four_main_journeys_produce_an_editable_brief():
    examples = {
        "Website": "Build a website with Home and Contact pages, responsive design and deploy to Vercel by 2027-06-15.",
        "Mobile Application": "Build an Android app with login, push notifications and Firebase backend, release by 2027-06-15.",
        "Portfolio": "Build a portfolio with an about me, project case studies, resume download and LinkedIn links by 2027-06-15.",
        "Branding Project": "Create a logo, brand colour palette, typography and brand guidelines by 2027-06-15.",
    }
    for project_type, request in examples.items():
        result = analyze_request(request, project_type)
        brief = build_brief(result)
        assert project_type in brief
        assert "Requirements review" in brief
        assert len(result["requirements"]) == len(CHECKLISTS[project_type])


def test_checklist_csv_handles_optional_conflict_fields_and_formula_injection():
    rows = [
        {"id": "R1", "field": "Budget", "evidence": "=HYPERLINK('x')", "status": "Confirmed"},
        {"id": "R2", "field": "Scope", "evidence": "Five pages", "status": "Unclear", "conflict_refs": ["C01"]},
    ]
    csv_text = build_checklist_csv(rows).decode("utf-8-sig")
    assert "conflict_refs" in csv_text
    assert "'=HYPERLINK" in csv_text
    assert 'C01' in csv_text and 'conflict_refs' in csv_text


def test_empty_checklist_csv_is_safe():
    assert build_checklist_csv([]) == b"\xef\xbb\xbf"


def test_feature_conflict_marks_the_correct_requirement_unclear():
    result = analyze_request("Do not include login. The app must have login.", "Mobile Application")
    item = by_field(result, "Core app features")
    assert item["status"] == "Unclear"
    assert item["conflict_refs"] == [result["conflicts"][0]["id"]]


def test_single_full_calendar_date_is_not_reported_as_a_deadline_conflict():
    result = analyze_request(
        "Design a logo, wordmark, colour palette, typography, business card, packaging and brand guidelines. Deliver by 15 June 2027.",
        "Branding Project",
    )
    assert by_field(result, "Delivery deadline")["status"] == "Confirmed"
    assert not any(conflict["type"] == "deadline" for conflict in result["conflicts"])


def test_multiple_distinct_calendar_dates_still_trigger_deadline_conflict():
    result = analyze_request("Launch by 10 June 2027. Delivery by 20 June 2027.", "Website")
    deadline_conflicts = [c for c in result["conflicts"] if c["type"] == "deadline"]
    assert len(deadline_conflicts) == 1
