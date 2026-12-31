"""Bills printed in the statement mail itself: SBI Card, BOBCARD, slice, and HSBC, whose mail has no amount. All made up."""
import datetime as dt, os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake
import alerts, mail, mailbills, pdfs, server, settings
from store import Store

SBI = "Dear Cardholder Attached herewith is the monthly statement of your SBI Credit Card ending with XXXX XXXX XXXX XX{end}. Please note that your statement is password protected. Total amount due ( ) {total} Minimum amount due ( ) {low} Payment due date {due} Note: We request you"
BOB = "MR. A EXAMPLE, Your latest e-statement for your BOBCARD ending in {end} for March 2026 is attached to this mail. TOTAL AMOUNT DUE ₹{total} MINIMUM AMOUNT DUE ₹{low} PAYMENT DUE DATE {due} MR. A EXAMPLE, आपके BOBCARD"
SLICE = "Hey Asha, Your slice credit card statement for March 2026 is ready! You can find the full statement attached below. Statement snapshot: ● Total amount due: ₹{total} ● Minimum due: ₹{low} ● Due date: {due} Make your payment anytime"
SUBJECT = dict(sbi="Your EXAMPLE SBI Card Monthly Statement -Mar 2026", bob="E-statement for your BOBCARD VISA SAMPLE credit card ending in 2222 – March 2026",
               slice="Your slice credit card statement for March 2026 is ready📄", hsbc="Your HSBC Credit Card statement (HSBC EXAMPLE CREDIT CARD)")
FROM = dict(sbi="Statements@sbicard.com", bob="donotreply@bobcard.co.in", slice="noreply@slice.bank.in", hsbc="creditcardstatement@mail.hsbc.bank.in")
ALERTS = [
    ("sbi", "This is to inform you that, Rs.1,234.50 spent on your SBI Credit Card ending 1177 at EXAMPLESHOP on 05/12/26. Trxn. not done by you?", ("spend", "1177", 123450, "2026-12-05", "EXAMPLESHOP")),
    ("slice", "Hi Asha, ₹45.50 spent on your slice credit card xx3333 via UPI. Transaction date 05-Dec-26 To Example store RRN 000000000001 Best, Team slice", ("spend", "3333", 4550, "2026-12-05", "Example store")),
    ("slice", "Hi Asha, We’ve received your repayment of ₹1,300.5 for the slice credit card. The amount has been", ("payment", "", 130050, "2026-12-09", "Payment received")),
    ("hsbc", "We’re writing to confirm that your HSBC Credit Card xx4444 was used for a transaction of INR 99.00 at EXAMPLE CAFE on 05/12/26. Available limit: INR 1000.00 Amount due: INR 99.00", ("spend", "4444", 9900, "2026-12-05", "EXAMPLE CAFE")),
    ("hsbc", "We're pleased to confirm that your payment of INR 2,000.00 for your HSBC Credit Card ending 4444 was successfully posted to your card account on 05-DEC-2026. Thank you", ("payment", "4444", 200000, "2026-12-05", "Payment received")),
]


