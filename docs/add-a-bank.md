# Adding a bank

You need a few mails and one statement from that bank. **Work on them on your own computer, and never commit them.** Tests use made-up text only.

1. **`issuers.py`**: add the bank with its name, the domains that sign its mail, and how its UPI ID is made. To find the domain, open a mail in Gmail, choose **Show original**, and look for `dkim=pass header.i=@...`. Set `source="bank"` only if the bank itself published the UPI format, and add the rule to `build_vpa`.
2. **`alerts.py`**: add its sender to `SEARCH`, and one pattern to `RULES` for each kind of alert. Match the exact sentence. A pattern that is too loose could read the wrong amount.
3. **`statements.py`**: write a function that takes the text of the PDF and returns the totals and lines, then add it to `READ`. `check()` proves that the lines add up. Do not weaken it.
4. **`sync.py`**: add the statement sender to `STATEMENTS`, and raise `VERSION` so that unread statements are tried again.
5. **`index.html`**: give the bank three colours in `TINT`, and a `--c` colour next to the others.
6. **Tests**: add a made-up alert to `tests/test_alerts.py` and a made-up statement to `tests/test_statements.py`. Copy the layout and change every name, number, date and amount.

To see the text your bank's PDF gives, run this on your own computer:

```sh
.venv/bin/python -c "import sys; sys.path.insert(0,'carddocket'); import statements; print('\n'.join(statements.pages('statement.pdf', 'its password')))"
```
