from talhagpt.services import notes


def test_save_note_persists_cleaned_text_and_indexes_it(tmp_path, monkeypatch):
    note_file = tmp_path / "notes.txt"
    monkeypatch.setattr(notes, "NOTES_FILE", note_file)
    indexed = []
    monkeypatch.setattr(
        notes,
        "add_text_to_memory",
        lambda text, source: indexed.append((text, source)) or "indexed",
    )

    result = notes.save_note("remember: call the dentist")

    assert result.startswith("[Note]:")
    assert "call the dentist" in note_file.read_text(encoding="utf-8")
    assert "remember:" not in note_file.read_text(encoding="utf-8")
    assert indexed == [("call the dentist", "user_note")]
