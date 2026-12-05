1. Open `/health` in `/docs` and execute with no key to show `200` (`status: "ok"`, `database: "up"`).
2. Try executing `GET /records` before authorizing to show `401` (`Invalid or missing API key`).
3. Click **Authorize**, paste the `X-API-Key` value, and click **Authorize** / **Close**.
4. Execute `GET /records?limit=5` and `GET /records/{record_id}` to show `200` with table-matching rows.
5. Execute `GET /quality-report` to show `200` (`overall_status: "PASS"`, `warning_count: 3`, 11 rules, and `by_source`).
6. Click **Authorize** -> **Logout**, then re-execute `GET /records?limit=5` to show `401` once logged out.