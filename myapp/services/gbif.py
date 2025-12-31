"""Helpers for working with the GBIF API."""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any, Dict, Optional
from urllib.parse import urljoin

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class GBIFClientError(RuntimeError):
    """Raised when GBIF API calls fail."""


class GBIFClient:
    def __init__(self, *, session: Optional[requests.Session] = None) -> None:
        config = settings.GBIF_CONFIG
        self.base_url = config["base_url"].rstrip("/")
        self.timeout = config["timeout"]
        self.default_country = config["default_country"]
        self.default_taxon_key = config["default_taxon_key"]
        self.default_year_start = config.get("default_year_start", 2000)
        self.default_year_end = config.get("default_year_end", 2020)
        self.invasive_dataset_key = config.get("invasive_dataset_key")
        self.session = session or requests.Session()

    def search_occurrences(
        self,
        *,
        country: Optional[str] = None,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        taxon_key: Optional[str] = None,
        dataset_key: Optional[str] = None,
        limit: int = 300,
        use_cache: bool = True,
        apply_default_country: bool = True,
        **extra_params: Any,
    ) -> Dict[str, Any]:
        params = {"limit": max(1, min(limit, 500))}
        params.update(extra_params)
        if country:
            params["country"] = country
        elif apply_default_country and self.default_country:
            params["country"] = self.default_country

        if taxon_key:
            params["taxonKey"] = taxon_key
        elif self.default_taxon_key:
            params["taxonKey"] = self.default_taxon_key

        if year_from or year_to:
            start = year_from or year_to
            end = year_to or year_from
            if start and end:
                params["year"] = f"{start},{end}"
        else:
            params["year"] = f"{self.default_year_start},{self.default_year_end}"

        if dataset_key:
            params["datasetKey"] = dataset_key

        cache_key = self._build_cache_key("gbif:occurrences", params)
        if use_cache:
            cached = cache.get(cache_key)
            if cached is not None:
                return cached

        payload = self._request("occurrence/search", params=params)
        feature_collection = self._to_feature_collection(payload)

        if use_cache:
            cache.set(cache_key, feature_collection, 60 * 5)

        return feature_collection

    # Internal helpers ----------------------------------------------------
    def _request(self, path: str, *, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = urljoin(f"{self.base_url}/", path)
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            logger.exception("GBIF request failed: url=%s", url)
            raise GBIFClientError("Unable to reach GBIF") from exc
        except ValueError as exc:
            logger.exception("Invalid GBIF response: url=%s", url)
            raise GBIFClientError("GBIF returned invalid JSON") from exc

    @staticmethod
    def _build_cache_key(prefix: str, params: Dict[str, Any]) -> str:
        serialized = json.dumps(params, sort_keys=True)
        digest = hashlib.md5(serialized.encode("utf-8")).hexdigest()
        return f"{prefix}:{digest}"

    @staticmethod
    def _to_feature_collection(payload: Dict[str, Any]) -> Dict[str, Any]:
        results = payload.get("results", [])
        features = []
        for result in results:
            lon = result.get("decimalLongitude")
            lat = result.get("decimalLatitude")
            if lon is None or lat is None:
                continue
            features.append(
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [lon, lat],
                    },
                    "properties": result,
                }
            )
        return {"type": "FeatureCollection", "features": features}


__all__ = ["GBIFClient", "GBIFClientError"]
