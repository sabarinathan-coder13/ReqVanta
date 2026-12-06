from reqvanta.analyzer import analyze_request, readiness_label, apply_resolution

def test_proposal_example_is_20_percent():
    r=analyze_request("Build a modern e-commerce website quickly with payment integration.","E-commerce website")
    assert r["counts"] == {"Confirmed":1,"Unclear":2,"Missing":7}
    assert r["readiness"] == 20
    assert readiness_label(r) == "Incomplete"

def test_page_count_conflict():
    r=analyze_request("Build a website with five pages. It should contain Home, About, Services, Contact, Products and Pricing.")
    assert any(c["field"]=="Page list" for c in r["conflicts"])

def test_budget_conflict():
    r=analyze_request("The project budget must not exceed INR 20,000. The approved project budget is INR 30,000.")
    assert any(c["field"]=="Budget" for c in r["conflicts"])

def test_date_conflict():
    r=analyze_request("Launch by 15 June. Delivery is required by 20 June.")
    assert any(c["field"]=="Delivery deadline" for c in r["conflicts"])

def test_resolution_keeps_audit():
    r=analyze_request("Build a website with five pages. It should contain Home, About, Services, Contact, Products and Pricing.")
    c=r["conflicts"][0]
    updated=apply_resolution(r,c["id"],c["resolution_options"][0])
    assert updated["conflicts"][0]["resolved"] is True
    assert updated["requirements"][0]["status"]=="Confirmed"


def test_budget_conflict():
    r=analyze_request("The project budget must not exceed INR 20,000. The approved project budget is INR 30,000.")
    assert any(c["field"]=="Budget" for c in r["conflicts"])