class Layouts(unittest.TestCase):
    def test_bills(self):
        r = lambda i, t, **k: tuple(mailbills.read(i, SUBJECT[i], t.format(**k)).values())
        self.assertEqual(r("sbi", SBI, end="77", total="12,345.00", low="600.00", due="14-Mar-2026"), ("77", 1234500, 60000, "2026-03-14"))
        self.assertEqual(r("bob", BOB, end="2222", total="733.25DR", low="200.00", due="17-03-2026"), ("2222", 73325, 20000, "2026-03-17"))
        self.assertEqual(r("bob", BOB, end="2222", total=".00DR", low=".00", due="17-03-2026"), ("2222", 0, 0, "2026-03-17"))
        self.assertEqual(r("bob", BOB, end="2222", total="10.00CR", low=".00", due="17-03-2026"), ("2222", -1000, 0, "2026-03-17"))
        self.assertEqual(r("slice", SLICE, total="2,340", low="150", due="8 Mar '27"), ("", 234000, 15000, "2027-03-08"))
        self.assertEqual(r("slice", SLICE, total="2,340.5", low="150", due="18 Mar ’27"), ("", 234050, 15000, "2027-03-18"))

    def test_never_guesses(self):
        none = lambda i, t: self.assertIsNone(mailbills.read(i, SUBJECT[i], t)["total"], t)
        none("sbi", SBI.format(end="77", total="12,345.00 CR", low="0.00", due="14-Mar-2026"))      # a layout not seen yet
        none("sbi", SBI.format(end="77", total="USD 12", low="0.00", due="14-Mar-2026"))
        none("sbi", SBI.format(end="77", total="12.00", low="0.00", due="31-Feb-2026"))
        none("bob", BOB.format(end="2222", total="733.25", low="200.00", due="17-03-2026"))         # owed or in credit? it does not say
        none("slice", SLICE.format(total="2,340", low="200", due="soon"))
        none("hsbc", "Dear Cardholder, Your monthly statement is attached. Total amount due: 500.00")
        self.assertEqual(mailbills.read("bob", SUBJECT["bob"], "Please find enclosed your e-statement"), dict(end="2222", total=None, minimum=None, due=None))

    def test_alerts(self):
        for issuer, text, want in ALERTS:
            self.assertEqual(tuple(alerts.read(issuer, text, "2026-12-09")[k] for k in ("kind", "last4", "amount", "day", "merchant")), want)
        self.assertIsNone(alerts.read("slice", ALERTS[2][1]))                   # no day at all
        self.assertIsNone(alerts.read("hsbc", ALERTS[0][1]))

    def test_names(self):
        self.assertEqual([pdfs.product(i, s) for i, s in SUBJECT.items()], ["SBI Example", "BOBCARD Sample", None, "HSBC Example"])
        self.assertTrue(all(pdfs.is_statement(i, s) for i, s in SUBJECT.items()))
        for i, s in (("sbi", "Transaction Alert from EXAMPLE SBI Card"), ("slice", "Your slice bank account statement"), ("hsbc", "Statements for Accounts under Customer ID")):
            self.assertFalse(pdfs.is_statement(i, s), s)


