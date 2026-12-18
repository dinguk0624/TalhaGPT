from pathlib import Path

from talhagpt.infrastructure.paths import resolve_project_path
from talhagpt.tools.filesystem import list_directory, read_local_file


def test_resolve_project_readme():
    path, err = resolve_project_path("README.md")
    assert err is None
    assert path is not None
    assert path.name == "README.md"
    assert path.is_file()


def test_resolve_leading_slash_as_project_relative():
    path, err = resolve_project_path("/README.md")
    assert err is None
    assert path is not None
    assert path == Path(__file__).resolve().parent.parent / "README.md"


def test_blocks_path_traversal():
    path, err = resolve_project_path("../secret.txt")
    assert path is None
    assert err is not None


def test_blocks_hidden_path_for_all_file_tools(tmp_path, monkeypatch):
    from talhagpt.infrastructure import paths

    monkeypatch.setattr(paths, "project_root", lambda: tmp_path)
    (tmp_path / ".env").write_text("API_KEY=secret", encoding="utf-8")

    path, err = resolve_project_path(".env")

    assert path is None
    assert err is not None
    assert "hassas dosyalara erişim engellendi" in err


def test_read_readme():
    content = read_local_file("README.md")
    assert content.startswith("[Dosya: README.md]")
    assert "TalhaGPT" in content


def test_blocks_hidden_and_secret_files(tmp_path, monkeypatch):
    from talhagpt.infrastructure import paths

    monkeypatch.setattr(paths, "project_root", lambda: tmp_path)
    (tmp_path / ".env").write_text("API_KEY=secret", encoding="utf-8")
    (tmp_path / "client_secret.json").write_text("secret", encoding="utf-8")

    assert "hassas dosyalara erişim engellendi" in read_local_file(".env")
    assert "hassas dosyalara erişim engellendi" in read_local_file(
        "client_secret.json"
    )


def test_directory_listing_hides_hidden_and_secret_files(tmp_path, monkeypatch):
    from talhagpt.infrastructure import paths

    monkeypatch.setattr(paths, "project_root", lambda: tmp_path)
    (tmp_path / ".env").write_text("API_KEY=secret", encoding="utf-8")
    (tmp_path / "api_token.txt").write_text("secret", encoding="utf-8")
    (tmp_path / "README.md").write_text("public", encoding="utf-8")

    listing = list_directory(".")
    assert "README.md" in listing
    assert ".env" not in listing
    assert "api_token.txt" not in listing
