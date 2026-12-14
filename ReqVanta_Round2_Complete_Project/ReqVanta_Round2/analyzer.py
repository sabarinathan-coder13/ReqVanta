"""Evidence-first, deterministic project requirement analysis for ReqVanta.

This is a transparent rules engine, not a generative AI model. Every positive
classification retains source evidence; ambiguous dates and conflicts are flagged.
"""
from __future__ import annotations

import re
from copy import deepcopy
from typing import Iterable

from .checklists import CHECKLISTS, PROJECT_TYPES, SPELLING_NORMALIZATIONS, SYNONYMS

MAX_REQUEST_LENGTH = 12000
WORD_NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
                "seven": 7, "eight": 8, "nine": 9, "ten": 10}
MONTHS = ("jan(?:uary)?", "feb(?:ruary)?", "mar(?:ch)?", "apr(?:il)?", "may", "jun(?:e)?",
          "jul(?:y)?", "aug(?:ust)?", "sep(?:tember)?", "oct(?:ober)?", "nov(?:ember)?", "dec(?:ember)?")
MONTH_PATTERN = "|".join(MONTHS)
DATE_PATTERNS = [
    rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{MONTH_PATTERN})\s+\d{{4}}\b",
    rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{MONTH_PATTERN})\b",
    rf"\b(?:{MONTH_PATTERN})\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?\b",
    rf"\b(?:{MONTH_PATTERN})\s+\d{{4}}\b",
    r"\b\d{4}-\d{1,2}-\d{1,2}\b",
    r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
    r"\b\d{1,2}[-.]\d{1,2}[-.]\d{2,4}\b",
]
RELATIVE_DATE_PATTERN = (r"\b(?:within\s+\d+\s+(?:days?|weeks?|months?)|in\s+\d+\s+(?:days?|weeks?|months?)|"
                         r"(?:by\s+)?(?:next\s+)?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|"
                         r"next\s+(?:week|month)|this\s+(?:week|month)|end\s+of\s+(?:the\s+)?(?:week|month|quarter)|"
                         r"(?:tomorrow|today|asap|as soon as possible))\b")
DEADLINE_CONTEXT = re.compile(r"\b(deliver(?:y)?|deadline|launch|finish|complete|due|go[- ]live|release|publish|submit)\b", re.I)


def _normalize_with_map(text: str) -> tuple[str, list[int]]:
    """Normalize spelling while retaining an index map back to the original request."""
    source = text or ""
    normalized = source.lower()
    index_map = list(range(len(source)))
    for wrong, right in sorted(SPELLING_NORMALIZATIONS.items(), key=lambda x: -len(x[0])):
        pattern = re.compile(rf"\b{re.escape(wrong)}\b", re.I)
        pieces, mapped, cursor = [], [], 0
        for match in pattern.finditer(normalized):
            pieces.append(normalized[cursor:match.start()])
            mapped.extend(index_map[cursor:match.start()])
            pieces.append(right)
            original_start = index_map[match.start()] if match.start() < len(index_map) else 0
            original_end = index_map[match.end()-1] + 1 if match.end() and match.end()-1 < len(index_map) else original_start
            mapped.extend([original_start] * max(0, len(right)-1) + ([max(original_start, original_end-1)] if right else []))
            cursor = match.end()
        if cursor:
            pieces.append(normalized[cursor:])
            mapped.extend(index_map[cursor:])
            normalized, index_map = "".join(pieces), mapped
    return normalized, index_map

def normalize_text(text: str) -> str:
    return _normalize_with_map(text)[0]


def _all_matches(text: str, pattern: str, flags=re.I) -> list[re.Match]:
    return list(re.finditer(pattern, text, flags))


def _dedupe_matches(matches: Iterable[re.Match]) -> list[re.Match]:
    seen, result = set(), []
    for match in sorted(matches, key=lambda m: (m.start(), -(m.end()-m.start()))):
        key = (match.start(), match.end())
        if key not in seen:
            seen.add(key)
            result.append(match)
    return result


