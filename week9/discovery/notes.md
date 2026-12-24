# Discovery Notes — Brindle & Oak (Raw)

> Keep any audio recordings or raw transcripts outside this repository.

## Meeting Metadata
- Date: 2026-12-24
- Participants: Sushil B, Dana (Operations Director, simulated)
- Transcript location: outside the repository (`Documents\week9_brindle_oak_kickoff_transcript.md`)

## Findings (Tagged: said | inferred | assumed)
- [said] Dana wants "one view of orders" before the spring sale (early April).
- [said] Orders come from three channels: web shop, shop tills, and a manual phone-order spreadsheet.
- [said] Dispatch, customer support, and ops (Dana) are the primary users for daily stock and backlog checks.
- [said] A recent pain point: a customer called about a missing sofa order where the till showed paid and the web shop did not; staff spent about 20 minutes reconciling.
- [said] Till checkout screens must not change as part of this work.
- [said] Web shop emits webhooks; tills drop a nightly CSV; phone orders live in a manual Excel sheet.
- [said] Order IDs are channel-prefixed (`W-`, `T-`) and not globally unique across channels.
- [said] Daily freshness is enough for planning, though support needs timely visibility of cancellations.
- [said] Partial refunds are logged separately by finance.
- [said] Personal data (names, addresses, emails) must be restricted to support and ops roles.
- [said] Success 6 weeks after launch: fewer "where's my order" escalations and no manual CSV merging.
- [inferred] Orders must be keyed by `(source, order_id)` rather than `order_id` alone to prevent collisions.
- [inferred] Late or out-of-order updates should compare `updated_at` so stale data cannot overwrite newer state.
- [assumed] Web shop webhooks support HMAC-SHA256 and timestamp headers for signature verification.
- [assumed] Till CSVs can be uploaded as `.tmp` and renamed to `.csv` when complete.

## Hidden requirements I missed (from Dana's reveal after END)
- Explicit SLA on the phone-order spreadsheet cut-off time and owner sign-off (question that would have uncovered it: *"Who owns the phone-order spreadsheet cut-off, and what happens to orders entered after it?"*).

## Self-Review (K3)
- **Good follow-up:** asking for a recent example surfaced the 20-minute sofa-order reconciliation gap.
- **Missed cue:** did not pin down the phone-order spreadsheet cut-off time and owner.
- **Leading question to fix:** avoid assuming webhook or SFTP formats before asking what each system exports.
- **Next time:** confirm data-owner sign-off and cut-off times before closing the playback.
