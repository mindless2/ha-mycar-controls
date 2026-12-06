from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfElectricPotential

from . import DOMAIN
from .entity import MyCarEntity


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


SENSORS = [
    ("voltage", "Battery voltage", "ExternalVoltage", SensorDeviceClass.VOLTAGE,
     UnitOfElectricPotential.VOLT, _f, None),
    ("rssi", "Signal strength", "Rssi", None, None, _f, EntityCategory.DIAGNOSTIC),
    ("temperature", "Vehicle temperature", "BypassTemperature", None, None, _f, None),
    ("speed", "Speed", "Speed", None, None, _f, None),
    ("ignition", "Ignition", "IgnitionStatus", None, None, lambda x: x or None, None),
]


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(MyCarSensor(c, d, *s) for d in c.vehicles for s in SENSORS)


class MyCarSensor(MyCarEntity, SensorEntity):
    def __init__(self, c, d, key, name, field, dc, unit, conv, cat):
        super().__init__(c, d, key)
        self._attr_name, self._field, self._conv = name, field, conv
        self._attr_device_class, self._attr_native_unit_of_measurement = dc, unit
        self._attr_entity_category = cat
        if conv is _f:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        return self._conv(self.status.get(self._field))
