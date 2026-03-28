"""
client.py
=========
Binance USDT-M Futures Testnet API wrapper.

Responsibilities
----------------
- Build and sign requests using HMAC-SHA256.
- Handle HTTP communication (retries, timeouts).
- Log every outgoing request and incoming response.
- Surface structured API errors as BinanceAPIError exceptions.
"""

import hashlib
import hmac
import logging
import os
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

try:
    from .logging_config import logger as _root_logger
except ImportError:
    from bot.logging_config import logger as _root_logger

# ---------------------------------------------------------------------------
# Module logger
# ---------------------------------------------------------------------------
log = logging.getLogger("trading_bot.client")

# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-2xx response or an error body."""

    def __init__(self, status_code: int, code: int, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"[HTTP {status_code}] Binance error {code}: {message}")


class MissingCredentialsError(Exception):
    """Raised when API key or secret is not configured."""


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures REST API.

    Parameters
    ----------
    api_key:    Binance API key (read from env if not passed directly).
    secret_key: Binance secret key (read from env if not passed directly).
    base_url:   Base URL for the futures endpoint. Defaults to testnet.
    timeout:    HTTP request timeout in seconds.
    """

    DEFAULT_BASE_URL = "https://testnet.binancefuture.com"
    ORDER_ENDPOINT   = "/fapi/v1/order"

    def __init__(
        self,
        api_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: int = 10,
    ):
        self.api_key    = api_key    or os.getenv("BINANCE_API_KEY", "").strip()
        self.secret_key = secret_key or os.getenv("BINANCE_SECRET_KEY", "").strip()
        self.base_url   = base_url.rstrip("/")
        self.timeout    = timeout

        if not self.api_key or not self.secret_key:
            raise MissingCredentialsError(
                "BINANCE_API_KEY and BINANCE_SECRET_KEY must be set in the .env file "
                "or passed explicitly to BinanceFuturesClient."
            )

        self._session = self._build_session()
        log.debug("BinanceFuturesClient initialised (base_url=%s)", self.base_url)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _build_session() -> requests.Session:
        """Create a requests.Session with automatic retry logic."""
        session = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["POST", "GET"],
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def _timestamp(self) -> int:
        """Return current UTC time in milliseconds."""
        return int(time.time() * 1000)

    def _sign(self, query_string: str) -> str:
        """
        Generate HMAC-SHA256 signature for the query string.

        Args:
            query_string: URL-encoded parameter string (without 'signature=').

        Returns:
            Hex-encoded signature string.
        """
        return hmac.new(
            self.secret_key.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _build_signed_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Append timestamp and signature to the parameter dict.

        Args:
            params: Raw request parameters.

        Returns:
            Parameters dict with 'timestamp' and 'signature' added.
        """
        params["timestamp"] = self._timestamp()
        query_string = urlencode(params)
        params["signature"] = self._sign(query_string)
        return params

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def place_order(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Submit a new order to the Binance Futures Testnet.

        Args:
            payload: Order parameters (symbol, side, type, quantity, price…).
                     Do NOT include timestamp or signature — they are added here.

        Returns:
            Parsed JSON response dict from Binance on success.

        Raises:
            BinanceAPIError:      On non-2xx HTTP status or Binance error body.
            requests.Timeout:     If the request exceeds self.timeout seconds.
            requests.ConnectionError: On network-level failures.
        """
        url     = f"{self.base_url}{self.ORDER_ENDPOINT}"
        headers = {"X-MBX-APIKEY": self.api_key}
        signed  = self._build_signed_params(dict(payload))  # copy to avoid mutation

        log.info(
            "POST %s | params: %s",
            self.ORDER_ENDPOINT,
            {k: v for k, v in signed.items() if k != "signature"},  # redact sig from logs
        )

        try:
            response = self._session.post(
                url,
                params=signed,
                headers=headers,
                timeout=self.timeout,
            )
        except requests.Timeout:
            log.error("Request timed out after %ss (url=%s)", self.timeout, url)
            raise
        except requests.ConnectionError as exc:
            log.error("Network error while connecting to %s: %s", url, exc)
            raise

        log.info(
            "Response | status=%s | body=%s",
            response.status_code,
            response.text[:500],  # truncate very long bodies in the log
        )

        # Parse and validate response
        try:
            data = response.json()
        except ValueError:
            log.error("Non-JSON response body: %s", response.text)
            raise BinanceAPIError(response.status_code, -1, response.text)

        if not response.ok or "code" in data and data["code"] < 0:
            code    = data.get("code", response.status_code)
            message = data.get("msg", response.text)
            log.error("Binance API error | code=%s | msg=%s", code, message)
            raise BinanceAPIError(response.status_code, code, message)

        return data
