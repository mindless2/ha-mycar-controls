"""Constants for MyCar Controls."""
from datetime import timedelta

DOMAIN = "mycar_controls"

# Endpoints recovered from MyCar Controls Android app 4.7.19 (distributor 100002)
BASE_V11 = "https://api.m2msuite.com/v1.1/109.2/"
BASE_V13 = "https://api.m2msuite.com/v1.3/109.2/"
DISTRIBUTOR_ID = "100002"
# Static application key the official app sends with every request.
API_KEY_HEADER = {"x-api-key": "2691dfb4-515a-11ec-98db-121287c280f1"}

CONF_SCAN_INTERVAL = "scan_interval"
CONF_ALLOW_START = "allow_remote_start"
DEFAULT_SCAN_INTERVAL = 300  # seconds; keep slow, the device is cellular
MIN_SCAN_INTERVAL = 60
SCAN_INTERVAL = timedelta(seconds=DEFAULT_SCAN_INTERVAL)

CMD_LOCK = "DoorLock"
CMD_UNLOCK = "DoorUnlock"
CMD_START = "EngineStart"
CMD_STOP = "EngineStop"
CMD_TRUNK = "TrunkRelease"
CMD_LOCATE = "Locate"
CMD_WAKE = "WakeUp"
CMD_AUX = ("Aux1Activate", "Aux2Activate", "Aux3Activate", "Aux4Activate")

CMD_DONE = {"Success"}
CMD_FAILED = {"Nak", "HardwareTimeout", "TimedOut", "Failed", "Squelched"}