def _evidence_matches(text: str, terms: Iterable[str]) -> list[re.Match]:
    matches = []
    for term in terms:
        if not term:
            continue
        # Phrase-aware boundaries; punctuation in terms is escaped.
        pattern = rf"(?<!\w){re.escape(term)}(?!\w)"
        matches.extend(_all_matches(text, pattern))
    return _dedupe_matches(matches)


def _date_matches(text: str) -> list[re.Match]:
    found = []
    for pattern in DATE_PATTERNS:
        found.extend(_all_matches(text, pattern))
    return _dedupe_matches(found)


def _deadline_phrases(text: str) -> list[re.Match]:
    matches = _date_matches(text) + _all_matches(text, RELATIVE_DATE_PATTERN)
    relevant = []
    for match in _dedupe_matches(matches):
        # Date patterns can produce nested matches for one date, e.g. both
        # "15 June 2027" and "15 June". Keep the longest source span so a
        # single deadline is never reported as a contradiction with itself.
        if any(existing.start() <= match.start() and existing.end() >= match.end()
               for existing in relevant):
            continue
        around = text[max(0, match.start()-65):min(len(text), match.end()+45)]
        if DEADLINE_CONTEXT.search(around):
            relevant.append(match)
    return relevant


def _parse_count(match: re.Match) -> int | None:
    token = match.group(1).lower()
    return int(token) if token.isdigit() else WORD_NUMBERS.get(token)


def _money_matches(text: str) -> list[re.Match]:
    return _all_matches(text, r"(?:INR|Rs\.?|rupees?|₹|USD|EUR|GBP|\$)\s*[\d,]+(?:\.\d{1,2})?", re.I)


def _make_conflict(cid: str, field: str, kind: str, description: str,
                   phrases: list[str], question: str, options: list[str], severity="High") -> dict:
    return {"id": cid, "field": field, "type": kind, "severity": severity,
            "description": description, "phrases": phrases, "question": question,
            "resolution_options": list(dict.fromkeys(options)), "resolved": False}


