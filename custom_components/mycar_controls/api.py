"""Async client for the MyCar Controls (m2msuite) cloud API."""
from __future__ import annotations

import asyncio
import base64
import logging
from typing import Any

import aiohttp

from .const import (
    API_KEY_HEADER, BASE_V11, BASE_V13, CMD_DONE, CMD_FAILED, DISTRIBUTOR_ID,
)

_LOGGER = logging.getLogger(__name__)


class MyCarError(Exception):
    """Generic API error."""


class MyCarAuthError(MyCarError):
    """Credentials rejected."""


def _basic(user: str, pwd: str) -> str:
    return "Basic " + base64.b64encode(f"{user}:{pwd}".encode()).decode()


class MyCarClient:
    def __init__(self, session: aiohttp.ClientSession, email: str, password: str) -> None:
        self._session = session
        self._email = email
        self._password = password
        self.account_id: int | None = None
        self._api_key: str | None = None
        self._hdr_variant = "default"   # default | noaccept | json
        self._auth_mode = "apikey"      # apikey | password

    async def _request(self, method: str, url: str, *, auth: str, json: Any = None) -> Any:
        headers = {**API_KEY_HEADER, "Authorization": auth}
        skip: tuple = ()
        if self._hdr_variant == "noaccept":
            skip = ("Accept",)
            headers["User-Agent"] = "okhttp/4.12.0"
        elif self._hdr_variant == "json":
            headers["Accept"] = "application/json"
        try:
            async with self._session.request(
                method, url, headers=headers, json=json, skip_auto_headers=skip,
                timeout=aiohttp.ClientTimeout(total=25),
            ) as resp:
                if resp.status in (401, 403):
                    raise MyCarAuthError(f"HTTP {resp.status}")
                if resp.status >= 400:
                    raise MyCarError(f"HTTP {resp.status}: {(await resp.text())[:200]}")
                text = await resp.text()
                return await resp.json(content_type=None) if text else None
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise MyCarError(str(err)) from err

    async def login(self) -> None:
        """Email+password -> AccountID + APIKey (same call the app makes)."""
        data = await self._request(
            "GET", f"{BASE_V11}{DISTRIBUTOR_ID}/Access",
            auth=_basic(self._email, self._password),
        )
        try:
            self.account_id = int(data["AccountID"])
            self._api_key = data["APIKey"]
        except (KeyError, TypeError, ValueError) as err:
            raise MyCarAuthError("Unexpected login response") from err

    def _auth_header(self) -> str:
        if self._auth_mode == "password":
            return _basic(self._email, self._password)
        return _basic("@apikey", self._api_key)

    async def _authed(self, method: str, base: str, path: str, json: Any = None) -> Any:
        if not self._api_key:
            await self.login()
        try:
            return await self._request(method, f"{base}{path}", auth=self._auth_header(), json=json)
        except MyCarAuthError:
            await self.login()  # key expired -> re-login once
            return await self._request(method, f"{base}{path}", auth=self._auth_header(), json=json)

    @staticmethod
    def _vehicles_from(data: Any) -> tuple[list[dict], bool]:
        """Return (vehicles, is_api_docs_page)."""
        if isinstance(data, dict):
            if "endpoints" in data:
                return [], True
            lists = [v for v in data.values() if isinstance(v, list)]
            data = lists[0] if lists else [data]
        items = [d for d in (data or []) if isinstance(d, dict)]
        return [d for d in items if "id" in d or "DeviceID" in d], False

    async def get_vehicles(self) -> list[dict]:
        """Find the account's vehicles.

        The server answers with its API documentation page when it dislikes a request,
        so fall back through a few header/auth variants. The first (normal) one works
        for most accounts; whichever succeeds is remembered for later calls."""
        if not self._api_key:
            await self.login()
        urls = ((BASE_V13, f"{self.account_id}/Assets"), (BASE_V11, f"{self.account_id}/Assets"))
        for auth_mode in ("apikey", "password"):
            for variant in ("default", "noaccept", "json"):
                self._auth_mode, self._hdr_variant = auth_mode, variant
                for base, path in urls:
                    try:
                        data = await self._request("GET", f"{base}{path}", auth=self._auth_header())
                    except MyCarError as err:
                        _LOGGER.debug("Assets %s/%s/%s failed: %s", auth_mode, variant, base[-9:-7], err)
                        continue
                    vehicles, docs = self._vehicles_from(data)
                    _LOGGER.debug("Assets %s/%s/%s -> %s, %d vehicle(s)", auth_mode, variant,
                                  base[-9:-7], "docs page" if docs else type(data).__name__, len(vehicles))
                    if vehicles:
                        return vehicles
        self._auth_mode, self._hdr_variant = "apikey", "default"
        _LOGGER.warning("MyCar: no vehicles found for this account")
        return []

    async def get_status(self, device_id: int | str) -> dict:
        return await self._authed("GET", BASE_V11, f"{self.account_id}/DeviceStatus/{device_id}")

    async def send_command(self, device_id: int | str, command: str) -> int:
        data = await self._authed(
            "POST", BASE_V11, f"{self.account_id}/Commands",
            json={"DeviceID": int(device_id), "Type": command},
        )
        return int(data.get("ID", data.get("id")))

    async def command_status(self, command_id: int) -> str:
        data = await self._authed("GET", BASE_V11, f"{self.account_id}/Commands/{command_id}")
        return data.get("Status", "")

    async def run_command(self, device_id: int | str, command: str, timeout: int = 60) -> str:
        """Send a command and poll until it finishes (the app polls every 1 s)."""
        cmd_id = await self.send_command(device_id, command)
        for _ in range(timeout // 2):
            await asyncio.sleep(2)
            status = await self.command_status(cmd_id)
            if status in CMD_DONE:
                return status
            if status in CMD_FAILED:
                raise MyCarError(f"{command} ended with status {status}")
        raise MyCarError(f"{command} timed out waiting for the vehicle")
