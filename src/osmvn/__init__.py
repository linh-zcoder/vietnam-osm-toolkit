"""osmvn: dữ liệu OpenStreetMap Việt Nam với biển đảo và tỉnh thành theo quy định của Việt Nam."""
from .download import download
from .engine import Report, check, fix
from .rules import Places, Provinces, Rules

__version__ = "0.1.0"
__all__ = ["download", "fix", "check", "Report", "Rules", "Places", "Provinces"]
