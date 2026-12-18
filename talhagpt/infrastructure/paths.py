"""Path resolution and access restrictions for project-local files."""

from __future__ import annotations

from pathlib import Path

_SENSITIVE_NAMES = {
    "authorized_keys",
    "credentials",
    "known_hosts",
    "id_rsa",
    "id_ed25519",
}
_SENSITIVE_SUFFIXES = {".key", ".pem", ".p12", ".pfx"}
_SENSITIVE_NAME_PARTS = {
    "secret",
    "secrets",
    "credential",
    "credentials",
    "token",
    "tokens",
}


def project_root() -> Path:
    """Return the repository root, independent of the current working directory."""
    return Path(__file__).resolve().parents[2]


def is_sensitive_path(path: Path) -> bool:
    """Identify hidden files and paths likely to contain credentials or secrets."""
    parts = path.relative_to(project_root()).parts
    for part in parts:
        name = part.casefold()
        name_parts = set(name.replace(".", "_").replace("-", "_").split("_"))
        if (
            name.startswith(".")
            or name in _SENSITIVE_NAMES
            or any(
                name.startswith(sensitive_name + ".")
                for sensitive_name in _SENSITIVE_NAMES
            )
            or name_parts & _SENSITIVE_NAME_PARTS
            or {"private", "key"} <= name_parts
            or Path(name).suffix in _SENSITIVE_SUFFIXES
        ):
            return True
    return False


def resolve_project_path(file_path: str) -> tuple[Path | None, str | None]:
    """Resolve a project-local path while rejecting traversal outside the root."""
    if not file_path or not str(file_path).strip():
        return None, "[Okuma Hatası]: Dosya yolu boş olamaz."

    clean = str(file_path).strip().strip("'\"")
    root = project_root()

    candidate = Path(clean)
    if not candidate.is_absolute():
        candidate = root / candidate
    candidate = candidate.resolve()

    try:
        candidate.relative_to(root)
    except ValueError:
        # Models often emit "/README.md"; treat that as project-relative.
        retry = (root / Path(clean.lstrip("/\\"))).resolve()
        try:
            retry.relative_to(root)
            candidate = retry
        except ValueError:
            return None, "[Okuma Hatası]: Proje dizini dışındaki dosyalara erişim engellendi."

    if is_sensitive_path(candidate):
        return None, "[Okuma Hatası]: Gizli veya hassas dosyalara erişim engellendi."

    return candidate, None
