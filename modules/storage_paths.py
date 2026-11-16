"""
Dakhm3 Dr. Saber ECG - Storage & Data Persistence SSOT
======================================================
Governs persistent user directories and files under:
Documents/Dakhm3/DrSaberECG/

Taxonomy:
- Documents/Dakhm3/DrSaberECG/CustomArrhythmias/  (Custom rules JSON)
- Documents/Dakhm3/DrSaberECG/Reports/            (Multi-sheet Excel reports)
- Documents/Dakhm3/DrSaberECG/Exports/            (Exported CSV raw & filtered data)
- Documents/Dakhm3/DrSaberECG/Config/             (App configuration & preferences)
"""

import os
import sys
from pathlib import Path


def get_system_documents_dir() -> Path:
    """
    Resolve the true user Documents directory across all systems dynamically.
    On Windows: uses Win32 SHGetFolderPathW (CSIDL_PERSONAL = 5) to account for
    OneDrive redirection, corporate policies, or non-English folder names.
    Fallback: ~/Documents.
    """
    if sys.platform == "win32":
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(300)
            # CSIDL_PERSONAL = 5
            ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf)
            if buf.value:
                p = Path(buf.value)
                if p.exists():
                    return p
        except Exception:
            pass

    # Standard fallback
    home = Path(os.path.expanduser("~"))
    docs = home / "Documents"
    if not docs.exists():
        docs.mkdir(parents=True, exist_ok=True)
    return docs


def get_base_data_dir() -> Path:
    """Return <Documents>/Dakhm3/DrSaberECG/, automatically ensuring directories exist."""
    docs = get_system_documents_dir()
    base_dir = docs / "Dakhm3" / "DrSaberECG"
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir


def get_custom_arrhythmias_dir() -> Path:
    d = get_base_data_dir() / "CustomArrhythmias"
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_custom_arrhythmias_file() -> Path:
    return get_custom_arrhythmias_dir() / "custom_rules.json"


def get_reports_dir() -> Path:
    d = get_base_data_dir() / "Reports"
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_exports_dir() -> Path:
    d = get_base_data_dir() / "Exports"
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_config_dir() -> Path:
    d = get_base_data_dir() / "Config"
    d.mkdir(parents=True, exist_ok=True)
    return d


def ensure_workspace_initialized():
    """Verify and initialize all storage subdirectories upon application startup."""
    get_base_data_dir()
    get_custom_arrhythmias_dir()
    get_reports_dir()
    get_exports_dir()
    get_config_dir()