def _extract_conflicts(text: str, project_type: str) -> list[dict]:
    conflicts: list[dict] = []
    # Count-vs-list scope check for website pages and mobile screens.
    count_pattern = r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(pages?|screens?|sections?|deliverables?)\b"
    count_matches = _all_matches(text, count_pattern)
    # Two explicit quantities for the same scope unit are a contradiction even when
    # the client has not enumerated every page or deliverable.
    if len(count_matches) >= 2:
        unit_groups = {}
        for count_match in count_matches:
            unit = count_match.group(2).lower().rstrip("s")
            unit = "page_or_screen" if unit in ("page", "screen") else unit
            unit_groups.setdefault(unit, []).append(count_match)
        for unit, unit_matches in unit_groups.items():
            if len(unit_matches) >= 2:
                first_count, second_count = _parse_count(unit_matches[0]), _parse_count(unit_matches[1])
                if first_count and second_count and first_count != second_count:
                    scope_field = {"Website": "Pages and site structure", "Mobile Application": "Platforms and device support",
                                   "Portfolio": "Projects and case studies", "Branding Project": "Brand assets and deliverables"}[project_type]
                    conflicts.append(_make_conflict("C01", scope_field, "scope",
                        f"The request gives two different quantities for {unit.replace('_', ' ')} scope.",
                        [unit_matches[0].group(0), unit_matches[1].group(0)],
                        "Which quantity should be treated as the agreed project scope?",
                        [unit_matches[0].group(0), unit_matches[1].group(0)]))
                    break
    named_items = []
    for match in _all_matches(text, r"\b(?:Home|About|Services|Contact|Products|Pricing|Projects|Portfolio|Blog|FAQ|Checkout|Cart|Login|Profile|Settings|Dashboard|Gallery|Logo|Wordmark|Business card|Letterhead|Packaging|Brand guidelines)\b"):
        name = match.group(0).title()
        if name.lower() not in {n.lower() for n in named_items}:
            named_items.append(name)
    if count_matches and len(named_items) >= 2 and not any(c["type"] == "scope" for c in conflicts):
        stated = _parse_count(count_matches[0])
        if stated and stated != len(named_items):
            m = count_matches[0]
            scope_field = {"Website": "Pages and site structure", "Mobile Application": "Platforms and device support",
                           "Portfolio": "Projects and case studies", "Branding Project": "Brand assets and deliverables"}[project_type]
            conflicts.append(_make_conflict("C01", scope_field, "scope",
                f"The request states {stated} {m.group(2)}, but names {len(named_items)} items.",
                [m.group(0), ", ".join(named_items)], "Which scope should be treated as correct?",
                [f"{stated} {m.group(2)}", f"{len(named_items)} named items"]))

    # Feature contradictions: explicit exclusion vs explicit requirement.
    feature_groups = {
        "login": (r"\b(?:no|without|exclude|remove|do not include|don't include|not required)\s+(?:a\s+)?(?:user\s+)?login\b",
                  r"\b(?:include|must have|required|need|needs|with|implement|add)\s+(?:a\s+)?(?:user\s+)?login\b"),
        "payment": (r"\b(?:no|without|exclude|remove|do not include|don't include|not required)\s+(?:online\s+)?payments?\b",
                    r"\b(?:include|must have|required|need|needs|with|implement|add)\s+(?:online\s+)?payments?\b"),
        "notifications": (r"\b(?:no|without|exclude|remove|do not include|don't include|not required)\s+(?:push\s+)?notifications?\b",
                          r"\b(?:include|must have|required|need|needs|with|implement|add)\s+(?:push\s+)?notifications?\b"),
        "offline support": (r"\b(?:no|without|exclude|remove|do not include|don't include|not required)\s+offline\s+(?:mode|support|access)\b",
                            r"\b(?:include|must have|required|need|needs|with|implement|add)\s+offline\s+(?:mode|support|access)\b"),
        "search": (r"\b(?:no|without|exclude|remove|do not include|don't include|not required)\s+search\b",
                   r"\b(?:include|must have|required|need|needs|with|implement|add)\s+search\b"),
        "file upload": (r"\b(?:no|without|exclude|remove|do not include|don't include|not required)\s+(?:file )?upload\b",
                        r"\b(?:include|must have|required|need|needs|with|implement|add)\s+(?:file )?upload\b"),
        "admin dashboard": (r"\b(?:no|without|exclude|remove|do not include|don't include|not required)\s+admin dashboard\b",
                            r"\b(?:include|must have|required|need|needs|with|implement|add)\s+admin dashboard\b"),
        "booking": (r"\b(?:no|without|exclude|remove|do not include|don't include|not required)\s+booking\b",
                    r"\b(?:include|must have|required|need|needs|with|implement|add)\s+booking\b"),
    }
    for feature, (negative, positive) in feature_groups.items():
        no = _all_matches(text, negative)
        yes = _all_matches(text, positive)
        if no and yes:
            conflicts.append(_make_conflict(f"C{len(conflicts)+1:02d}", "Feature requirements", "feature",
                f"The request both excludes and requires {feature}.", [no[0].group(0), yes[0].group(0)],
                f"Should {feature} be included or excluded?", ["Include", "Exclude"]))

    # Ownership contradictions: client/developer ownership claims.
    ownership_patterns = [
        ("client", r"\b(?:client|customer)\s+(?:will\s+)?(?:own|owns|retain|retains|hold|holds)(?:\s+ownership)?\b"),
        ("developer", r"\b(?:developer|agency|vendor|freelancer)\s+(?:will\s+)?(?:own|owns|retain|retains|hold|holds)(?:\s+ownership)?\b"),
    ]
    ownership_found = [(owner, _all_matches(text, pat)) for owner, pat in ownership_patterns]
    if all(matches for _, matches in ownership_found):
        owner_field = "Security and file ownership" if project_type == "Branding Project" else "Content and asset ownership"
        conflicts.append(_make_conflict(f"C{len(conflicts)+1:02d}", owner_field, "ownership",
            "The request assigns ownership to both the client and the developer.",
            [ownership_found[0][1][0].group(0), ownership_found[1][1][0].group(0)],
            "Who will own the final deliverables and source files?", ["Client", "Developer", "Shared / licensed arrangement"]))

    # Deadline conflict: explicit dates and relative phrases are compared only when each is
    # associated with a delivery milestone. The engine flags differing wording, not guessed dates.
    deadlines = _deadline_phrases(text)
    if len(deadlines) >= 2:
        first, second = deadlines[0], deadlines[1]
        if first.group(0).strip().lower() != second.group(0).strip().lower():
            conflicts.append(_make_conflict(f"C{len(conflicts)+1:02d}", "Delivery deadline", "deadline",
                "The request contains multiple different delivery or launch time references.",
                [first.group(0), second.group(0)], "Which delivery or launch time should be used?",
                [first.group(0), second.group(0)]))

    # Budget ceiling vs approved amount.
    money = _money_matches(text)
    if len(money) >= 2:
        cap = approved = None
        for m in money:
            before = text[max(0, m.start()-65):m.start()].lower()
            if any(k in before for k in ("approved", "final", "project budget is", "budget is")):
                approved = m
            elif any(k in before for k in ("not exceed", "maximum", "max", "cap", "must not")):
                cap = m
        if cap and approved and cap.group(0) != approved.group(0):
            conflicts.append(_make_conflict(f"C{len(conflicts)+1:02d}", "Budget", "budget",
                "The budget ceiling and approved amount disagree.", [cap.group(0), approved.group(0)],
                "Which budget amount is authoritative?", [cap.group(0), approved.group(0)]))
    return conflicts