class Cards(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.s = Store(self.d.name + "/t.db")
        self.cards = lambda: {c["last4"]: c for c in self.s.state()["cards"]}
        self.pay = lambda i, day, amount=50000, last4="": self.s.add_alert(i, "slice", dict(kind="payment", last4=last4, amount=amount, day=day, merchant="Payment received"))
        self.bill = lambda i, day, issuer="slice", end="", total=50000, product=None: self.s.add_mailed(i, issuer, product, day, dict(end=end, total=total, minimum=100, due="2027-01-05"))

    def tearDown(self):
        self.s.db.close()
        self.d.cleanup()

    def test_a_payment_that_may_be_in_the_total_does_not_count(self):
        self.bill("b", "2026-12-16")
        for i, day in enumerate(("2026-12-14", "2026-12-16")):
            self.pay(f"p{i}", day)
            self.assertEqual(self.cards()["XXXX"]["statement"]["left"], 50000)
        self.pay("p9", "2026-12-22")
        c = self.cards()["XXXX"]
        self.assertEqual((c["statement"]["left"], c["gap"], c["vpa"], c["inside"]), (0, None, "", []))
        with self.assertRaises(ValueError):
            self.s.start(c["id"], 100)                                          # no UPI ID, so nothing to pay from here

    def test_missing_digits_are_learned(self):
        self.bill("a", "2026-12-10", "sbi", "77")
        self.bill("b", "2026-12-16")
        self.assertEqual(set(self.cards()), {"XX77", "XXXX"})
        self.s.add_alert("c", "sbi", dict(kind="spend", last4="1166", amount=100, day="2026-12-22", merchant="X"))     # another SBI card
        self.s.add_alert("d", "sbi", dict(kind="spend", last4="1177", amount=100, day="2026-12-22", merchant="X"))
        self.s.add_alert("e", "slice", dict(kind="spend", last4="3333", amount=100, day="2026-12-22", merchant="X"))
        c = self.cards()
        self.assertEqual({k: (len(v["bills"]), len(v["since"])) for k, v in c.items()}, {"1177": (1, 1), "1166": (0, 1), "3333": (1, 1)})
        with self.assertRaises(ValueError):
            self.s.add_card("sbi", "", "1177")                                  # already here

    def test_two_cards_are_never_mixed(self):
        for l4 in ("1177", "2277"):
            self.s.add_alert(l4, "sbi", dict(kind="spend", last4=l4, amount=100, day="2026-12-01", merchant="X"))
            self.s.add_alert("s" + l4, "slice", dict(kind="spend", last4=l4, amount=100, day="2026-12-01", merchant="X"))
        self.assertFalse(self.bill("b", "2026-12-10", "sbi", "77"))
        self.assertFalse(self.bill("c", "2026-12-10"))
        self.pay("p", "2026-12-12")
        self.assertEqual([(len(c["bills"]), len(c["received"])) for c in self.s.state()["cards"]], [(0, 0)] * 4)
        self.assertEqual(self.s.one("select result from mails where gmail_id='p'")["result"], "unread")                # so it is tried again

    def test_a_replaced_card(self):
        self.assertTrue(self.bill("new", "2026-12-03", "hsbc", total=None, product="HSBC New"))
        self.assertFalse(self.bill("old", "2026-10-05", "hsbc", total=None, product="HSBC Old"))
        c, = self.s.state()["cards"]
        self.assertEqual((c["label"], c["statement"]["day"], c["statement"]["left"]), ("HSBC New", "2026-12-03", None))
        self.s.set_statement(c["id"], 70000, "2026-12-25")                      # typed by hand, and kept when the mail is seen again
        self.bill("new", "2026-12-03", "hsbc", total=None, product="HSBC New")
        self.assertEqual(self.s.state()["cards"][0]["statement"]["left"], 70000)


class WholeWay(unittest.TestCase):
    def test_from_mail_to_cards(self):
        ago = lambda n: fake.TODAY - dt.timedelta(n)
        due = ago(-12)
        pdf = [fake.pdf("x", "locked")]
        bill = lambda i, text, days, **k: fake.mail(FROM[i], SUBJECT[i], text, files=pdf, days=days, **k)
        g = fake.Gmail([
            fake.mail("noreply@slice.bank.in", "Payment received for your slice credit card", "We’ve received your repayment of ₹500 for the slice credit card. The", days=2),
            bill("sbi", SBI.format(end="77", total="12,345.00", low="600.00", due=due.strftime("%d-%b-%Y")), 9),
            bill("bob", BOB.format(end="2222", total="733.25DR", low="200.00", due=due.strftime("%d-%m-%Y")), 9),
            bill("slice", SLICE.format(total="1,500", low="200", due=due.strftime("%d %b '%y")), 9),
            bill("hsbc", "Dear Cardholder, Your monthly statement is attached.", 9, signed="hsbc.com"),
            fake.mail("onlinesbicard@sbicard.com", "Transaction Alert from EXAMPLE SBI Card", f"Rs.99.00 spent on your SBI Credit Card ending 1177 at EXAMPLE on {ago(1):%d/%m/%y}. Trxn."),
            bill("sbi", SBI.format(end="77", total="1.00", low="1.00", due=due.strftime("%d-%b-%Y")), 1, signed="evil.example"),
        ])
        with tempfile.TemporaryDirectory() as d, mock.patch("settings.DATA", d), mock.patch("mail.server", g.connect):
            app = server.App()
            app.post("/api/setup/gmail", dict(user=fake.USER, password=fake.PASSWORD))
            self.assertEqual(app.sync(), dict(added=4, alerts=2))
            for _ in range(2):
                c = {c["label"]: c for c in app.get("/api/state")["cards"]}
                self.assertEqual({k: (v["last4"], v["statement"]["left"], v["statement"]["due"], len(v["since"])) for k, v in c.items()},
                                 {"SBI Example": ("1177", 1234500, due.isoformat(), 1), "BOBCARD Sample": ("2222", 73325, due.isoformat(), 0),
                                  "slice": ("XXXX", 100000, due.isoformat(), 0), "HSBC Example": ("XXXX", None, None, 0)})
                app.sync()                                                      # a second look changes nothing
            self.assertEqual([c["label"] for c in app.get("/api/state")["cards"]][-1], "HSBC Example")   # a bill without an amount comes after the ones with a date
            self.assertEqual((app.status()["unread"], app.status()["locked"]), (0, 0))
            self.assertEqual([f for f in os.listdir(d) if f.endswith(".pdf")], [])   # PDFs it cannot read are not kept
            app.store.db.close()
        g.shutdown()
        g.server_close()


if __name__ == "__main__":
    unittest.main()
