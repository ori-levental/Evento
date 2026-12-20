"""
Lightweight Supabase PostgREST HTTPS client using Python's standard library only.
Zero external pip dependencies; supports full CRUD and upsert over HTTPS.
"""

import json
import os
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib import error as urllib_error
from urllib import parse as urllib_parse
from urllib import request as urllib_request

HttpTransport = Callable[[str, str, Dict[str, str], Optional[bytes], float], Tuple[int, bytes]]


class SupabaseError(Exception):
    """Raised when a Supabase PostgREST HTTP call fails."""


def _resolve_url_and_key(
    url: Optional[str] = None,
    api_key: Optional[str] = None,
) -> Tuple[str, str]:
    resolved_url = (url if url is not None else os.environ.get("SUPABASE_URL", "")).strip().rstrip("/")
    resolved_key = (
        api_key
        if api_key is not None
        else (
            os.environ.get("SUPABASE_KEY", "").strip()
            or os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
            or os.environ.get("SUPABASE_ANON_KEY", "").strip()
        )
    ).strip()
    return resolved_url, resolved_key


def is_supabase_configured(url: Optional[str] = None, api_key: Optional[str] = None) -> bool:
    """Returns True when both SUPABASE_URL and SUPABASE_KEY are set."""
    resolved_url, resolved_key = _resolve_url_and_key(url, api_key)
    return bool(resolved_url and resolved_key)


class SupabaseRestClient:
    """
    Minimal PostgREST client for `https://<project>.supabase.co/rest/v1/<table>`.
    """

    def __init__(
        self,
        url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout_seconds: float = 10.0,
        transport: Optional[HttpTransport] = None,
    ) -> None:
        self._explicit_url = url
        self._explicit_key = api_key
        self.timeout_seconds = timeout_seconds
        self._transport = transport or self._default_transport

    @property
    def base_url(self) -> str:
        url, _ = _resolve_url_and_key(self._explicit_url, self._explicit_key)
        return url

    @property
    def api_key(self) -> str:
        _, key = _resolve_url_and_key(self._explicit_url, self._explicit_key)
        return key

    @staticmethod
    def _default_transport(
        method: str,
        url: str,
        headers: Dict[str, str],
        body: Optional[bytes],
        timeout: float,
    ) -> Tuple[int, bytes]:
        req = urllib_request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib_request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read()
        except urllib_error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")[:300]
            raise SupabaseError(f"Supabase HTTP {exc.code}: {detail}") from exc
        except (urllib_error.URLError, TimeoutError, OSError) as exc:
            raise SupabaseError(f"Supabase connection error: {exc}") from exc

    def _headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        key = self.api_key
        if not self.base_url or not key:
            raise SupabaseError("SUPABASE_URL and SUPABASE_KEY must be configured.")
        headers = {
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if extra:
            headers.update(extra)
        return headers

    def _build_url(self, table: str, params: Optional[Dict[str, str]] = None) -> str:
        raw_base = self.base_url.rstrip("/")
        parsed = urllib_parse.urlparse(raw_base)
        if parsed.scheme and parsed.netloc:
            origin = f"{parsed.scheme}://{parsed.netloc}"
        else:
            origin = raw_base
        url = f"{origin}/rest/v1/{table}"
        if params:
            url += "?" + urllib_parse.urlencode(params, safe=".,()*:")
        return url

    def select(
        self,
        table: str,
        filters: Optional[Dict[str, str]] = None,
        order: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, str] = {"select": "*"}
        if filters:
            params.update(filters)
        if order:
            params["order"] = order
        if limit is not None and limit > 0:
            params["limit"] = str(limit)
        _, raw = self._transport("GET", self._build_url(table, params), self._headers(), None, self.timeout_seconds)
        return json.loads(raw.decode("utf-8")) if raw else []

    def upsert(
        self,
        table: str,
        row: Dict[str, Any],
        on_conflict: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        params = {"on_conflict": on_conflict} if on_conflict else None
        headers = self._headers({"Prefer": "resolution=merge-duplicates,return=representation"})
        body = json.dumps(row, ensure_ascii=False).encode("utf-8")
        _, raw = self._transport("POST", self._build_url(table, params), headers, body, self.timeout_seconds)
        return json.loads(raw.decode("utf-8")) if raw else []

    def patch(
        self,
        table: str,
        filters: Dict[str, str],
        changes: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        headers = self._headers({"Prefer": "return=representation"})
        body = json.dumps(changes, ensure_ascii=False).encode("utf-8")
        _, raw = self._transport("PATCH", self._build_url(table, filters), headers, body, self.timeout_seconds)
        return json.loads(raw.decode("utf-8")) if raw else []

    def delete(
        self,
        table: str,
        filters: Dict[str, str],
    ) -> List[Dict[str, Any]]:
        headers = self._headers({"Prefer": "return=representation"})
        _, raw = self._transport("DELETE", self._build_url(table, filters), headers, None, self.timeout_seconds)
        return json.loads(raw.decode("utf-8")) if raw else []