def analyze_request(text: str, project_type: str = "Website") -> dict:
    if not isinstance(text, str):
        raise ValueError("Please enter the client request as text.")
    original = text.strip()
    if not original:
        raise ValueError("Please enter a client request before analysing.")
    if len(original) > MAX_REQUEST_LENGTH:
        raise ValueError(f"Please keep the request under {MAX_REQUEST_LENGTH:,} characters.")
    if project_type not in PROJECT_TYPES:
        raise ValueError(f"Choose a supported project type: {', '.join(PROJECT_TYPES)}.")

    normalized, index_map = _normalize_with_map(original)
    checklist = CHECKLISTS[project_type]
    requirements = []
    for field_id, field, terms in checklist:
        # Expand curated synonyms only for the field's relevant vocabulary.
        expanded = list(terms)
        for canonical, synonyms in SYNONYMS.items():
            if any(term == canonical or canonical in term for term in terms):
                expanded.extend(synonyms)
        matches = _evidence_matches(normalized, expanded)
        # Keep evidence in the original request by translating normalized offsets only when
        # normalization did not change string length. For changed spelling, use a safe phrase.
        evidence = []
        source_spans = []
        def original_evidence(match):
            if match.start() >= len(index_map) or match.end() <= 0:
                return match.group(0), None
            start = index_map[match.start()]
            end = index_map[min(match.end()-1, len(index_map)-1)] + 1
            return original[start:end], {"start": start, "end": end, "text": original[start:end]}
        for m in matches:
            phrase, span = original_evidence(m)
            if phrase and phrase not in evidence:
                evidence.append(phrase)
                if span:
                    source_spans.append(span)
        status = "Confirmed" if matches else "Missing"
        reason = "Evidence found in the client request." if matches else "Not stated in the client request."
        if field == "Delivery deadline":
            dates = _deadline_phrases(normalized)
            urgency = _all_matches(normalized, r"\b(?:asap|soon|urgent|quickly|as soon as possible)\b")
            if dates:
                status, reason = "Confirmed", "A delivery-related date or time reference was found. Confirm the calendar interpretation if ambiguous."
                evidence = [original_evidence(m)[0] for m in dates]
                context_terms = _all_matches(normalized, r"\b(?:delivery|deliver|deadline|launch|finish|due|go[- ]live|release|publish|submit)\b")
                for context_match in context_terms:
                    if any(abs(context_match.start() - d.start()) <= 70 for d in dates):
                        phrase, span = original_evidence(context_match)
                        if phrase not in evidence:
                            evidence.insert(0, phrase)
                            if span:
                                source_spans.append(span)
                source_spans = [original_evidence(m)[1] for m in dates if original_evidence(m)[1]] + source_spans
            elif _date_matches(normalized):
                status, reason = "Unclear", "A date is mentioned, but it is not clearly connected to delivery or launch."
                date_mentions = _date_matches(normalized)
                evidence = [original_evidence(m)[0] for m in date_mentions]
                source_spans = [original_evidence(m)[1] for m in date_mentions if original_evidence(m)[1]]
            elif urgency:
                status, reason = "Unclear", "Urgency is stated without a measurable delivery date."
                evidence = [original_evidence(m)[0] for m in urgency]
                source_spans = [original_evidence(m)[1] for m in urgency if original_evidence(m)[1]]
        if field == "Design direction and references" and matches:
            concrete = _evidence_matches(normalized, ("https://", "http://", "reference website", "moodboard", "mood board", "specific style", "brand guidelines"))
            if not concrete:
                status, reason = "Unclear", "A general design preference is mentioned; request a concrete reference or design direction."
        requirements.append({"id": field_id, "field": field, "value": "; ".join(evidence),
            "status": status, "evidence": "; ".join(evidence), "reason": reason,
            "source_spans": source_spans})

    conflicts = _extract_conflicts(original, project_type)
    for conflict in conflicts:
        for item in requirements:
            related = item["field"] == conflict["field"]
            if conflict["type"] == "feature" and item["field"] in ("Features and functionality", "Core app features"):
                related = True
            if conflict["type"] == "ownership" and item["field"] in ("Security and data handling", "Security and file ownership"):
                related = True
            if related:
                item["status"] = "Unclear"
                item["reason"] = conflict["description"]
                item["evidence"] = "; ".join(conflict["phrases"])
                item["value"] = item["evidence"]
                refs = item.setdefault("conflict_refs", [])
                if conflict["id"] not in refs:
                    refs.append(conflict["id"])

    questions = []
    def add_question(priority: str, question: str, key: str):
        if not any(q["key"] == key for q in questions):
            questions.append({"priority": priority, "question": question, "key": key})
    for c in conflicts:
        add_question("High", c["question"], c["id"])
    if any(x["field"] == "Delivery deadline" and x["status"] in ("Missing", "Unclear") for x in requirements):
        add_question("High", "What is the exact delivery date, including the year and time zone if relevant?", "deadline")
    if any(x["field"] == "Budget" and x["status"] == "Missing" for x in requirements):
        add_question("Medium", "What budget and currency should the estimate use?", "budget")
    if any(x["field"] in ("Content and asset ownership", "Content owner and assets") and x["status"] == "Missing" for x in requirements):
        add_question("Medium", "Who will provide the text, images, brand assets and other content?", "content")
    if any(x["field"] == "User roles and permissions" and x["status"] == "Missing" for x in requirements):
        add_question("Medium", "Which user roles are needed, and what can each role view or change?", "roles")
    if any(x["field"] in ("Security and data handling", "Security and file ownership") and x["status"] == "Missing" for x in requirements):
        add_question("Medium", "What personal or confidential data will be handled, and what security or privacy expectations apply?", "security")
    if any(x["status"] == "Missing" and x["field"] not in ("Budget", "Delivery deadline", "User roles and permissions", "Security and data handling") for x in requirements):
        add_question("Low", "Which missing project details should be confirmed before work begins?", "missing_scope")
    rank = {"High": 0, "Medium": 1, "Low": 2}
    questions = sorted(questions, key=lambda q: (rank[q["priority"]], q["question"]))[:7]
    for q in questions:
        q.pop("key", None)

    counts = {s: sum(1 for item in requirements if item["status"] == s) for s in ("Confirmed", "Unclear", "Missing")}
    total = max(1, len(requirements))
    readiness = round((counts["Confirmed"] + 0.5 * counts["Unclear"]) / total * 100, 1)
    return {"project_type": project_type, "original_request": original, "requirements": requirements,
            "conflicts": conflicts, "questions": questions, "counts": counts,
            "readiness": readiness, "resolutions": [], "checklist_total": total}


