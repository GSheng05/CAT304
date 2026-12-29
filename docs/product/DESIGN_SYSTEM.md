# Premium design direction · UX-01 and UX-02

D15 records explicit approval of Review 02 and implementation in React. Horizontal routing supersedes the former production sidebar. Refer to [portal operation](../DASHBOARD.md).

## Binding direction

The premium brief supersedes older sidebar guidance for visual design and navigation. Preserve ClassGuard’s forest-green identity, neutral surfaces, readable professional typography, status semantics, accessibility and working staff tasks. The existing sidebar remains in production during specification and preview review.

Use a horizontal desktop header with brand, role-relevant destinations, current scope, connection status, alerts and account access. Show active location through text and an underline. Keep contextual tabs below the page heading when needed. Collapse lower priority links into a labelled menu at constrained widths. Mobile retains a compact top bar, visible scope and reachable alert/menu controls. Restore focus when closing a menu or detail. Never convey permission by navigation visibility alone.

## Navigation and sitemap

Use **two levels** on authenticated desktop. Level one holds ClassGuard, school or platform context, connectivity, notifications and profile/account controls. Level two is horizontal and role-specific, in this order.

| Portal | Destinations | Local navigation |
|---|---|---|
| Operator | Overview · Schools · Deployments · Devices · System · Audit | School queue → approval/detail, deployment queue → installation, inventory → diagnostics |
| Principal | Overview · Incidents · Campus · People · Devices · Reports | Campus → building → floor → classroom, People → invitations and assignments, Devices → decisions. School settings and scoped audit via context menu |
| Teacher | Overview · My Classrooms · Incidents · Requests | Classroom → sensor → relevant incident, request history → detail. Profile and password via account menu |

Public navigation connects landing, capabilities by role, campus workflow, how it works, hardware, privacy/security, FAQ, about/contact, registration → confirmation/status, sign-in and invitation acceptance. Give registration and sign-in clear destinations. Use editorial layouts, authentic redacted application screenshots, accurate architecture illustrations and genuine contact details. No invented logos, testimonials or stock illustrations. Keep public and staff identity consistent.

Draw on Vercel for whitespace and horizontal hierarchy, Linear for density and interaction quality, Stripe for administrative tables/details and Verkada Command for campus/device workflows. Create original ClassGuard screens. Avoid oversized welcomes, gradients, blanket brand fills, repetitive card grids, inflated stats, excess badges/icons, decorative charts and generic illustrations. Prefer dividers, alignment and typography. Use contextual tabs, breadcrumbs, split panes and local panels when helpful. Keep every permitted destination reachable when the tablet header collapses.

## Proposed tokens for preview evaluation

Use the premium brief’s suggested palette and type choices as the starting point. Hover, spacing, semantic and focus values are proposals. Validate actual combinations in Phase 1. Restrict #69776F to text sizes and surfaces where contrast passes, otherwise use #455D54.

| Token | Candidate value | Usage |
|---|---|---|
| brand / hover | #153D32 / #093B2C | Active navigation, primary action, white text |
| canvas / surface / rule | #FFFFFF / #F5F7F5 / #DFE5E0 | Neutral page, content, dividers |
| ink / secondary | #192620 / #69776F | Body and supporting text |
| critical / warning / healthy | #A61B26 / #804800 / #116044 | Label + distinct icon on white, never colour alone |
| unknown / focus | #475569 / #1556AE | Neutral state, 3px outline with visible offset |
| type | Inter or Geist, system-ui fallback | 32/40 page, 22/30 section, 16/24 body, 14/20 metadata, weights 400/600/700 |
| layout | 4, 8, 12, 16, 24, 32, 48 px | 12/8/4 columns for wide/tablet/phone, gutters 32/24/16 px |
| shape / motion | 4–8px radii, 150ms | Low elevation, no gratuitous motion, respect reduced motion |

Use a single evident primary action per task. Distinguish destructive actions from review choices. Keep filters visible or summarized, show date range and timezone, expose accessible chart values and tooltips. Provide labelled inputs, inline validation, keyboard order, screen-reader names, live feedback and focus return. Maintain a readable text alternative to maps, audio and charts where authorised. Avoid invented transcripts or decorative waveforms. Show unavailable evidence explicitly. Reserve red for urgent or failed, amber for pending/degraded, green for verified healthy/success. Unknown and stale are never healthy.

