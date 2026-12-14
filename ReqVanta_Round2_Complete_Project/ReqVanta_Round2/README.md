# ReqVanta — Round 3 Project Review

**Clarity Before Execution**  
A deterministic requirements-review assistant for freelancers, students, agencies and small delivery teams.

ReqVanta helps a project team review a client brief before development. It classifies checklist items as **Confirmed**, **Unclear** or **Missing**, shows evidence, detects a defined set of contradictions, creates clarification questions and prepares an editable project brief.

> **Important:** ReqVanta is a transparent, rule-based decision-support MVP. It is not a general-purpose AI model, legal reviewer or substitute for confirming requirements with the client. A rule engine can miss unfamiliar phrasing and can flag a phrase that needs human interpretation.

## Round 3 delivery against the three Round 2 commitments

See [ROUND3_DELIVERY_REPORT.pdf](ROUND3_DELIVERY_REPORT.pdf) for the delivery and verification report, including the testing limitation disclosed for this environment.

| Round 2 commitment | Round 3 implementation | Status / limitation |
|---|---|---|
| 1. Dedicated requirement checklists for mobile apps, portfolios and branding projects | Project-type selector with dedicated project-type checklists for Website, Mobile Application, Portfolio and Branding Project | Implemented. The checklist lengths vary slightly where project-specific access/permission requirements merit a separate item; they are not exhaustive for every industry or product. |
| 2. Better text analysis using more keywords, synonyms, spelling variations and date recognition | Curated vocabulary, synonym expansion, common spelling normalization, explicit date formats and relative time expressions | Implemented as deterministic rules. No fuzzy language model is used. Ambiguous numeric dates and relative dates still require human confirmation. |
| 3. More contradiction detection for scope, features, ownership and deadlines | Detects count-vs-named-scope mismatches, selected include/exclude feature contradictions, competing ownership claims, multiple delivery time references, and budget cap-vs-approved amount conflicts | Implemented for the documented patterns. It cannot guarantee detection of every possible contradiction in unrestricted natural language. |

No one of the three committed improvements was omitted. The limitations above describe the boundaries of the deterministic implementation rather than a missing commitment.

## Main user journey

1. Open ReqVanta and paste a client request into **Client Request**.
2. Select the matching **Project Type**. Do not rely on automatic project-type inference.
3. Select **Analyse Request**. Empty input, unsupported project types and overlong requests are rejected with a visible message.
4. Review the Confirmed / Unclear / Missing summary, checklist evidence, readiness indicator, conflicts and clarification questions.
5. Open **Conflicts**. For each detected conflict, choose a proposed resolution. The selected choice is recorded; the original conflict evidence remains in the audit.
6. Open **Project brief**, edit the generated draft and download it as Markdown.
7. Export the checklist as CSV or copy clarification questions using the code block's copy control.

The readiness score is checklist completeness only. It is not a prediction of project success. A high score does not mean the project is approved to start.

## Project-type checklist coverage

- **Website:** pages and site structure; features; design direction; integrations and payment; content ownership; deadline; budget; hosting and deployment; user roles; security and data handling.
- **Mobile Application:** platforms and devices; core app features; app interface; notifications and device capabilities; backend/API integration; deadline; budget; publishing and release; user roles; security and data handling.
- **Portfolio:** profile; projects and case studies; skills and experience; contact/social links; resume/downloads; deadline; budget; visual style; content ownership; security and data handling; user roles and permissions.
- **Branding Project:** logo and identity; colour and typography; brand guidelines; audience and positioning; brand assets; deadline; budget; creative direction; content ownership; security and file ownership; user roles and permissions.

## Contradiction rules

The engine currently checks the following supported patterns:

- **Scope:** a stated number of pages/screens/sections/deliverables differs from the number of recognized named items in the same request.
- **Features:** selected functions (login, payments, notifications and offline support) are both explicitly excluded and explicitly required.
- **Ownership:** the request explicitly assigns ownership to both the client and the developer/agency/vendor/freelancer.
- **Deadlines:** two different date or relative-time references appear near delivery/launch milestones.
- **Budget:** an explicit maximum/cap conflicts with an approved/final budget amount.

These are targeted rules, not semantic proof. The application asks the user to clarify; it never silently chooses which statement is correct. A resolution is an audit decision made by the user, not a change to the original client text.

## Input handling and state

- Empty or whitespace-only requests are rejected.
- Requests longer than 12,000 characters are rejected with a clear message.
- Unsupported project types and invalid conflict resolutions are rejected.
- Re-analysis replaces the current analysis and generated brief; repeated conflict resolution is idempotent.
- User work is held in Streamlit session state only. There is no database, login, server-side request history or cross-device persistence. A new browser session or cleared session starts a fresh workspace; keep exported briefs if you need a durable copy.
- User-provided text is escaped before being inserted into the custom HTML presentation.
- No client text is intentionally written to a ReqVanta database. Hosting providers may still process normal app traffic and logs; do not submit confidential or regulated client information to a public demo.

