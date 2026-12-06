from homeassistant.components.button import ButtonEntity

from . import DOMAIN
from .const import CMD_AUX, CMD_LOCATE, CMD_TRUNK, CMD_WAKE
from .entity import MyCarEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    ents = []
    for d, v in c.vehicles.items():
        ents += [MyCarButton(c, d, "trunk", "Trunk release", CMD_TRUNK),
                 MyCarButton(c, d, "locate", "Update location", CMD_LOCATE),
                 MyCarButton(c, d, "wake", "Wake up", CMD_WAKE)]
        # Only auxes the user configured in the app (aux1..aux4 -> label)
        for i in range(1, 5):
            aux = v.get(f"aux{i}") or {}
            if aux.get("label") and aux.get("command"):
                ents.append(MyCarButton(c, d, f"aux{i}", aux["label"], CMD_AUX[i - 1]))
    async_add_entities(ents)


class MyCarButton(MyCarEntity, ButtonEntity):
    def __init__(self, c, d, key, name, cmd):
        super().__init__(c, d, key)
        self._attr_name = name
        self._cmd = cmd

    async def async_press(self):
        await self.coordinator.command(self.device_id, self._cmd)
