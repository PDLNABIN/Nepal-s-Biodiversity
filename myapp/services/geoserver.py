"""GeoServer service helpers."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class GeoServerClientError(RuntimeError):
    """Raised when GeoServer calls fail."""


class GeoServerClient:
    """Thin wrapper around the GeoServer REST and WFS APIs."""

    _JSON_HEADERS = {"Accept": "application/json"}
    _LAYER_CACHE_KEY = "geoserver:layers"
    _CACHE_TIMEOUT = 60 * 5  # five minutes

    def __init__(self, *, session: Optional[requests.Session] = None) -> None:
        config = settings.GEOSERVER_CONFIG
        self.base_url = config["base_url"].rstrip("/")
        self.auth = (config["username"], config["password"])
        self.timeout = config["timeout"]
        self.session = session or requests.Session()

    # Public API -----------------------------------------------------------
    def list_layers(self, *, use_cache: bool = True) -> Dict[str, Any]:
        if use_cache:
            cached = cache.get(self._LAYER_CACHE_KEY)
            if cached is not None:
                return cached

        payload = self._request("rest/layers", headers=self._JSON_HEADERS)

        if use_cache:
            cache.set(self._LAYER_CACHE_KEY, payload, self._CACHE_TIMEOUT)

        return payload

    def get_layer_attribute_names(self, layer_name: str) -> List[str]:
        payload = self._request(
            f"rest/layers/{layer_name}", headers=self._JSON_HEADERS
        )
        attributes = payload.get("layer", {}).get("attributes", {})
        return [attr["name"] for attr in attributes if isinstance(attr, dict) and attr.get("name")]

    def run_cql_query(self, *, layer_name: str, cql_filter: str) -> Dict[str, Any]:
        params = {
            "service": "WFS",
            "version": "1.0.0",
            "request": "GetFeature",
            "typeName": layer_name,
            "outputFormat": "application/json",
            "CQL_FILTER": cql_filter,
        }
        return self._request("ows", params=params)

    # Internal helpers ----------------------------------------------------
    def _request(
        self,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        url = urljoin(f"{self.base_url}/", path)
        try:
            response = self.session.get(
                url,
                auth=self.auth,
                params=params,
                headers=headers,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            logger.exception("GeoServer request failed: url=%s", url)
            raise GeoServerClientError("Unable to reach GeoServer") from exc
        except ValueError as exc:  # invalid JSON
            logger.exception("Unexpected GeoServer response: url=%s", url)
            raise GeoServerClientError("GeoServer returned invalid JSON") from exc


__all__ = ["GeoServerClient", "GeoServerClientError"]
