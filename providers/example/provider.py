# SPDX-License-Identifier: GPL-3.0-or-later
"""Minimal example provider: searches Open Library. Copy this folder to start a new one."""

from typing import List, Optional

import requests

from cps.services.Metadata import MetaRecord, MetaSourceInfo, Metadata

SEARCH_URL = "https://openlibrary.org/search.json"


class Example(Metadata):
    __name__ = "Example (Open Library)"
    __id__ = "example"

    def search(self, query: str, generic_cover: str = "", locale: str = "en") -> Optional[List[MetaRecord]]:
        if not self.active or not query:
            return []
        response = requests.get(SEARCH_URL, params={"q": query, "limit": 10}, timeout=(5, 20))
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
