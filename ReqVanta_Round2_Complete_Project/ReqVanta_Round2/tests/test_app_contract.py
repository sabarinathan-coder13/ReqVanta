from pathlib import Path
import ast

APP = Path(__file__).parents[1] / "app.py"


def test_streamlit_entrypoint_is_valid_python_and_has_all_main_journeys():
    source = APP.read_text(encoding="utf-8")
    ast.parse(source)
    for label in ("Overview", "Requirements", "Conflicts", "Questions", "Project brief"):
        assert label in source
    for action in ("ANALYSE REQUEST", "Apply resolution", "DOWNLOAD BRIEF", "EXPORT CHECKLIST"):
        assert action in source
    assert "PROJECT_TYPES" in source
    assert "html.escape" in source


def test_streamlit_app_handles_analyzer_errors_and_empty_question_state():
    source = APP.read_text(encoding="utf-8")
    assert "except ValueError" in source
    assert "analysis_error" in source
    assert "No open questions." in source
