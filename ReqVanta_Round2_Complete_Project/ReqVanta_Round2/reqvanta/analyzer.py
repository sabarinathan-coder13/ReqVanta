
"""Deterministic, evidence-first MVP analysis for ReqVanta."""

from __future__ import annotations

import re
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
    return list(dict.fromkeys(
        match.group(0).strip() for match in matches
    ))


def _money(text):
    pattern = (
        r"(?:INR|Rs\.?|₹|USD|EUR|GBP|\$)"
        r"\s*[\d,]+(?:\.\d{1,2})?"
    )
    return _matches(text, pattern)


def _dates(text):
    patterns = [
        r"\b\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|"
        r"Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
        r"Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
        r"\s+\d{4}\b",

        r"\b\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|"
        r"Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
        r"Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b",

        r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|"
        r"May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|"
        r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
        r"\s+\d{1,2}(?:,\s*\d{4})?\b",

        r"\b\d{4}-\d{2}-\d{2}\b",
    ]

    found = []

    for pattern in patterns:
        found.extend(_matches(text, pattern))

    output = []
    used = []

    for match in sorted(found, key=lambda x: x.start()):
        if not any(
            start < match.end() and match.start() < end
            for start, end in used
        ):
            output.append(match)
            used.append((match.start(), match.end()))

    return output


def _page_conflict(text):
    count_matches = _matches(
        text,
        r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
        r"\s+(?:pages?|screens?)\b"
    )

    names = _matches(
        text,
        r"\b(?:Home|About|Services|Contact|Products|Pricing|"
        r"Projects|Portfolio|Blog|FAQ|Checkout|Cart)\b"
    )

    unique = list(dict.fromkeys(
        match.group(0).title() for match in names
    ))

    if count_matches and len(unique) >= 2:
        words = {
            "one": 1, "two": 2, "three": 3, "four": 4,
            "five": 5, "six": 6, "seven": 7, "eight": 8,
            "nine": 9, "ten": 10
        }

        raw = count_matches[0].group(0).lower().split()[0]
        stated = int(raw) if raw.isdigit() else words.get(raw)

        if stated and stated != len(unique):
            return count_matches[0], unique, stated

    return None


def _budget_conflict(text, money_matches):
    if len(money_matches) < 2:
        return None

    cap = None
    approved = None

    for match in money_matches:
        before = text[
            max(0, match.start() - 55):match.start()
        ].lower()

        if any(key in before for key in [
            "approved", "final", "project budget is", "budget is"
        ]):
            approved = match

        elif any(key in before for key in [
            "not exceed", "maximum", "max", "cap", "must not"
        ]):
            cap = match

    if cap and approved and cap.group(0) != approved.group(0):
        return cap, approved

    return None


def _date_conflict(text, dates):
    if len(dates) < 2:
        return None

    relevant = []

    for match in dates:
        around = text[
            max(0, match.start() - 45):
            min(len(text), match.end() + 35)
        ].lower()

        if any(key in around for key in [
            "launch", "deliver", "delivery", "deadline", "finish", "due"
        ]):
            relevant.append(match)

    if (
        len(relevant) >= 2
        and relevant[0].group(0).lower()
        != relevant[1].group(0).lower()
    ):
        return relevant[0], relevant[1]

    return None


