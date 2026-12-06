from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


class MyCarEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, device_id: str, key: str):
        super().__init__(coordinator)
        self.device_id = device_id
        self._attr_unique_id = f"{device_id}_{key}"
        v = coordinator.vehicles[device_id]
        name = " ".join(str(v.get(k, "")) for k in ("year", "make", "model")).strip() or f"Vehicle {device_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)}, name=name, manufacturer="MyCar / Automobility",
            model=v.get("productCode") or None, serial_number=v.get("serial") or None)

    @property
    def status(self) -> dict:
        return self.coordinator.data.get(self.device_id) or {}

    @property
    def available(self) -> bool:
        return super().available and bool(self.status)
