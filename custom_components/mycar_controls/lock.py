from homeassistant.components.lock import LockEntity

from . import DOMAIN
from .const import CMD_LOCK, CMD_UNLOCK
from .entity import MyCarEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(MyCarLock(c, d) for d in c.vehicles)


class MyCarLock(MyCarEntity, LockEntity):
    _attr_name = "Doors"

    def __init__(self, c, d):
        super().__init__(c, d, "lock")

    @property
    def is_locked(self):
        s = (self.status.get("DoorStatus") or "").lower()
        return True if s == "locked" else False if s == "unlocked" else None

    async def async_lock(self, **kw):
        await self.coordinator.command(self.device_id, CMD_LOCK)

    async def async_unlock(self, **kw):
        await self.coordinator.command(self.device_id, CMD_UNLOCK)
