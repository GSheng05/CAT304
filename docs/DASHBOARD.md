# Staff dashboard

Build the React application from the repository root with a recent Node.js 22 or 24 installation. FastAPI serves the build on the same origin as the API and WebSocket.

```sh
npm --prefix dashboard ci
npm --prefix dashboard run lint
npm --prefix dashboard run build
```

## Review workflow

1. Open the configured HTTPS origin on a device that trusts the server certificate. Sign in with your own account. Use the unsecured laptop baseline only on loopback for a controlled comparison.
2. Check the edge signal, MQTT connection and configured verifier. A missing heartbeat, broker failure or skipped event means the display may be incomplete. The dashboard can show saved records while capture is offline.
3. A new note produces an in-app alert. **Open note** selects it even while filtering or using an administrator page. Review the source, reason and sound labels. The sound scores do not tell you how likely an incident was. Play the recording only when authorised. Staff make the decision.
4. Select **Real incident**, **Harmless** or **Not sure**. Other connected dashboards refresh their view. Sign out before leaving a shared device. If sign-out fails, keep the device secure and retry once connected.

| Capability | Teacher | Administrator |
| --- | --- | --- |
| View, filter, play and review recent notes | Yes | Yes |
| Confirm permanent deletion | No | Yes |
| Read the latest 200 audit actions | No | Yes |
| Save minimum priority and retention policy | No | Yes |

The feed counts up to 100 recent notes. **Audit log** shows server actions in the browser's local time. Use **Refresh** to see later actions. Under **Settings**, lowering retention can remove older evidence immediately. Increasing it does not extend existing expiry dates. **High only** suppresses new review-level records, including all alerts from the experimental Mizar adapter.

## Delivery and limits

A signed-in tab opens a same-origin WebSocket, reloads notes on refresh events and retries with a delay of 1–15 seconds after disconnects. A ten-second poll and window focus also reconcile with the server. The feed replaces its snapshot so deleted and expired records disappear. Sign-out removes the workspace. Failed sign-out leaves a retry screen. The browser stores no credentials or incident records in local storage.

**Enable desktop alerts** requests browser permission where available. A hidden tab can show a generic notice without a name, transcript or recording. The in-app banner points to the newest inserted note since the previous snapshot. Concurrent arrivals remain in the list. Initial sign-in does not notify for existing records. There is no background push service. Closed or suspended tabs, browser permission limits and network outages can delay or prevent alerts. Never rely on this prototype as the sole emergency channel.

## Browser test

After installing the server and test dependencies, build the dashboard and run the following commands from the project root on a machine that can run a temporary PostgreSQL cluster as an unprivileged user.

```sh
python -m pip install playwright pgserver
python -m playwright install chromium
python -m dashboard.tests.browser_smoke
```

Set `CHROMIUM_PATH` to use an installed Chromium instead. The 22 December 2026 run passed with Playwright and headless Chromium from `@sparticuz/chromium` 158.0.1. The test ran real FastAPI, WebSockets and PostgreSQL on loopback using random temporary credentials, synthetic silence and two directly inserted incident records. It exercised teacher and administrator sign-in, initial layout width at 360 × 740 and 1366 × 768, in-app alerts, playback, cross-session review updates, audit entries, retention changes, expiry, deletion and sign-out. It also exercised the original laptop server with SQLite and an injected note. Lint and the production build passed.

These checks exclude microphone capture, MQTT, classification accuracy, OS-level notification delivery, physical phones and LAN certificate setup. After configuring the LAN, repeat the review flow on an actual second device, interrupt and restore the connection, verify stale notes disappear and check notification permissions on that device.