## Requirements

- Windows 10/11, macOS or Linux
- Python 3.10 or newer (Python 3.11 recommended)
- Internet access for initial dependency installation

## Publish the updated Round 3 source to the existing repository

The ZIP is a complete updated project snapshot. It has not been pushed to GitHub from this workspace. To make the README clone instructions below deliver this Round 3 version, replace the existing `ReqVanta_Round2_Complete_Project/ReqVanta_Round2/` folder in your repository with the contents of this ZIP's `ReqVanta_Round2/` folder, then commit and push the changes. Do not upload your `.venv` or cache folders.

Example Git commands after replacing the folder locally:

```bash
git add ReqVanta_Round2_Complete_Project/ReqVanta_Round2
git commit -m "Complete ReqVanta Round 3 improvements and tests"
git push origin main
```

## Clone, install and run

```bash
git clone https://github.com/sabarinathan-coder13/ReqVanta.git
cd ReqVanta/ReqVanta_Round2_Complete_Project/ReqVanta_Round2
python -m venv .venv
```

Activate the environment:

**Windows PowerShell**

```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

Install and launch:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed in the terminal, usually `http://localhost:8501`.

**If you are running the standalone Round 3 ZIP instead of cloning the repository:** extract it, open the `ReqVanta_Round2` folder (the one containing `app.py`), and run the same environment, install and launch commands from that folder.

## Tests

Install dependencies, then run:

```bash
pytest -q
```

The test suite covers the Round 2 sample baseline, all four project checklists, synonyms and spelling normalization, original evidence spans, date handling, all committed contradiction categories, budget conflict, invalid input, input size limits, deterministic repeated analysis, conflict resolution idempotency, brief generation, UI source contracts and safe CSV export.

Passing unit tests does not prove that every possible client phrase will be classified correctly. Before a public release, add a labelled dataset from real, permissioned briefs and measure precision/recall for each field and contradiction type.

## Deployment

The app can be deployed on Streamlit Community Cloud or another host that supports Streamlit:

1. Push the project files to a GitHub repository.
2. In Streamlit Community Cloud, create an app and select the repository, branch and `app.py` entry point.
3. Confirm the selected app root is this `ReqVanta_Round2` directory (the folder containing `app.py` and `requirements.txt`).
4. Deploy and wait for the build to finish.
5. Open the deployed URL in a private/incognito browser and run the manual acceptance checklist below.

Do not commit `.venv`, secrets, private client briefs or customer data. This MVP does not require API keys or external AI services.

## Manual end-to-end acceptance checklist

- [ ] Load the app in a fresh browser session; confirm the workspace and demo request render.
- [ ] Analyse a Website request and review checklist, questions and brief.
- [ ] Select Mobile Application, analyse a mobile brief and confirm mobile-specific checklist labels appear.
- [ ] Repeat for Portfolio and Branding Project.
- [ ] Submit an empty request and confirm a readable validation message appears without a crash.
- [ ] Submit a request over 12,000 characters and confirm it is rejected.
- [ ] Submit a request with a scope count mismatch, feature contradiction, ownership conflict and competing deadlines; confirm each appears in Conflicts.
- [ ] Resolve one conflict and click the resolution action again; confirm the audit remains stable and the app does not crash.
- [ ] Navigate between Overview, Requirements, Conflicts, Questions and Project brief.
- [ ] Edit and download the brief; export the checklist CSV; copy the questions.
- [ ] Refresh the browser and confirm the app starts a clean usable session without an error. Session-only unsaved edits are not guaranteed to survive refresh.
- [ ] Repeat the main journey in an incognito window and on a narrow/mobile viewport.

## Project structure

```text
ReqVanta_Round2/
├── app.py
├── reqvanta/
│   ├── __init__.py
│   ├── analyzer.py
│   └── checklists.py
├── tests/
│   └── test_analyzer.py
├── assets/
│   └── UI_reference.webp
├── .streamlit/
│   └── config.toml
├── requirements.txt
└── README.md
```

## Product limitations and next validation work

- Language recognition is curated and rule-based. New synonyms, typos and conflict phrasing need tests before they are added.
- Numeric dates such as `04/05/2027` can be locale-ambiguous. ReqVanta preserves the text and asks for confirmation rather than silently converting it.
- Relative dates such as `next Friday` depend on the date the client wrote the brief; the MVP does not infer a calendar date without that reference.
- Contradiction detection only covers the explicit patterns listed above. It is not a guarantee that the entire brief is contradiction-free.
- Session state is temporary. Persistent workspaces, accounts, multi-user collaboration, audit history storage and enterprise security controls are outside this MVP.
- Browser/device testing and user testing must be completed against the actual deployed URL before describing the application as production-ready.
