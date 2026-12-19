"""Smoke tests for the scheme editor's duplicate-name guards. Real Tk
dialog (hidden root); skipped where Tk isn't available."""
import tkinter as tk

import pytest

from cartomanic.engine.project import Project, Tier
from cartomanic.gui import scheme_editor_dialog
from cartomanic.gui.scheme_editor_dialog import SchemeEditorDialog


@pytest.fixture
def root():
    try:
        r = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk indisponível: {exc}")
    r.withdraw()
    yield r
    r.destroy()


@pytest.fixture
def warnings(monkeypatch):
    shown = []
    monkeypatch.setattr(scheme_editor_dialog.messagebox, "showwarning", lambda *a, **k: shown.append(a))
    monkeypatch.setattr(scheme_editor_dialog.messagebox, "showerror", lambda *a, **k: shown.append(a))
    return shown


@pytest.fixture
def editor(root):
    project = Project.new("t")
    project.set_scheme([Tier("C1", "#000000", 0), Tier("C2", "#111111", 1), Tier("C3", "#222222", 2)])
    dialog = SchemeEditorDialog(root, project)
    yield dialog, project
    if dialog.winfo_exists():
        dialog.destroy()
    project.close()


def test_add_many_after_a_removal_never_repeats_a_name(editor, monkeypatch):
    dialog, _project = editor
    dialog.tree.selection_set("0")
    dialog._remove_tier()  # C2, C3 left -- next position (3) is "C3" again
    monkeypatch.setattr(scheme_editor_dialog.simpledialog, "askinteger", lambda *a, **k: 2)
    dialog._add_many()
    names = [t.name for t in dialog._tiers]
    assert len(names) == len(set(names)), names
    assert names == ["C2", "C3", "C4", "C5"]


def test_renaming_to_an_existing_name_is_refused(editor, warnings):
    dialog, _project = editor
    dialog.tree.selection_set("0")
    dialog.update()
    dialog.name_var.set("C2")
    dialog._apply_name()
    assert [t.name for t in dialog._tiers] == ["C1", "C2", "C3"]
    assert dialog.name_var.get() == "C1"
    assert warnings


def test_save_with_duplicates_writes_nothing(editor, warnings):
    dialog, project = editor
    before = project.get_scheme()
    dialog._tiers.append(Tier("C1", "#333333", 3))  # bypass the UI guards
    dialog._save()
    assert project.get_scheme() == before
    assert warnings
    assert dialog.winfo_exists()  # stays open so the user can fix it
