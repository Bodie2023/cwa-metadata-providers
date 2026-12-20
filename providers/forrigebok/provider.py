# SPDX-License-Identifier: GPL-3.0-or-later
"""Forrigebok: Norwegian library data from Biblioteksentralen's open API."""

# API document: https://forrigebok.no/apidoc/v2023-01-12
import re
from os import getenv
from typing import List, Optional

import requests
from babel import Locale

from cps import logger
from cps.services.Metadata import Metadata, MetaRecord, MetaSourceInfo
from cps.services.bookshop_metadata import isbn_from_query, language_names

log = logger.create()

# Publication languages are free-text Norwegian names, e.g. "norsk bokmål" or "Norsk (bokmål)".
LANGUAGE_CODES = {name.lower(): code for code, name in Locale.parse("nb").languages.items()}


class ForrigeBok(Metadata):
    __name__ = "ForrigeBok"
    __id__ = "forrigebok"
    DESCRIPTION = "Forrigebok (Biblioteksentralen)"
    META_URL = "https://forrigebok.no/"
    BOOK_URL = "https://nestebok.no/verk/"
    SEARCH_URL = "https://forrigebok.no/api/v2023-01-12/works"
    CONTACT_EMAIL_ENV = "FORRIGEBOK_CONTACT_EMAIL"  # still read when nothing is saved
    MAX_QUERY_LENGTH = 50
    settings_help = ("Biblioteksentralen asks every client for a contact email, sent with each search. "
                     "Their data is CC BY-NC 4.0: fine for a personal library.")
    settings_link = "https://forrigebok.no/apidoc/v2023-01-12"
    settings_fields = [
        {"key": "contact_email", "label": "Contact email", "type": "text", "required": True,
         "placeholder": "you@example.org",
         "help": "Where Biblioteksentralen can reach you about your use of the API."},
    ]

    def search(
        self, query: str, generic_cover: str = "", locale: str = "en"
    ) -> Optional[List[MetaRecord]]:
        if not self.active or not query:
            return []

        # The API asks for a contact email: one for the whole server (set in the provider's
        # settings), since ingest auto-fetch searches without a logged-in user.
        contact_email = (self.setting("contact_email") or getenv(ForrigeBok.CONTACT_EMAIL_ENV, "")).strip()
        if not contact_email:
            log.warning("Forrigebok needs a contact email; add one in Settings > Metadata "
                        "(the wrench next to Forrigebok).")
            return []

        isbn = isbn_from_query(query)
        if isbn:
            params = {"isbn": isbn}
        else:
            params = {"query": query.strip()[:ForrigeBok.MAX_QUERY_LENGTH]}

        try:
            response = requests.get(
                ForrigeBok.SEARCH_URL,
                params=params,
                headers={"client-identifier": f"Calibre-Web Automated ({contact_email})"},
                timeout=(5, 20),
            )
            response.raise_for_status()
        except requests.HTTPError as e:
            log.warning("Forrigebok search failed: HTTP %s", e.response.status_code)
            return []
        except requests.RequestException as e:
            log.warning("Forrigebok search failed: %s", e)
            return []

        results = []
        for work in response.json().get("works", []):
            results.append(self._parse_work(work, isbn, generic_cover, locale))
        return results

    def _parse_work(
        self, work: dict, isbn: Optional[str], generic_cover: str, locale: str
    ) -> MetaRecord:
        metadata = work["simplifiedPresentationMetadata"]
        match = MetaRecord(
            id=work["id"],
            title=metadata["title"],
            authors=metadata.get("authors") or [],
            url=ForrigeBok.BOOK_URL + work["id"],
            source=MetaSourceInfo(
                id=self.__id__,
                description=ForrigeBok.DESCRIPTION,
                link=ForrigeBok.META_URL,
            ),
        )
        match.description = metadata.get("description") or ""
        match.cover = metadata.get("coverImage") or generic_cover
        match.tags = self._parse_tags(metadata)
        match.publishedDate = self._parse_date(metadata.get("originalYear"))
        match.identifiers = {"forrigebok": work["id"]}

        # A work lists editions in many languages; only an ISBN search tells which one is meant.
        edition = self._find_edition(work, isbn)
        if edition:
            match.identifiers["isbn"] = edition["isbn"]
            match.languages = self._parse_languages(edition.get("language"), locale)
            edition_date = self._parse_date(edition.get("datePublished"))
            if edition_date:
                match.publishedDate = edition_date
            if edition.get("coverImage"):
                match.cover = edition["coverImage"]
        return match

    @staticmethod
    def _find_edition(work: dict, isbn: Optional[str]) -> Optional[dict]:
        if not isbn:
            return None
        for publication in work.get("publications", []):
            if publication.get("isbn") == isbn:
                return publication
        return None

    @staticmethod
    def _parse_tags(metadata: dict) -> List[str]:
        tags = []
        for tag in (metadata.get("genre") or []) + (metadata.get("about") or []):
            if tag not in tags:
                tags.append(tag)
        return tags

    @staticmethod
    def _parse_date(year: Optional[str]) -> str:
        if year and re.fullmatch(r"\d{4}", year):
            return f"{year}-01-01"
        return ""

    @staticmethod
    def _parse_languages(language_name: Optional[str], locale: str) -> List[str]:
        if not language_name:
            return []
        normalized = re.sub(r"[()]", "", language_name).strip().lower()
        code = LANGUAGE_CODES.get(normalized)
        if code is None:
            log.debug("Forrigebok: no language code for %r", language_name)
            return []
        return language_names([code], locale)