def analyze_request(text: str, project_type: str = "Website") -> dict:

    text = (text or "").strip()

    if not text:
        raise ValueError(
            "Please enter a client request before analysing."
        )

    if len(text) > 12000:
        raise ValueError(
            "Please keep the request under 12,000 characters."
        )

    reqs = []

    def add(field, status, matches=None, reason=""):

        matches = matches or []

        evidence = "; ".join(_snips(text, matches))

        reqs.append({
            "id": next(
                fid for fid, name in FIELDS
                if name == field
            ),
            "field": field,
            "value": evidence,
            "status": status,
            "evidence": evidence,
            "reason": reason,
            "source_spans": [
                {
                    "start": match.start(),
                    "end": match.end(),
                    "text": match.group(0)
                }
                for match in matches
            ]
        })


    # 1. PAGE LIST

    page_count = _matches(
        text,
        r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
        r"\s+(?:pages?|screens?)\b"
    )

    page_names = _matches(
        text,
        r"\b(?:Home|About|Services|Contact|Products|Pricing|"
        r"Projects|Portfolio|Blog|FAQ|Checkout|Cart)\b"
    )

    page_conf = _page_conflict(text)

    if page_conf:

        add(
            "Page list",
            "Unclear",
            [page_conf[0]] + page_names,
            "Stated page count differs from named pages."
        )

    elif page_count or page_names:

        add(
            "Page list",
            "Confirmed",
            page_count + page_names
        )

    else:

        add(
            "Page list",
            "Missing",
            reason="No page names or page count stated."
        )


    # 2. FEATURES AND FUNCTIONALITY

    feature_terms = (
        r"\b(login|sign[- ]?up|search|cart|checkout|booking|dashboard|"
        r"contact form|project gallery|gallery|upload|chat|wishlist|"
        r"filter|payment gateway|email notification)\b"
    )

    feature_matches = _matches(text, feature_terms)

    if feature_matches:

        add(
            "Features and functionality",
            "Confirmed",
            feature_matches
        )

    else:

        add(
            "Features and functionality",
            "Missing",
            reason="No specific functions described."
        )


    # 3. DESIGN REFERENCE

    design_matches = _matches(
        text,
        r"\b(modern|minimal|clean|professional|responsive|dark|light|"
        r"colour scheme|color scheme|theme|layout|design reference|"
        r"reference website|inspiration)\b|https?://\S+"
    )

    specific_design = _matches(
        text,
        r"https?://\S+|specific style|colour scheme|color scheme|"
        r"layout and colours|layout and colors|design system"
    )

    if design_matches:

        if specific_design:

            add(
                "Design reference",
                "Confirmed",
                design_matches
            )

        else:

            add(
                "Design reference",
                "Unclear",
                design_matches,
                "Subjective design language needs a concrete reference."
            )

    else:

        add(
            "Design reference",
            "Missing",
            reason="No design reference stated."
        )


    # 4. PAYMENT AND INTEGRATION

    payment_matches = _matches(
        text,
        r"\b(payment|checkout|integration|gateway|API|"
        r"Razorpay|Stripe|PayPal|UPI|Paytm|PhonePe)\b"
    )

    specific_payment = _matches(
        text,
        r"\b(Razorpay|Stripe|PayPal|UPI|Paytm|PhonePe)\b"
    )

    if specific_payment:

        add(
            "Payment / integration",
            "Confirmed",
            specific_payment
        )

    elif payment_matches:

        add(
            "Payment / integration",
            "Unclear",
            payment_matches,
            "Payment or integration is mentioned, but the provider and methods are unspecified."
        )

    else:

        add(
            "Payment / integration",
            "Missing",
            reason="No payment or integration requirement stated."
        )


    # 5. CONTENT OWNER

    content_matches = _matches(
        text,
        r"\b(?:I|we|client|you)\s+(?:will|shall)\s+"
        r"(?:provide|supply)|"
        r"\b(?:content|text|copy|images|photos|product descriptions)"
        r"\s+(?:will be )?(?:provided|supplied) by\b|"
        r"\b(?:provide|supply)\s+(?:all )?(?:the )?"
        r"(?:content|text|copy|images|photos)\b"
    )

    if content_matches:

        add(
            "Content owner",
            "Confirmed",
            content_matches
        )

    else:

        add(
            "Content owner",
            "Missing",
            reason="No content responsibility stated."
        )


    # 6. DELIVERY DEADLINE

    dates = _dates(text)

    urgency = _matches(
        text,
        r"\b(quickly|ASAP|soon|as soon as possible|urgent|"
        r"next week|next month)\b"
    )

    deadline_context = any(
        key in text.lower()
        for key in [
            "deliver", "delivery", "deadline",
            "launch", "finish", "due"
        ]
    )

    if dates and deadline_context:

        add(
            "Delivery deadline",
            "Confirmed",
            dates
        )

    elif urgency:

        add(
            "Delivery deadline",
            "Unclear",
            urgency,
            "Urgency is stated without a measurable date."
        )

    elif dates:

        add(
            "Delivery deadline",
            "Unclear",
            dates,
            "A date appears, but its delivery meaning is not explicit."
        )

    else:

        add(
            "Delivery deadline",
            "Missing",
            reason="No delivery date stated."
        )


    # 7. BUDGET

    money = _money(text)

    if money:

        add(
            "Budget",
            "Confirmed",
            money
        )

    else:

        add(
            "Budget",
            "Missing",
            reason="No amount and currency stated."
        )


    # 8. HOSTING AND DOMAIN

    hosting_matches = _matches(
        text,
        r"\b(hosting|hosted|deploy|deployment|domain|DNS|server|"
        r"Vercel|Netlify|AWS|Cloudflare)\b"
    )

    if hosting_matches:

        add(
            "Hosting and domain",
            "Confirmed",
            hosting_matches
        )

    else:

        add(
            "Hosting and domain",
            "Missing",
            reason="No hosting or domain responsibility stated."
        )


    # 9. REVISIONS

    revision_matches = _matches(
        text,
        r"\b(?:\d+|one|two|three|four|five|unlimited)\s+"
        r"revision(?:s| rounds?)?\b|\brevision policy\b"
    )

    if revision_matches:

        add(
            "Revisions",
            "Confirmed",
            revision_matches
        )

    else:

        add(
            "Revisions",
            "Missing",
            reason="No revision count or policy stated."
        )


    # 10. ACCEPTANCE CRITERIA

    acceptance_matches = _matches(
        text,
        r"\b(approved when|acceptance criteria|sign[- ]?off|"
        r"must pass|complete when|finished when|work is approved|"
        r"success criteria|all .* work|all .* function)\b"
    )

    if acceptance_matches:

        add(
            "Acceptance criteria",
            "Confirmed",
            acceptance_matches
        )

    else:

        add(
            "Acceptance criteria",
            "Missing",
            reason="No testable approval conditions stated."
        )


    # CONFLICT DETECTION

    conflicts = []

    if page_conf:

        match, names, stated = page_conf

        conflicts.append({
            "id": "C01",
            "field": "Page list",
            "description": (
                f"Quantity mismatch: {stated} pages stated, "
                f"{len(names)} page names listed."
            ),
            "phrases": [
                match.group(0),
                ", ".join(names)
            ],
            "question": (
                f"Should the website contain {stated} "
                f"or {len(names)} pages?"
            ),
            "resolution_options": [
                f"{stated} pages",
                f"{len(names)} pages"
            ],
            "type": "page_count",
            "resolved": False
        })


    budget_conf = _budget_conflict(text, money)

    if budget_conf:

        conflicts.append({
            "id": "C02",
            "field": "Budget",
            "description": "Budget cap and approved amount disagree.",
            "phrases": [
                budget_conf[0].group(0),
                budget_conf[1].group(0)
            ],
            "question": (
                f"Which budget should the brief use: "
                f"{budget_conf[0].group(0)} or "
                f"{budget_conf[1].group(0)}?"
            ),
            "resolution_options": [
                budget_conf[0].group(0),
                budget_conf[1].group(0)
            ],
            "type": "budget",
            "resolved": False
        })


    date_conf = _date_conflict(text, dates)

    if date_conf:

        conflicts.append({
            "id": "C03",
            "field": "Delivery deadline",
            "description": (
                "Two different dates are tied to the delivery milestone."
            ),
            "phrases": [
                date_conf[0].group(0),
                date_conf[1].group(0)
            ],
            "question": "Which delivery date is correct?",
            "resolution_options": [
                date_conf[0].group(0),
                date_conf[1].group(0)
            ],
            "type": "date",
            "resolved": False
        })


    # MARK CONFLICTING REQUIREMENTS AS UNCLEAR

    for conflict in conflicts:

        for item in reqs:

            if item["field"] == conflict["field"]:

                item["status"] = "Unclear"
                item["reason"] = conflict["description"]
                item["evidence"] = "; ".join(conflict["phrases"])
                item["conflict_ref"] = conflict["id"]


    # CLARIFICATION QUEUE

    questions = []

    def q(priority, question, key):

        if question and not any(
            item["key"] == key
            for item in questions
        ):

            questions.append({
                "priority": priority,
                "question": question,
                "key": key
            })


    # Conflict questions come first.

    for conflict in conflicts:

        q(
            "High",
            conflict["question"],
            conflict["id"]
        )


    unresolved_date_conflict = any(
        conflict["type"] == "date"
        and not conflict["resolved"]
        for conflict in conflicts
    )

    if (
        not unresolved_date_conflict
        and any(
            item["field"] == "Delivery deadline"
            and item["status"] == "Unclear"
            for item in reqs
        )
    ):

        q(
            "High",
            "What is the exact delivery date?",
            "deadline"
        )


    payment_item = next(
        item for item in reqs
        if item["field"] == "Payment / integration"
    )

    if payment_item["status"] == "Unclear":

        q(
            "High",
            "Which payment provider and payment methods are required?",
            "payment_provider"
        )


    if any(
        item["field"] == "Acceptance criteria"
        and item["status"] == "Missing"
        for item in reqs
    ):

        q(
            "High",
            "What must be true for you to approve the finished website?",
            "acceptance"
        )


    page_missing = any(
        item["field"] == "Page list"
        and item["status"] == "Missing"
        for item in reqs
    )

    features_missing = any(
        item["field"] == "Features and functionality"
        and item["status"] == "Missing"
        for item in reqs
    )

    if page_missing and features_missing:

        q(
            "Medium",
            "Which pages and specific functions are required at launch?",
            "scope"
        )

    elif page_missing:

        q(
            "Medium",
            "Which pages are required at launch?",
            "pages"
        )

    elif features_missing:

        q(
            "Medium",
            "Which features and functions should each page include?",
            "features"
        )


    if any(
        item["field"] == "Content owner"
        and item["status"] == "Missing"
        for item in reqs
    ):

        q(
            "Medium",
            "Who will provide the text, images and other content?",
            "content"
        )


    if any(
        item["field"] == "Budget"
        and item["status"] == "Missing"
        for item in reqs
    ):

        q(
            "Medium",
            "What budget and currency should the estimate use?",
            "budget"
        )


    if any(
        item["field"] == "Design reference"
        and item["status"] == "Unclear"
        for item in reqs
    ):

        q(
            "Low",
            "What does the design description mean? "
            "Can you share one or two reference websites?",
            "design"
        )


    if any(
        item["field"] == "Hosting and domain"
        and item["status"] == "Missing"
        for item in reqs
    ):

        q(
            "Low",
            "Who will provide the hosting and domain, "
            "and who will handle deployment?",
            "hosting"
        )


    if any(
        item["field"] == "Revisions"
        and item["status"] == "Missing"
        for item in reqs
    ):

        q(
            "Low",
            "How many revision rounds are included?",
            "revisions"
        )


    priority_rank = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    questions = sorted(
        questions,
        key=lambda item: priority_rank[item["priority"]]
    )[:7]

    for item in questions:
        item.pop("key", None)


    # COUNTS AND READINESS

    counts = {
        status: sum(
            1 for item in reqs
            if item["status"] == status
        )
        for status in [
            "Confirmed",
            "Unclear",
            "Missing"
        ]
    }

    readiness = (
        counts["Confirmed"]
        + 0.5 * counts["Unclear"]
    ) / 10 * 100


    return {
        "project_type": project_type,
        "original_request": text,
        "requirements": reqs,
        "conflicts": conflicts,
        "questions": questions,
        "counts": counts,
        "readiness": readiness,
        "resolutions": []
    }