def readiness_label(result: dict) -> str:
    if any(not c.get("resolved") for c in result.get("conflicts", [])):
        return "Needs clarification"
    if result.get("counts", {}).get("Missing", 0) == 0 and result.get("counts", {}).get("Unclear", 0) == 0:
        return "Ready for user review"
    if result.get("readiness", 0) >= 50:
        return "Needs clarification"
    return "Incomplete"


def apply_resolution(result: dict, conflict_id: str, choice: str) -> dict:
    data = deepcopy(result)
    conflict = next((c for c in data.get("conflicts", []) if c["id"] == conflict_id), None)
    if conflict is None:
        raise ValueError("That conflict no longer exists. Re-analyse the request.")
    if choice not in conflict.get("resolution_options", []):
        raise ValueError("Choose one of the listed resolution options.")
    if conflict.get("resolved"):
        return data
    conflict["resolved"] = True
    conflict["selected_value"] = choice
    data.setdefault("resolutions", []).append({"conflict_id": conflict_id, "selected_value": choice})
    # Preserve original evidence. Only mark the related requirement resolved when this is a
    # one-field conflict; feature/ownership decisions remain explicit audit entries.
    for item in data["requirements"]:
        refs = item.get("conflict_refs", [])
        if conflict_id in refs:
            remaining = [c for c in data["conflicts"] if not c.get("resolved") and c["id"] in refs]
            if not remaining:
                item["status"] = "Confirmed"
                item["reason"] = "User-selected resolution; original conflict evidence remains in the audit record."
                item["value"] = choice
    data["counts"] = {s: sum(1 for item in data["requirements"] if item["status"] == s) for s in ("Confirmed", "Unclear", "Missing")}
    total = max(1, len(data["requirements"]))
    data["readiness"] = round((data["counts"]["Confirmed"] + 0.5 * data["counts"]["Unclear"]) / total * 100, 1)
    data["questions"] = [q for q in data.get("questions", []) if q["question"] != conflict["question"]]
    return data


