# Telegram alerts

Optional. Each staff member connects their own Telegram, then gets a message for new incidents.
Messages contain only the alert type, room and time, unless recordings are turned on. Phone numbers are not used.

## Turn it on

1. In Telegram, open **@BotFather**, send `/newbot` and follow the steps. It gives you a bot token.
2. Save the token in a file on the server that only the service can read (`chmod 600`). Never commit it.
3. On an existing database, run once as the owner: `deploy/schools-migration.sql`, then `deploy/telegram-migration.sql`, then `deploy/grants.sql`.
4. Set `CG_TELEGRAM_TOKEN_FILE` to that file and restart the server.
5. The server needs outgoing HTTPS to `api.telegram.org`. It needs no public address and no open port.

Without `CG_TELEGRAM_TOKEN_FILE`, the feature is off and nothing contacts Telegram.

## Connect

Sign in → **Phone Alerts** → **Connect Telegram** → open the link and press Start, or type the code on a phone.
A code works once, for 10 minutes. `/stop` in Telegram or **Disconnect** in ClassGuard ends it.

## Responding

- Every alert has an **I'm responding** button, in Telegram and on the incident page. Everyone's message then shows who is going and when. Only one person can respond at a time.
- **I can't go** cancels it and sends a new message to the other staff who can see that alert.
- If a high priority alert has no response and no review after 2 minutes, principals who connected Telegram get "nobody has responded".
- One response or reminder covers the same room for 10 minutes, so repeated alerts do not send many reminders. New alerts are still sent normally.
- If no principal is connected, Phone Alerts says so. Nothing else can tell anyone, so staff must not rely on this alone.
- An alert older than 10 minutes gets no reminder, for example after the server was offline.
- The responder's name goes to Telegram.

## Recordings in Telegram (demo only)

Off by default. A principal can turn it on for their school in **Phone Alerts**. The recording then
arrives as a silent voice message after the alert text.

- The recording leaves the school. Copies stay in staff chats after ClassGuard deletes its own, and turning this off does not remove them. A bot can only delete its messages within 48 hours.
- Use it only for demos with your own voices, unless the school has approved it.
- Each recording sent is in the audit log. A failed recording never delays or cancels the text.
- It needs the `av` package, which is installed with `faster-whisper`.
- The planned replacement is a **Listen** button that opens the incident in ClassGuard, once phones can reach the server.

## Behaviour

- High priority alerts are always sent. A review-level alert is skipped if that person got any alert in the last 2 minutes. Every alert is still saved on the dashboard.
- Failed messages are retried for 10 minutes, then marked Not delivered.
- A Telegram fault never stops an incident from being saved.
- One server may use a bot token at a time.
- People get the same alerts they can open on the dashboard: principals get their school, teachers get their own rooms, operators get none. This is checked again just before sending.
- Not built yet: a **Listen** button that opens the dashboard.
