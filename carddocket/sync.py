"""The cycle: new bank mail -> spends, payments and statement PDFs. Safe to run any time; every mail is handled once."""
import collections, datetime as dt, os, time
import alerts, mail, mailbills, pdfs, settings, statements
from issuers import ISSUERS
from store import Store

VERSION = 1   # raise this when the statement reader learns something new, and unread statements are tried again
# The banks moved their mail to .bank.in addresses between December 2025 and April 2026. Both are needed for a year of bills.
STATEMENTS = ('from:{cc.statements@axis.bank.in cc.statements@axisbank.com credit_cards@icici.bank.in credit_cards@icicibank.com '
              'emailstatements.cards@hdfcbank.bank.in emailstatements.cards@hdfcbank.net statement@idfcfirst.bank.in statement@idfcfirstbank.com '
              'statements@sbicard.com donotreply@bobcard.co.in noreply@slice.bank.in creditcardstatement@mail.hsbc.bank.in creditcardstatement@mail.hsbc.co.in} '
              'has:attachment filename:pdf')
FIRST = dict(alerts=60, statements=400)   # days to look back the first time


def date(ts):
    return dt.date.fromtimestamp(ts).isoformat()


def fetch(box, store, days, say):
    seen, count = {r["gmail_id"] for r in store.all("select gmail_id from mails where result<>'unread'")}, collections.Counter()
    todo = [i for i in reversed(box.ids(f"{alerts.SEARCH} newer_than:{days or FIRST['alerts']}d")) if i not in seen]
    meta = settings.load("statements.json")
    bills = [i for i in box.ids(f"{STATEMENTS} newer_than:{max(days, 35) if days else FIRST['statements']}d") if i not in meta]
    total = len(todo) + len(bills)
    for n, i in enumerate(bills):
        say(f"Reading bank mail, {n + 1} of {total}")
        m = box.get(i)
        issuer, files, bill = mail.sender(m.headers), [], None
        if pdfs.is_statement(issuer, m.subject):
            if ISSUERS[issuer].get("mailed"):
                bill = mailbills.read(issuer, m.subject, m.text)   # its PDF cannot be read yet, so it is not kept
            else:
                for k, data in enumerate(m.pdfs()):
                    files.append(f"{i}-{k}.pdf")
                    settings.save(files[-1], data)   # still locked, just as the bank sent it
            count["bills"] += 1
        meta[i] = dict(issuer=issuer, product=pdfs.product(issuer, m.subject), ts=m.ts, files=files, **(dict(bill=bill) if bill else {}))
        settings.save("statements.json", meta)
    later = []
    for n, i in enumerate(todo):
        say(f"Reading bank mail, {len(bills) + n + 1} of {total}")
        m = box.get(i)
        issuer = mail.sender(m.headers)
        a = alerts.read(issuer, m.text, date(m.ts)) if issuer else "unsigned"
        count["alerts"] += isinstance(a, dict)
        if isinstance(a, dict) and not a["last4"]:
            later.append((i, issuer, a))
        else:
            store.add_alert(i, issuer, a)
    # Alerts name the card in full, so they go first. Then bills, which may show fewer digits, then payments that name no card at all.
    for i, x in sorted(meta.items(), key=lambda kv: -kv[1]["ts"]):   # newest first: a card is named after its newest bill
        if x.get("bill") and x.get("result") not in ("ok", "old"):
            done = store.add_mailed(i, x["issuer"], x["product"], date(x["ts"]), x["bill"])
            x["result"] = "ok" if done else "unread" if time.time() - x["ts"] < 45 * 86400 else "old"
    settings.save("statements.json", meta)
    for i, issuer, a in later:
        store.add_alert(i, issuer, a)
    return count


def unlock(store, guess, say):
    """Read every statement that is not in the database yet. guess: (name, birth date) or None. Only passwords that worked are kept."""
    meta, words = settings.load("statements.json"), settings.read().get("pdf_passwords", [])
    saved = {r["gmail_id"] for r in store.all("select gmail_id from statements where proved=1")}
    todo = [(i, x) for i, x in sorted(meta.items(), key=lambda kv: -kv[1]["ts"]) if x["files"] and i not in saved]
    for n, (i, x) in enumerate(todo):
        stamp = f"{VERSION}:{len(words)}"
        if x.get("tried") == stamp and not (guess and x["result"] == "locked"):
            continue
        say(f"Opening statements, {n + 1} of {len(todo)}")
        path, more = settings.path(x["files"][0]), []
        if guess:
            more = pdfs.candidates(*guess, [r["last4"] for r in store.all("select last4 from cards")])
        try:
            k = pdfs.opens(path, words + more)
            if k is None:
                x["result"] = "locked"
            else:
                if k and k not in words:
                    words.append(k)
                    settings.change(pdf_passwords=words)
                s = statements.read(x["issuer"], path, k)
                store.add_parsed(i, x["product"], s)
                x["result"] = "ok" if s["ok"] else "off"
        except Exception:   # one odd PDF must not stop the rest
            x["result"] = "unread"
        x["tried"] = f"{VERSION}:{len(words)}"
    settings.save("statements.json", meta)
    return collections.Counter(x["result"] for x in meta.values() if x.get("result"))


def run(db, say=lambda t: None, guess=None):
    store, started, was = Store(db), dt.datetime.now(), settings.load("sync.json")
    try:
        say("Connecting to Gmail")
        box = mail.connect()
        try:
            count = fetch(box, store, (started - dt.datetime.fromisoformat(was["ok"])).days + 3 if was.get("ok") else 0, say)
        finally:
            box.close()
        read = unlock(store, guess, say)
        store.confirm()
        settings.save("sync.json", dict(ok=started.isoformat(timespec="seconds"), locked=read["locked"], unread=read["unread"], off=read["off"]))
        return count
    finally:
        store.db.close()
