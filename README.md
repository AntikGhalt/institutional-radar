# Institutional Radar

Institutional Radar is a weekly economic-intelligence agenda for Italian and international institutional publications. It combines deterministic collection, two independent research stages, a concise Italian email digest, a broad Excel calendar and calendar-import links.

## What it monitors

Sixteen institutions: ISTAT, Eurostat, INPS, Ministry of Labour (MLPS), INAPP, Unioncamere, INAIL, ILO, Banca d’Italia, MEF, OECD, World Bank, CNEL, ADAPT, Fondazione Studi Consulenti del Lavoro and DG EMPL. Editorial priorities are labour markets, wages, productivity, households and consumption, services/trade/tourism, key macroeconomic and demographic releases, and poverty measurement. See [editorial policy](config/editorial.md) and [source configuration](config/sources.json).

## Weekly workflow

All times are **Europe/Rome** (local time, including daylight saving). The weekly ID is Sunday YYYY-MM-DD; the research horizon begins the following Monday and covers 30 days.

```mermaid
flowchart TD
  subgraph SUN["WEEKEND — collection, two independent reviews and delivery"]
    direction TB
    A["SAT 22:00 · GitHub Actions / Python<br/>SUN 10:20 · collection fallback<br/>Fetch 16 sources; extract dated candidates"] --> B[("collection.json<br/>Immutable snapshot + parser diagnostics")]
    B --> C["≈20:58 · Claude routine<br/>Official research + editorial selection<br/>Check previous edition and date changes"]
    C --> D["Same-repository data-only PR<br/>claude/ branch · review.json"]
    D --> E["Ordinary CI · optional wake-up if Claude arrives late<br/>No separate validator workflow"]
    E --> F["22:00 · ChatGPT scheduler<br/>Independent research, coverage, dates and relevance<br/>Write audit-findings.json (partial accepted)"]
    F --> G{"Independent findings available?"}
    G -->|Yes| H[("main · audit-findings.json<br/>Python validates and integrates")]
    G -->|No / unavailable| I["No findings<br/>Validated Claude PR or raw fallback"]
    B -. "Raw candidates if review missing" .-> J
    E -. "Valid data-only PR fallback" .-> J
    H --> J["On both valid handoffs · immediate finalization<br/>SUN 23:30 · delivery deadline<br/>MON 07:15 / 10:25 · recovery<br/>Trusted main validates both handoffs<br/>Build once: metrics, HTML, Excel, ICS"]
    I --> J
    F -. "Monday 05:45 recovery audit if still pending" .-> H
    J --> K{"Coverage complete and handoffs healthy?"}
    K -->|Yes| L["Normal digest if stages healthy<br/>Per-event verification labels"]
    K -->|No| M["Partial / critical digest as appropriate<br/>Single-review ICS labelled da verificare"]
    L --> N["Commit delivery reservation<br/>Publish event files + manifest + metrics"]
    M --> N
    N --> O["SMTP · send once<br/>Record delivery.json"]
  end
  O --> P["MONDAY ≈09:00 · ChatGPT watchdog<br/>Check delivery, handoffs, parser quality, regressions"]
  P --> Q{"Actionable failure?"}
  Q -->|No| R["No alert"]
  Q -->|Yes| S["Request recovery if safe / notify owner / maintenance PR<br/>Regression test; owner reviews and merges"]
  classDef machine fill:#e8f3f5,stroke:#347786,color:#183e46
  classDef ai fill:#f1ecf9,stroke:#7960a8,color:#39255d
  classDef data fill:#f5f5f5,stroke:#999,color:#333
  classDef alert fill:#fff1d9,stroke:#ba8734,color:#60420b
  class A,E,J,N,O machine
  class C,F,P ai
  class B,H data
  class I,M,S alert
```

| When | Executor | Result |
| --- | --- | --- |
| Saturday 22:00 | GitHub collection | Immutable candidate snapshot for the following Sunday |
| Sunday 10:20 | GitHub collection fallback | Collect only if the current snapshot is missing |
| Sunday ~20:58 | Claude routine | Reviewed data-only pull request |
| On PR/update | Ordinary CI | Software tests; finalizer independently validates PR data |
| Sunday 22:00 | ChatGPT audit | Bounded independent research; single JSON handoff |
| On valid findings (partial or complete) + Claude handoff | GitHub finalization | Immediate digest with per-event verification labels |
| Sunday 23:30 | GitHub finalization deadline | Deliver even if independent audit is missing; clearly label partial output |
| Monday 05:45 | ChatGPT recovery audit | Only if findings are absent and edition is not reserved/delivered |
| Monday 07:15 and 10:25 | GitHub recovery | Retry only an unreserved, undelivered edition; partial/critical if stages remain missing |
| Monday ~09:00 | ChatGPT watchdog / maintenance | Request safe recovery on missing delivery; alert on actionable issue; separate maintenance PR if reproducible |

External schedulers and GitHub jobs may start late or be skipped. Saturday collection targets the following Sunday; Sunday/Monday retries use the same ID. A findings commit (partial or complete) with a valid Claude handoff triggers early delivery. If Claude arrives later, completion of ordinary CI on the owner’s same-repository Claude PR wakes the same finalizer; CI is a signal only, not a validation gate. Scheduled finalization remains a fallback. The finalizer always runs trusted main, never PR code or artifacts, and verifies the exact review data and its origin itself. The audit is optional for delivery after the Sunday 23:30 deadline: a validated Claude review is used if available, otherwise raw candidates and diagnostics. Missing independent findings means single-review dates and ICS are explicitly labelled da verificare. Monday 07:15 and 10:25 are independent scheduled recovery attempts for a missed delivery. The current edition's validated recovery request on main can trigger finalization after the deadline, subject to the same enable flags and reservation rules; code changes alone do not trigger production mail. Duplicate reservations are blocked, and the Monday watchdog covers even a finalizer that never started. The watchdog may create one recovery-request.json after the deadline when no receipt or active finalizer exists; this triggers GitHub without a server or code changes. Neither AI agent sends mail. Public research artifacts, not private email or personal calendars, are the handoff.

