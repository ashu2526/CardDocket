"""Banks that print the bill in the statement mail itself -> total, minimum and due date. Exact layouts only, as in alerts.py.

read(issuer, subject, text) -> dict(end, total, minimum, due)
end: the last digits the mail shows. SBI shows 2, slice and HSBC none. total is None if the mail has no amount in a layout we know.
"""
import re
from alerts import day, paise

A = r"[0-9][0-9,]*(?:\.[0-9]{1,2})?|\.[0-9]{2}"
LAYOUTS = {issuer: re.compile(p) for issuer, p in {
    "sbi": rf"statement of your SBI Credit Card ending with (?:XXXX )*XX(?P<end>\d\d)\. .*?Total amount due \([^)]{{0,3}}\) (?P<total>{A}) Minimum amount due \([^)]{{0,3}}\) (?P<low>{A}) Payment due date (?P<due>\d\d-\w{{3}}-\d{{4}})\b",
    "bob": rf"your BOBCARD ending in (?P<end>\d{{4}}) for \w+ \d{{4}} is attached to this mail\. TOTAL AMOUNT DUE ₹ ?(?P<total>{A}) ?(?P<sign>DR|CR) MINIMUM AMOUNT DUE ₹ ?(?P<low>{A}) PAYMENT DUE DATE (?P<due>\d\d-\d\d-\d{{4}})\b",
    "slice": rf"Your slice credit card statement for \w+ \d{{4}} is ready! .*?Total amount due: ₹ ?(?P<total>{A})\W+Minimum due: ₹ ?(?P<low>{A})\W+Due date: (?P<due>\d\d? \w{{3}} ['’]\d\d)\b",
}.items()}


def read(issuer, subject, text):
    m = LAYOUTS[issuer].search(text) if issuer in LAYOUTS else None
    due = day(re.sub("['’]", "", m["due"])) if m else None
    end = re.search(r"\bending in (\d{4})\b", subject)
    if not due:
        return dict(end=end[1] if end else "", total=None, minimum=None, due=None)
    g = m.groupdict()
    return dict(end=g.get("end") or "", total=paise(g["total"]) * (-1 if g.get("sign") == "CR" else 1), minimum=paise(g["low"]), due=due)
