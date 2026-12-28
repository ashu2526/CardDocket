# How it works

One Python program serves one page on `localhost`, and reads mail every 15 minutes.

```
bank mail ── signed by the bank? ──┬─ alert: one spend or payment ──┐
 (Gmail, read-only)                └─ statement: locked PDF ────────┤
                                       unlock, read, add up         ├─ SQLite ── page ── UPI link or QR
CRED receipt ── a bill paid there ──────────────────────────────────┘
```

| File | Job |
|---|---|
| `start` | sets up `.venv` once, then runs everything |
| `cardstack/server.py` | the page, its API, setup and the 15 minute cycle |
| `cardstack/mail.py` | the two ways into Gmail, and who really signed a mail |
| `cardstack/sync.py` | new mail in, each mail once |
| `cardstack/alerts.py` | an alert mail becomes a spend or a payment |
| `cardstack/pdfs.py` | which card a statement belongs to, and its password |
| `cardstack/statements.py` | a statement PDF becomes a bill with all its lines |
| `cardstack/issuers.py` | per bank: UPI ID format and mail domains |
| `cardstack/groups.py`, `names.py` | tidy shop names, and spending groups |
| `cardstack/store.py` | the database and the payment rules |
| `cardstack/index.html` | the whole page |

## Rules the code keeps

- **Never guess an amount.** A mail that does not fit a known layout is left out. A bill whose lines do not add up is marked.
- **Mail can never set a UPI ID.** It comes only from what you type.
- **Bank and last 4 digits decide the card,** so two cards from one bank do not mix.
- **Counting a payment twice would hide part of a bill.** Banks and CRED can both mail about one payment, so when in doubt it counts once.
- **Only this computer can ask.** The server checks the address used to reach it and a header that other websites cannot send.

## Private files

All in `~/.cardstack` (or `CARDSTACK_DATA`): `cardstack.db`, `settings.json` (your Gmail key and the statement passwords), `sync.json`, `statements.json`, `log.txt` and the statement PDFs, still locked.
