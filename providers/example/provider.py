# SPDX-License-Identifier: GPL-3.0-or-later
"""Minimal example provider: searches Open Library. Copy this folder to start a new one."""

from typing import List, Optional

import requests

from cps.services.Metadata import MetaRecord, MetaSourceInfo, Metadata

SEARCH_URL = "https://openlibrary.org/search.json"


class Example(Metadata):
    __name__ = "Example (Open Library)"
    __id__ = "example"
    # Optional: settings the admin fills in from the wrench next to the provider in
    # Settings > Metadata. Read them with self.setting(key). See the README.
    settings_help = "Open Library asks heavy users to say who they are in the User-Agent."
    settings_link = "https://openlibrary.org/developers/api"
    settings_fields = [
        {"key": "email", "label": "Contact email", "type": "text", "recommended": True,
         "help": "Sent in the User-Agent so Open Library can reach you."},
        {"key": "limit", "label": "Results per search", "type": "choice",
         "choices": [["5", "5"], ["10", "10"], ["20", "20"]], "default": "10"},
    ]

    def search(self, query: str, generic_cover: str = "", locale: str = "en") -> Optional[List[MetaRecord]]:
        if not self.active or not query:
            return []
        email = self.setting("email")
        agent = f"Calibre-Web-Automated ({email})" if email else "Calibre-Web-Automated"
        response = requests.get(SEARCH_URL, params={"q": query, "limit": int(self.setting("limit"))},
                                headers={"User-Agent": agent}, timeout=(5, 20))
        response.raise_for_status()
        source = MetaSourceInfo(id=self.__id__, description=self.__name__, link="https://openlibrary.org")
        records = []
        for doc in response.json().get("docs", []):
            key = doc.get("key", "")
            cover_id = doc.get("cover_i")
            records.append(MetaRecord(
                id=key,
                title=doc.get("title", ""),
                authors=doc.get("author_name", []),
                url=f"https://openlibrary.org{key}",
                source=source,
                cover=f"https://covers.openlibrary.org/b/id/{cover_id}-L.jpg" if cover_id else generic_cover,
                publishedDate=str(doc.get("first_publish_year", "")),
                identifiers={"isbn": doc["isbn"][0]} if doc.get("isbn") else {},
            ))
        return records
