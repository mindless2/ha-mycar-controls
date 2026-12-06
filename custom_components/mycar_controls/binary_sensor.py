from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from . import DOMAIN
from .entity import MyCarEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    ents = []
    for d in c.vehicles:
        ents += [Online(c, d), Engine(c, d)]
    async_add_entities(ents)


class Online(MyCarEntity, BinarySensorEntity):
    _attr_name = "MyCar device online"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, c, d):
        super().__init__(c, d, "online")

    @property
    def is_on(self):
        return bool(self.status.get("Online"))


class Engine(MyCarEntity, BinarySensorEntity):
    _attr_name = "Engine running"
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, c, d):
        super().__init__(c, d, "engine_running")

    @property
    def is_on(self):
        return (self.status.get("EngineStatus") or "").lower() == "on"
