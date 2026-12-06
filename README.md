# MyCar Controls for Home Assistant (unofficial)

Cloud integration for the MyCar Controls app (`app.com.automobility.mycar.control`, M2M Suite backend).
API endpoints and models were derived from app version 4.7.19 for interoperability with your own account.

**Entities per vehicle:** door lock, device tracker (GPS), battery voltage, signal strength, temperature,
speed, ignition, engine-running + online binary sensors, buttons (trunk, locate, wake, your configured auxes),
and an optional remote start/stop switch.

## Install
Copy `custom_components/mycar_controls` into your HA `config/custom_components`, restart,
then Settings → Devices & Services → Add Integration → MyCar Controls.

## Safety
- Remote start is OFF by default. Enable it under the integration's Options. Never trigger it from
  automations that could run with the car in an enclosed garage.
- Polling is 5 min by default (min 60 s). The vehicle module is cellular; don't hammer it.
- Lock/unlock/start commands are real and take ~5-30 s to be acknowledged by the car.
- Unofficial and unsupported; the vendor may change the API. The app sends a shared `x-api-key`
  header; it is included in `const.py` exactly as the app does.
- The app pins TLS certs for `*.m2msuite.com`; this integration uses normal TLS verification
  and is not affected.
