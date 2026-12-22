"""Local, read-only animation/video quality checks."""
__version__ = "0.1.0"
from .scan import analyze_frames, scan_video
__all__ = ["analyze_frames", "scan_video", "__version__"]
