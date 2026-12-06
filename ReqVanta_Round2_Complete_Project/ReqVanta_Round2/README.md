# ReqVanta — Round 2 MVP

**Clarity Before Execution**  
A requirements-clarification assistant for freelancers and small teams.

This starter project follows the ReqVanta Round 1 proposal and Sowbarnika's backend handoff:
- One request per analysis; website/e-commerce website checklist.
- Ten scored fields, with Confirmed / Unclear / Missing statuses.
- Evidence phrases and original character positions for extracted evidence.
- Defined MVP conflicts: page-count vs named pages, budget cap vs approved amount, and delivery dates.
- Up to seven prioritized clarification questions.
- Editable project brief and readiness score.
- Session-only application state; no database, accounts, or request history.

## 1. Requirements

- Windows 10/11
- Python 3.10 or 3.11 recommended
- Internet connection for initial package installation

## 2. Install and run on Windows

1. Extract `ReqVanta_Round2.zip`.
2. Open the extracted `ReqVanta_Round2` folder.
3. In File Explorer, click the address bar, type `cmd`, and press Enter.
4. Create a virtual environment:

   ```bat
   py -3.11 -m venv .venv
   ```

5. Activate it:

   ```bat
   .venv\Scripts\activate
   ```

6. Upgrade pip and install packages:

   ```bat
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

7. Run the application:

   ```bat
   streamlit run app.py
   ```

8. Your browser should open the local app, usually at `http://localhost:8501`.

If `py -3.11` is unavailable, install Python 3.11 from python.org, enable **Add Python to PATH**, reopen Command Prompt and retry.

## 3. Test the backend

With the virtual environment active:

```bat
pytest -q
```

The included tests cover the proposal's 20% sample and the three defined conflict types. Passing these tests does not replace the full 30-request validation target in Round 1.

## 4. Deploy to Streamlit Community Cloud

1. Create a GitHub repository, for example `reqvanta-round2`.
2. Upload all files and folders from this project (do not upload `.venv`).
3. Open Streamlit Community Cloud and sign in with GitHub.
4. Choose **Create app**, select the repository, branch and `app.py`.
5. Deploy and wait for the build to finish.
6. Open the public URL in an incognito/private browser window and test the complete workflow.

Do not put confidential client messages or personal data into a public demo. The app does not save request content in a database, but the hosting platform still processes traffic and service data.

## 5. Project structure

```text
ReqVanta_Round2/
├── app.py
├── reqvanta/
│   ├── __init__.py
│   └── analyzer.py
├── tests/
│   └── test_analyzer.py
├── .streamlit/
│   └── config.toml
├── requirements.txt
└── README.md
```

## 6. Demo scenario

The app starts with the proposal's sample:
> Build a modern e-commerce website quickly with payment integration.

Expected baseline:
- Confirmed: 1
- Unclear: 2
- Missing: 7
- Readiness: 20%
- Label: Incomplete

Then test the teammate handoff scenarios:
- B: detailed portfolio request
- C: five pages stated but six page names listed
- D: INR 20,000 cap vs INR 30,000 approved amount
- E: 15 June launch vs 20 June delivery

## 7. Important implementation notes

- This is a deterministic rule-based MVP, not a general AI parser.
- The rules are intentionally conservative and may need refinement against labelled test requests.
- Relative dates, ambiguous currency and unusual wording should be reviewed by a human.
- Conflict resolution is a user choice; ReqVanta does not decide which conflicting value is correct.
- The readiness score measures checklist completeness, not probability of project success.
- The original conflict phrases remain available in the conflict audit after a user resolution.

## 8. Before submission

- Run all included tests.
- Test all five handoff scenarios manually.
- Build a 30-request labelled test set and report actual classification agreement.
- Verify 100% source traceability for Confirmed items in that test set.
- Verify no unsupported details are inserted into generated briefs.
- Ask at least five representative users to complete paste → review → edit → copy without help, if time permits.
- Do not claim validation targets have been achieved until measured.