def readiness_label(result):

    unresolved = any(
        not conflict.get("resolved")
        for conflict in result["conflicts"]
    )

    open_high = any(
        question["priority"] == "High"
        for question in result["questions"]
    )

    score = result["readiness"]

    if score >= 80 and not unresolved and not open_high:
        return "Ready for user review"

    if score >= 50:
        return "Needs clarification"

    return "Incomplete"


def apply_resolution(result, conflict_id, choice):

    data = deepcopy(result)

    conflict = next(
        (
            item for item in data["conflicts"]
            if item["id"] == conflict_id
        ),
        None
    )

    if conflict is None:
        raise ValueError("Conflict not found.")

    if conflict.get("resolved"):
        raise ValueError("This conflict is already resolved.")

    if choice not in conflict["resolution_options"]:
        raise ValueError("Invalid resolution option.")


    # Preserve original conflict evidence.

    conflict["resolved"] = True
    conflict["selected_value"] = choice

    data["resolutions"].append({
        "conflict_id": conflict_id,
        "selected_value": choice,
        "original_evidence": conflict["phrases"]
    })


    # Update the requirement with the user's selected value.

    for item in data["requirements"]:

        if item["field"] == conflict["field"]:

            item["value"] = choice
            item["evidence"] = choice
            item["status"] = "Confirmed"

            item["resolution_evidence"] = conflict["phrases"]

            item["reason"] = (
                "Confirmed by user-selected conflict resolution. "
                "Original conflicting phrases are preserved in the audit record."
            )


    # Remove the resolved conflict question.

    data["questions"] = [
        question
        for question in data["questions"]
        if question["question"] != conflict["question"]
    ]


    # Recalculate counts.

    data["counts"] = {
        status: sum(
            1 for item in data["requirements"]
            if item["status"] == status
        )
        for status in [
            "Confirmed",
            "Unclear",
            "Missing"
        ]
    }


    # Recalculate readiness.

    data["readiness"] = (
        data["counts"]["Confirmed"]
        + 0.5 * data["counts"]["Unclear"]
    ) / 10 * 100

    return data


