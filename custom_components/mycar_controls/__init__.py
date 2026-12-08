"""MyCar Controls integration."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import MyCarClient, MyCarError
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

PLATFORMS = [Platform.LOCK, Platform.BUTTON, Platform.SWITCH, Platform.SENSOR,
             Platform.BINARY_SENSOR, Platform.DEVICE_TRACKER]
_LOGGER = logging.getLogger(__name__)


def vid(v: dict):
    return v.get("id", v.get("DeviceID"))


class MyCarCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client: MyCarClient):
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry,
                         update_interval=timedelta(seconds=entry.options.get(
                             CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)))
        self.client = client
        self.vehicles: dict[str, dict] = {}

    async def _async_update_data(self):
        try:
            if not self.vehicles:
                self.vehicles = {str(vid(v)): v for v in await self.client.get_vehicles()}
            return {k: await self.client.get_status(k) for k in self.vehicles}
        except MyCarError as err:
            raise UpdateFailed(str(err)) from err

    async def command(self, device_id: str, cmd: str):
        await self.client.run_command(device_id, cmd)
        await self.async_request_refresh()
        # The cloud status lags the car by up to a minute, so re-check a few times.
        self.hass.async_create_task(self._burst_refresh())

    async def _burst_refresh(self):
        for delay in (5, 10, 15, 30):
            await asyncio.sleep(delay)
            await self.async_refresh()


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    client = MyCarClient(async_get_clientsession(hass), entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])
    coord = MyCarCoordinator(hass, entry, client)
    await coord.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coord
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(lambda h, e: h.config_entries.async_reload(e.entry_id)))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id)
    return ok
