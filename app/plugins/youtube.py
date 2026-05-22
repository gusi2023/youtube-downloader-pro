from __future__ import annotations

import re

from app.plugins.base import SitePlugin


class YouTubePlugin(SitePlugin):
    id = "youtube"
    display_name = "YouTube"
    url_patterns = (
        re.compile(r"https?://(?:www\.)?youtube\.com/", re.I),
        re.compile(r"https?://(?:www\.)?youtu\.be/", re.I),
        re.compile(r"https?://music\.youtube\.com/", re.I),
    )

    def build_extract_opts(self, single_video: bool = False) -> dict:
        opts: dict = {}
        if single_video:
            opts["noplaylist"] = True
        return opts
