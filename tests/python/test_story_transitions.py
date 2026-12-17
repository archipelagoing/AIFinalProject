from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_story_transition_layer_is_visual_only_and_motion_safe():
    source = (ROOT / "app.py").read_text(encoding="utf-8")

    assert "def show_story_transition" in source
    assert 'aria-hidden="true"' in source
    assert 'data-transition="{key}"' in source
    assert "prefers-reduced-motion: reduce" in source
    assert "compass-story-arrive" in source


def test_story_transitions_do_not_replace_native_navigation_or_evidence_rendering():
    source = (ROOT / "app.py").read_text(encoding="utf-8")

    # The handoff is additive: existing native controls and source-row renderer
    # remain the implementation of navigation and evidence.
    assert 'st.radio("Story progression"' in source
    assert "evidence_rows(" in source
    assert 'st.expander("Reveal source rows")' in source
    assert 'st.expander("Scenario baseline source rows")' in source
