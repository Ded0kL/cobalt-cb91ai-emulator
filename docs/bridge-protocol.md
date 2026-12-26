# Bridge Protocol (planned / partial)

The browser UI in `web/` is already able to render glass frames and accept
button input. A local bridge will connect it to Renode and scenario scripts.

## UI -> bridge / firmware

- `button`: `{ "type": "button", "key": "L"|"M"|"A", "pressed": true|false }`
- `reset`: `{ "type": "reset", "boot": "watch"|"app" }`
- `battery`: state-of-charge/voltage setpoint
- `microphone`: upload/play WAV or stream PCM to PDM
- `motion`: gesture/step/wrist events for BMA400
- `backlight`: enable/intensity/colour (when manual override is enabled)
- `phone`: connect/disconnect/pair/passkey/send-link/OTA commands

## bridge -> UI

```json
{
  "type": "cobalt-emu-state",
  "glass": [[false, "... 24 booleans ..."], [24], [24]],
  "raw": "000000000000000000000000000000000000000000000000000000",
  "display": { "on": true, "duty": "1/3", "inversion": "frame", "apoff": false },
  "backlight": { "enabled": false, "intensity": 0.0, "colour": "#d8ffcf" },
  "status": { "pc": "0x0c123", "state": "running", "firmware": "0.2.1+32" }
}
```

`web/app.js` currently listens for `window.postMessage` messages of
`type: "cobalt-emu-state"` and accepts a `glass` 3×24 matrix plus optional
`backlight`. The future bridge can use `postMessage` (iframe), WebSocket or a
small local HTTP/SSE server; the message shape is intentionally transport
agnostic.

## Determinism

- All external inputs (timezone/RTC, battery curve, microphone file, BMA400
  sequence, phone script) are provided by the scenario, not read from the host
  clock/random device.
- `scripts/run-boot-poc.sh` already sets the Renode quantum and virtual time;
  scenario replays must use the same mechanism for reproducible screenshots.
