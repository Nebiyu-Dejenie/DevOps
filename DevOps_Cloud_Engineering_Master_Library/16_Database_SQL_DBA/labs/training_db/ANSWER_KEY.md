# Answer key: planted faults (spoiler!)

Try to find all of them with your own queries first.

| # | Fault | Where | Found by |
|---|---|---|---|
| 1 | Partner outage, 24 June 2026, 14:00–15:00: 159 of 205 transactions failed | `transactions` | C6, Q04 |
| 2 | 18 bank transfers stuck in PENDING (6 more recent P2P items are normal) | `transactions` | Q10 |
| 3 | 12 customers charged twice for a merchant payment | `transactions` | Q09 |
| 4 | Wallets 829, 1336 and 1803 changed by hand by `ops_user_7`, outside the ledger | `wallets`, `audit_logs` | C2, C5 |
| 5 | Settlements 611 and 4209 are 100.00 too low | `settlements` | C4 |
| 6 | 35 reconciliation exceptions in 7 days: 4 amount, 3 unknown to us, 5 missing at the partner, 7 failed here but successful there, 10 pending here but successful there, 6 pending here and not at the partner | `reconciliation_records` | Q11 |
