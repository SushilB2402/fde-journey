# Scope Document — Brindle & Oak

## Measurable Goals
- Support can find a web or till order and its status in under 1 minute, against about 20 minutes in the recent example (target to be confirmed by Dana).
- Web shop and till orders are consolidated into one `orders` table keyed on `(source, order_id)`, with no duplicate rows on replay.
- Malformed CSV rows are quarantined with a reason, without aborting the batch.
- Personal data is visible only to support and operations roles.

## Non-Goals (Out of Scope for Milestone 1)
- Any change to shop till checkout screens or cashier workflows.
- Real-time streaming across all three channels.
- Automating the phone-order spreadsheet (the manual process stays until its owner and cut-off time are confirmed).
- Production SFTP or access provisioning, and dashboards.

## Hidden Requirements Uncovered
1. **No change to till checkout screens.** Asked: "Who would use the view, and what must not change or break while we do this?"
2. **Order IDs are channel-prefixed and not unique across channels.** Asked: "How do you tell that two records are the same order or customer?"
3. **Personal data is restricted by role.** Asked: "What personal data is in these records, and who is allowed to see it?"
4. **Finance logs partial refunds separately.** Asked: "How are returns, cancellations and changes recorded?"

## Assumptions and Confirmers
| Assumption | Who confirms |
| --- | --- |
| Web shop webhooks include HMAC-SHA256 and timestamp headers | Web shop engineering |
| Till CSVs are renamed from `.tmp` to `.csv` when the upload completes | Retail IT / partner ops |
| A daily refresh is enough for operations planning | Dana (Operations Director) |
| The phone-order spreadsheet has a named owner and cut-off time | Finance / ops lead |

## Risks
| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Support sees a cancellation too late with a daily refresh | Medium | High | Apply web cancellations as they arrive; confirm how quickly till ones are needed |
| Late updates overwrite newer orders | Medium | High | Compare `updated_at` before upsert |
| Retries create duplicate rows | High | High | Unique event IDs and file-hash checks |
| Malformed till CSV rows abort the nightly load | Medium | Medium | Row-level validation and a rejects file |

## Open Questions
- Who owns the phone-order cut-off time, and how are later orders handled?
- What is the exact spring-sale date and peak daily order volume?
- Who is alerted if the nightly till CSV does not arrive?

## First Milestone
- **Deliverable:** web shop webhooks and till CSV ingestion into a SQLite `orders` table, replay-safe, with a rejects report.
- **Target date:** 2027-01-02
- **Acceptance test:** replaying 50 synthetic orders with injected duplicates, stale updates and a bad signature leaves the stored count equal to the expected unique count, with no duplicate `(source, order_id)` rows.