## Phase 1 review set

All layouts below are proposals. Use labelled synthetic fixtures. Authorisation is governed by the [matrix](ROLE_PERMISSIONS.md). Do not imply unconfirmed grants.

| Preview | Desktop task and visual hierarchy | Mobile counterpart |
|---|---|---|
| Public Website | Clear purpose, how local screening works, limitations, privacy and staff entry | Concise stacked explanation with reachable sign-in |
| Operator Portal | Service exceptions first, scoped deployment context and last contact, no routine evidence | Prioritised exception rows and device detail |
| Principal Portal | Authorised school summary, trend and outstanding follow-up with date/scope | Period selection and drill-down with restricted states |
| Teacher Portal | Urgent unresolved items, monitoring mode, activity and review action | Alert-first list, touch-friendly details, return to filters |
| Campus Explorer | Contextual campus/room view paired with searchable list, device state and freshness | Accessible list-first drill-down with scope breadcrumb |
| Incident Investigation Workspace | Master/detail with source, capture timeline, rationale, evidence controls, review history and decision | List → detail → review, preserving scroll and selected filters |

For each, present normal and relevant loading, empty, denied, stale, partial, unavailable, validation and recovery states. Include expired audio and conflicting reviews for investigation. Distinguish replay complete from offline and acknowledgement from review. Preserve all six current staff destinations where authorised. Exact URLs, copy and final token variants require review.

## Approval record

Current status **authorised to proceed under D12**. Open [the six paired previews](phase1/README.md). Before broad frontend implementation attach all 12 high-fidelity layouts, viewport and state inventory, requirement mapping, reviewer, explicit decision, date, artifact revision and change requests to [decisions](DECISIONS.md). Re-submit changed or rejected surfaces. No previews or production UI changes belong in Phase 0.


## Shared components and signature interactions

Use consistent Lucide icons with accessible names. Reuse headers, local panels, buttons, validated inputs, forms, dialogs, tables, search and filters, pagination, compact summaries, status labels, charts, notifications, skeletons, empty/error panels, confirmations and feedback. Consistent date/time and timezone labels across details, charts and exports. Preserve filter state and meaningful focus after mutations. No dead controls, fake operational values or unlabelled mock data.

- **Operator** — dense actionable approval and installation tables, filterable inventory, diagnostics and audit. **Principal** — campus coverage, attention items, teacher management and deployment decisions. **Teacher** — mobile-first classroom tasks and brief actions. Never reuse one generic overview for all three.
- **Campus Explorer** — interactive building → floor → classroom → sensors and relevant active incidents. Use a structured room grid when plans are absent. Preserve unknown floors without inventing coordinates or physical layouts.
- **Investigation** — split filtered list and detail with location, severity, AI evidence and verification, authorised waveform derived from real audio with playback and seek, transcript when available, staff, notes, activity timeline, acknowledgement, escalation and resolution. Handle denied, unsupported and expired media without synthetic traces.
- **Sensor Deployment** — show the same request in a searchable table and a workflow detail. Reflect actual decisions, responsible staff, dates, installation progress and device binding. Rejected requests cannot show as installed. Cover within portal previews. No seventh mandatory preview.
- Use realistic synthetic structures only in isolated previews. Preserve application contracts during incremental implementation after approval. Capture actual browser screenshots of every major page at desktop, tablet and phone sizes and inspect spacing, density, alignment and journeys.

## Review 02 · proposed state labels

Use [the revised walkthrough](phase1/README.md). Pending on a sensor request represents Draft v1 requested. School Active and Principal activation pending can coexist. Registration complete may have zero classrooms. An installed sensor with no heartbeat shows Unknown. Show decision and installation as separate timeline entries. These labels and states remain under review with the [contract](API_CONTRACT.md).

## D16 · Production review

Use the Phase 1 hero and role hierarchy as the reference. The live entry route is / and the sign-in route is /#/login. Authenticated shells use a shared 4vw gutter with a 1640 px maximum content width. Keep the branded header, two-level navigation, content and footer aligned. Test the collapsed menu and active underline at 360 and 768 px. Verify the desktop navigation at 1366 and 1852 px. Audit records stack into labelled rows on phones. Long incident categories take precedence over single-line timestamps. Use a single empty report when no groups exist.
