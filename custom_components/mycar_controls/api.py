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

    async def _request(self, method: str, url: str, *, auth: str, json: Any = None) -> Any:
        headers = {**API_KEY_HEADER, "Authorization": auth}
        try:
            async with self._session.request(
                method, url, headers=headers, json=json,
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

    async def _authed(self, method: str, base: str, path: str, json: Any = None) -> Any:
        if not self._api_key:
            await self.login()
        try:
            return await self._request(method, f"{base}{path}",
                                       auth=_basic("@apikey", self._api_key), json=json)
        except MyCarAuthError:
            await self.login()  # key expired -> re-login once
            return await self._request(method, f"{base}{path}",
                                       auth=_basic("@apikey", self._api_key), json=json)

    async def get_vehicles(self) -> list[dict]:
        """Return the account's vehicles; logs response shape (no values) to help debugging."""
        items: list[dict] = []
        for suffix in ("", "?NESTED=SharedWith"):
            data = await self._authed("GET", BASE_V13, f"{self.account_id}/Assets{suffix}")
            if isinstance(data, dict):
                # Some responses wrap the list, e.g. {"Items": [...]}; take the first list value.
                lists = [v for v in data.values() if isinstance(v, list)]
                data = lists[0] if lists else [data]
            items = [d for d in (data or []) if isinstance(d, dict)]
            _LOGGER.warning(
                "MyCar Assets%s: %d item(s); first item keys=%s; statuses=%s",
                suffix, len(items),
                sorted(items[0].keys())[:25] if items else None,
                [d.get("status") for d in items],
            )
            if items:
                break
        return items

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