def build_brief(result: dict) -> str:
    lines = [f"# {result['project_type']} — Project Brief", "", "## Original client request", result["original_request"], "", "## Requirements review"]
    for item in result["requirements"]:
        lines.append(f"- **{item['field']} — {item['status']}:** {item['value'] or 'To be confirmed'}")
        if item.get("reason"):
            lines.append(f"  - Note: {item['reason']}")
    lines.extend(["", "## Conflicts and decisions"])
    if result["conflicts"]:
        for c in result["conflicts"]:
            state = f"Resolved — {c.get('selected_value', '')}" if c.get("resolved") else "Unresolved"
            lines.append(f"- **{c['severity']} · {c['field']} · {state}:** {c['description']} Evidence: {' / '.join(c['phrases'])}")
    else:
        lines.append("- No supported contradiction detected by the current rule set.")
    lines.extend(["", "## Open clarification questions"])
    if result["questions"]:
        lines.extend(f"- **{q['priority']}:** {q['question']}" for q in result["questions"])
    else:
        lines.append("- No open questions generated by the current rules.")
    lines.extend(["", "## Readiness", f"{result['readiness']:.0f}% — {readiness_label(result)}", "",
                  "_Draft for human review. ReqVanta does not approve scope or invent missing details._"])
    return "\n".join(lines)