## Data collection and editorial policy

| Institution | Structured adapter |
| --- | --- |
| ISTAT | Official press iCalendar and discovery of additional public feeds |
| Eurostat | Official release-calendar iCalendar |
| INPS | Observatory calendar HTML table |
| MLPS | Annual SISCO calendar PDF (pdftotext) |
| Banca d’Italia | Monthly agenda HTML |
| Other sources | Official candidate links and independent research |

Python candidates are leads, not approved events. Claude researches official calendars and off-calendar announcements, and selects useful high/medium events for days 1–7, 8–21 and 22–30. ChatGPT independently researches omissions, dates and evidence, then writes a single bounded findings JSON. Python validates the collection binding and combines the handoffs without editing or merging Claude’s PR. Same-title/date matches can corroborate dates; conflicting dates are tentative and excluded from calendar import. Calendar-only discoveries are preserved without cluttering the email.

## What arrives

- **HTML digest:** numbered items, official links, date certainty, relevance, and **NEW / ALREADY REPORTED / POSTPONED / ADVANCED / DATE TO VERIFY** markers (in Italian), compared with the last sent nonempty edition.
- **Excel workbook (`calendario-completo.xlsx`):** three sheets — Calendario, Variazioni, Metriche — with real calendar dates, compact frozen first two columns and header, filters and native clickable source / Google Calendar / Outlook / individual ICS links where available. CSV remains a machine-readable workflow artifact, not a mail attachment.
- **ICS:** confirmed high-relevance events in a bulk file; confirmed high/medium items have individual ICS downloads. Single-review dates are labelled da verificare in event titles and the attachment name. Unverified raw candidates have clearly labelled draft links only. Cancelled or superseded dates are not offered for import. A cancellation or reschedule is confirmed only with official evidence. Silence does not prove cancellation; exact-title date conflicts are flagged for verification. Previously imported items are not automatically deleted or modified in the recipient's calendar.
- **Metrics:** distinct Python candidates, Claude selections and unmatched additions, final audit additions/removals/changed fields, final selected count. Original Claude data remain unchanged and integration differences are measured even for partial findings; unknown counts stay unknown. Matching uses normalized institution/date/title and measures recorded differences, not causal credit or truth.
- **Health:** stage handoffs, parser quality, and coverage gaps. A missing/invalid stage or limited research produces a partial digest; a valid partial handoff resets the missed-delivery streak. Two consecutive absent/invalid/unverifiable handoffs trigger a critical header. Parser quality is reported separately, not misrepresented as a failed agent. No stale previous collection is substituted.

## Repository layout

```
.github/workflows/  Collection, CI, parser smoke, finalization, preview
agents/             Canonical review, audit and maintenance contracts
config/             Source configuration and editorial policy
data/YYYY-MM-DD/    Immutable collection, review handoff, findings, recovery request, health, delivery, manifest, metrics
src/                Collection, validation, history, metrics, rendering, spreadsheet, delivery
tests/fixtures/     Small public source-format regression samples
tests/              Offline unit and integration tests
docs/               Architecture and operating notes
```

## Running locally

Python 3.12 recommended; install Poppler's pdftotext for the SISCO adapter.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m src.parser_smoke
python -m src.radar collect --date YYYY-MM-DD --demo
python -m src.radar demo-review --date YYYY-MM-DD
python -m src.radar validate --date YYYY-MM-DD
python -m src.radar finalize --date YYYY-MM-DD
```

Use an unused Sunday ID for a demo, and never send synthetic events. Omit --demo for live collection. Existing snapshots are immutable. Local previews are written to output/; smoke probes save bounded public format excerpts for regression review.

## Configuration and deployment

Create repository Actions secrets SMTP_USER, SMTP_PASSWORD and NOTIFY_TO. Set repository variables ENABLE_SCHEDULE=true and ENABLE_EMAIL=true for scheduled collection/finalization and SMTP. SMTP_HOST and SMTP_PORT are optional (defaults smtp.gmail.com / 465, SSL). No automatic-merge variable or separate PR validation workflow is required; the trusted finalizer checks PR data itself. Configure the Claude routine to read agents/review.md and the ChatGPT audit to read agents/audit.md; the Monday watchdog follows agents/maintenance.md. The contracts in main are the source of truth.

Read-only real digest preview: [Preview real digest](.github/workflows/preview.yml) rebuilds the latest delivered live edition, checks calendar URLs, workbook freeze panes, and MIME attachments and publishes a preview artifact without sending mail. Manual preview: run finalization with send=false and test_email=false. For a labelled test email use an already reviewed live Sunday ID with send=false and test_email=true. Tests do not modify production receipts or publish individual ICS links. Production delivery is blocked for future Sunday IDs and never repeats a sent run.

## Integrity and limitations

PR validation never executes PR code. The finalizer reads the data-only Claude PR without merging it; independent findings are separate. Legacy audit records remain readable. Maintenance changes require owner approval. A reservation is committed before SMTP and binds the rendered files; ambiguous attempts require inspection, not automatic retry. Source failures, unavailable schedules, changing site formats, and approximate matching can leave gaps. A healthy workflow is not proof of exhaustive coverage or inbox receipt. No credentials or personal information belong in this public repository.

See [architecture](docs/architecture.md), [review](agents/review.md), [audit](agents/audit.md) and [maintenance](agents/maintenance.md).
