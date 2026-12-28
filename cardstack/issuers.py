"""Banks: how to build the UPI ID that pays a card bill, and who sends its statement mail."""
import re

# mails: the bank mails you when a payment reaches the card (HDFC and Axis do not).
# source: "bank" = published by the bank, "reported" = third parties only, so the app asks for a Rs 1 payment first.
ISSUERS = {
    "axis": dict(name="Axis Bank", needs="mobile", source="bank",
                 domains=["axisbank.com", "axis.bank.in", "axisbankmail.bank.in"]),
    "icici": dict(name="ICICI Bank", needs="mobile", source="bank", mails=True,
                  domains=["icicibank.com", "icici.bank.in"]),
    "idfc": dict(name="IDFC FIRST", needs="number", source="bank", mails=True,
                 domains=["idfcfirstbank.com", "idfcfirst.bank.in"]),
    "hdfc": dict(name="HDFC Bank", needs="number", source="reported",
                 domains=["hdfcbank.net", "hdfcbank.com", "hdfcbank.bank.in", "hdfc.bank.in"]),
}
VPA = re.compile(r"[A-Za-z0-9._-]{2,100}@[A-Za-z][A-Za-z0-9.-]{1,40}")


def luhn(n):
    t = 0
    for i, c in enumerate(reversed(n)):
        d = int(c) * (2 if i % 2 else 1)
        t += d - 9 if d > 9 else d
    return t % 10 == 0


def build_vpa(issuer, last4, mobile="", number="", vpa=""):
    """Return the UPI ID, or raise ValueError with a message for the user."""
    if issuer not in ISSUERS:
        raise ValueError("Unknown bank")
    if not re.fullmatch(r"[0-9]{4}", last4):
        raise ValueError("Last 4 digits must be 4 numbers")
    if vpa:
        if not VPA.fullmatch(vpa):
            raise ValueError("That UPI ID does not look right")
        return vpa
    need = ISSUERS[issuer]["needs"]
    if need == "mobile":
        if not re.fullmatch(r"[6-9][0-9]{9}", mobile):
            raise ValueError("Mobile must be the 10 digits registered with the card")
        return (f"cc.91{mobile}{last4}@axisbank" if issuer == "axis" else f"ccpay.{mobile}{last4}@icici")
    number = re.sub(r"[ -]", "", number)
    if not re.fullmatch(r"[0-9]{16}" if issuer == "idfc" else r"[0-9]{14}|[0-9]{16}", number) or not luhn(number):   # Diners cards have 14
        raise ValueError("Card number is not valid; check for a typo")
    if number[-4:] != last4:
        raise ValueError("Card number does not end in those last 4 digits")
    return f"{number}.cc@idfcbank" if issuer == "idfc" else f"cc.{number}@hdfcbank"


def mask(vpa):
    user, _, handle = vpa.partition("@")
    return re.sub(r"[0-9](?=[0-9]{4})", "•", user) + "@" + handle
