"""Remote engine start/stop. Only created when explicitly enabled in options."""
from homeassistant.components.switch import SwitchEntity

from . import DOMAIN
from .const import CONF_ALLOW_START, CMD_START, CMD_STOP
from .entity import MyCarEntity


async def async_setup_entry(hass, entry, async_add_entities):
    if not entry.options.get(CONF_ALLOW_START):
        return
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(MyCarEngine(c, d) for d in c.vehicles)


class MyCarEngine(MyCarEntity, SwitchEntity):
    _attr_name = "Remote start"

    def __init__(self, c, d):
        super().__init__(c, d, "engine")

    @property
    def is_on(self):
        return (self.status.get("EngineStatus") or "").lower() == "on"

    async def async_turn_on(self, **kw):
        await self.coordinator.command(self.device_id, CMD_START)

    async def async_turn_off(self, **kw):
        await self.coordinator.command(self.device_id, CMD_STOP)
