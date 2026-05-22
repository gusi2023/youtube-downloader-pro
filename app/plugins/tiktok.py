import re

from app.plugins.base import SitePlugin


class TikTokPlugin(SitePlugin):
    id = "tiktok"
    display_name = "TikTok"
    url_patterns = (re.compile(r"https?://(?:www\.)?tiktok\.com/", re.I),)

    def build_extract_opts(self, single_video: bool = False) -> dict:
        return {}