def build_brief(result):

    lines = [
        f"# {result['project_type']} — Project Brief",
        "",
        "## Original client request",
        result["original_request"],
        "",
        "## Requirements review"
    ]

    for item in result["requirements"]:

        value = item["value"] or "To be confirmed"

        lines.append(
            f"- **{item['field']} — {item['status']}:** {value}"
        )


    lines += [
        "",
        "## Open clarification questions"
    ]

    if result["questions"]:

        lines += [
            f"- **{question['priority']}:** {question['question']}"
            for question in result["questions"]
        ]

    else:

        lines.append("- No open questions.")


    # Keep resolved and unresolved conflicts in the audit history.

    if result["conflicts"]:

        lines += [
            "",
            "## Conflict audit"
        ]

        for conflict in result["conflicts"]:

            status = (
                "Resolved — selected value: "
                + conflict.get("selected_value", "")
                if conflict.get("resolved")
                else "Unresolved"
            )

            lines.append(
                f"- {conflict['field']}: {status}; "
                f"original evidence: {' / '.join(conflict['phrases'])}"
            )


    lines += [
        "",
        "## Readiness",
        f"{result['readiness']:.0f}% — {readiness_label(result)}",
        "",
        "_Draft for human review. ReqVanta does not approve scope "
        "or invent missing details._"
    ]

    return "\n".join(lines)
