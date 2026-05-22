import re

from app.plugins.base import SitePlugin


class SoundCloudPlugin(SitePlugin):
    id = "soundcloud"
    display_name = "SoundCloud"
    url_patterns = (re.compile(r"https?://(?:www\.)?soundcloud\.com/", re.I),)

    def build_extract_opts(self, single_video: bool = False) -> dict:
        return {"noplaylist": single_video}
