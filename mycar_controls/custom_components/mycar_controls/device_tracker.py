from homeassistant.components.device_tracker import SourceType, TrackerEntity

from . import DOMAIN
from .entity import MyCarEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(MyCarTracker(c, d) for d in c.vehicles)


class MyCarTracker(MyCarEntity, TrackerEntity):
    _attr_name = "Location"
    _attr_source_type = SourceType.GPS

    def __init__(self, c, d):
        super().__init__(c, d, "tracker")

    @property
    def latitude(self):
        return self.status.get("Latitude")

    @property
    def longitude(self):
        return self.status.get("Longitude")

    @property
    def extra_state_attributes(self):
        return {"heading": self.status.get("Heading"), "gps_time": self.status.get("GpsDateTime")}
