# Staff dashboard

## Integrated portals · D15

Run `sh deploy/quickstart.sh` in Linux or WSL2. This creates a temporary school through the account APIs and prints three random sign-ins. Use separate browser profiles to demonstrate different roles. The React client serves the public site and role workspaces from the same build. In production, use [the security guide](SECURITY.md) and the [upgrade sequence](SCHOOL-UPGRADE.md). Never use the temporary identities or demo certificates in production.

- From the public page, register a school. Operator opens Schools, selects a record and activates it. Pending staff can sign out and sign in again after approval.
- Principal creates a building and classroom under Campus, then invites a teacher through People. Share the one-time link privately. The teacher opens it while signed out. Principal refreshes People, expands Assignments and saves the selected rooms.
- Teacher opens Requests and requests a sensor. Principal approves in Devices. Operator records installation under Deployments. Follow the stop and drain instructions before unlinking. The current MQTT topic only supports room1. Assignment records do not prove connectivity.
- School staff use System Health for monitoring, Phone Alerts for optional messaging and their username for profile changes. Principal Reports supports printing aggregate results. Operator System and Audit show limited service and deployment metadata only.

URLs use fragments such as `#/schools/1`, `#/campus/1` and `#/incidents/1`. Main navigation uses the first segment to determine the current tab. Back and forward preserve these destinations. List search and pagination remain local component state. Never put invitation URLs into screenshots or logs.

The dashboard uses the same origin as FastAPI and the authenticated WebSocket. Build it from the repository root using Node.js 22 or 24.

```sh
npm --prefix dashboard ci
npm --prefix dashboard run lint
npm --prefix dashboard run build
```

## Staff workflow

- **Overview** shows counts for all retained records, UTC-day activity, recent unresolved incidents first, and the current operating state. Select a summary card to filter incidents.
- **Incidents** searches metadata, category, severity, review status and dates. Results are paginated on the server. Select a record to inspect the assessment, timestamps, evidence, sound labels and review history. Audio is released only on an authenticated request.
- **Analytics** aggregates retained PostgreSQL records for the selected local date range. Trend buckets use UTC days. Review outcomes describe staff decisions and do not measure model accuracy.
- **System Health** distinguishes listening, replay, completed replay, degraded, offline and unknown states. Counters are cumulative. A new failure affects the state for 60 seconds, while an active error or unavailable component remains visible.
- **Audit Log** and **Settings** are principal-only. Audit filters and pagination operate on the server. Shortening retention can immediately remove evidence. Increasing retention does not extend existing expiry dates.
- Review **Needs further review** remains unresolved. A revision check prevents overwriting another staff member's review. Reload the latest result after a conflict.

Teachers can review and play evidence. Principals can also delete records and change policy. Permissions are enforced by the API. Staff must verify automated assessments and transcripts.

## Notifications and connection

The notification centre tracks newly observed incident IDs in the current tab and deduplicates them. The tab retains up to 100 unread notifications. Existing incidents remain available in the incident list. A ten-second poll reconciles missed WebSocket updates, with reconnect backoff. A disconnected dashboard displays a stale-data warning. Browser desktop alerts are optional and contain no transcript or recording. Closed or suspended tabs can miss notifications. ClassGuard is not an emergency dispatch system.

## Existing database upgrade

Stop the verification service and back up the database and separately managed evidence key according to your local policy. Run the migration as the database owner before starting the new service.

```sh
psql "$OWNER_DSN" -v ON_ERROR_STOP=1 -f deploy/dashboard-migration.sql
# Set CG_DSN to the owner connection and CG_KEY to the existing key path.
python -m deploy.backfill_categories
```

The migration adds review attribution, revisions and category metadata. The backfill decrypts existing details locally and writes only category names to the metadata column. Category, device, time and review metadata are searchable in PostgreSQL. Audio and transcript details remain encrypted. Historical records with no category remain uncategorised. Use the restricted service account for normal operation after migration. Fresh installations use the current schema and grants.

## Browser validation and screenshots

The isolated fixture creates synthetic UI records and generated tones in a temporary PostgreSQL database. It does not run inference. Install the test dependencies and Playwright Chromium, build the dashboard, then run

```sh
python -m pip install playwright pgserver
python -m playwright install chromium
python -m tests.dashboard_acceptance --screenshots docs/screenshots --result docs/screenshots/acceptance.json
```

Set `--chromium /path/to/chromium` to use an installed browser. The screenshots in [screenshots](screenshots/) show synthetic UI fixtures, including the desktop and mobile layouts. The real detection demos are documented in [TESTING.md](../TESTING.md). Physical phone access and certificate trust remain pending.

## Production review · D16

Open the quickstart URL and choose **Sign in** or append `/#/login` to the printed origin. Use separate browser profiles for different roles. Tabs in a single profile share the same session. The public links explain screening, privacy and role responsibilities. Use the invitation link in a signed-out browser.

- Operator can open each school status count, filter the school directory, review applications, inspect the installation queue and check the service snapshot.
- Principal can invite a teacher in People and search the teacher directory. Expand Assignments to replace room access. Use Campus to create a building before a classroom.
- Teacher can open an unresolved priority incident directly, inspect assigned rooms and submit sensor requests. If no rooms are assigned, contact the principal.

For the synthetic screenshot journey run `PYTHONPATH=. CHROMIUM_PATH=/path/to/chromium CG_SCREENSHOTS=/tmp/portals .venv/bin/python dashboard/tests/portals.py` after the dashboard build. Browser captures are UI evidence. Synthetic priority records are inserted into a disposable database after installation and are independent of acoustic model measurements.
