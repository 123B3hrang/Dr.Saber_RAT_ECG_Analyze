"""
Application State Management and Reactive Signal Context (SSOT)
"""

from typing import Optional, Dict, Any
from modules.data_loader import DataLoader

loader = DataLoader()


class AppState:
    """Singleton Application State holding loaded records, metrics, and processing caches."""
    file_path: Optional[str] = None
    file_obj: Any = None
    metadata: Optional[Dict[str, Any]] = None
    current_channel: int = 0
    current_record: int = 1

    # Filter parameters
    lowcut: float = 0.5
    highcut: float = 40.0
    apply_notch: bool = True
    notch_freq: float = 50.0

    # Full unwindowed data
    full_raw: Any = None
    full_t: Any = None
    total_duration: float = 0.0

    # Currently analyzed data (slice or full)
    raw: Any = None
    filtered: Any = None
    t: Any = None
    peaks: Any = None
    fs: float = 1000.0
    channel_name: str = "ECG"
    units: str = "uV"

    # Analysis Results
    r_analysis: Any = None
    arrhythmia: Any = None
    detector: Any = None
    sqi_result: Any = None
    wave_result: Any = None
    hrv_result: Any = None
    edr_result: Any = None

    # Time Window Custom Slice
    is_windowed: bool = False
    window_start: float = 0.0
    window_end: float = 0.0

    # Concurrency and event guard
    is_loading: bool = False


# Central singleton state instance
S = AppState()

# UI elements registry
_ui: Dict[str, Any] = {}
