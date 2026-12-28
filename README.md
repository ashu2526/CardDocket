<p align="center"><img src="docs/img/banner.svg" alt="Cardstack" width="100%"></p>

**All your credit cards in one place, on your own computer.** Cardstack reads the bills and spends your banks already mail you, shows them properly, and helps you pay each bill from your own UPI app. Nobody else gets your mailbox, and there is no account to make.

<p align="center">
  <img src="docs/img/home.png" alt="A card with its bill, due date and pay button" width="32%">
  <img src="docs/img/card.png" alt="Inside one card: groups, new spends and the bill" width="32%">
  <img src="docs/img/pay.png" alt="Choosing the full amount or another amount" width="32%">
</p>
<p align="center"><sub>Every card, name and amount in these pictures is made up.</sub></p>

## Try it in one minute

Look around with made-up cards first. Nothing gets connected.

```sh
git clone https://github.com/kartikpuri95/cardstack.git
cd cardstack
./start demo
```

It runs on macOS and Linux. On Windows, use [WSL](https://learn.microsoft.com/windows/wsl/install). You need Python 3.10 or newer, or [uv](https://docs.astral.sh/uv/getting-started/installation/), which brings its own. `./start` tells you if something is missing.

## Set it up with your cards

```sh
./start
```

Your browser opens and asks for two things:

1. **Your Gmail.** The quick way is a Google *app password*: turn on [2-Step Verification](https://myaccount.google.com/signinoptions/twosv), create a password at [Google app passwords](https://myaccount.google.com/apppasswords), and paste its 16 letters. If you prefer a permission that can only read, use [Google sign-in](docs/gmail.md) instead. It takes about ten minutes.
2. **Your name and birth date.** Banks lock each statement PDF with these. Cardstack uses them to find the right passwords and does not save your birth date.

The first read covers about a year of statements and can take a few minutes. After that, Cardstack looks for new mail every 15 minutes while it is running.

To have it start by itself when you log in:

```sh
./start install      # and ./start uninstall to undo
```

## Which banks work

| Bank | Bills and statements | Spends from mail alerts | Bank mails you when a payment arrives | How the UPI ID is made | UPI ID checked with a real payment |
|---|:-:|:-:|:-:|---|---|
| ICICI | yes | yes | yes | your mobile number and last 4 digits | yes |
| IDFC FIRST | yes | yes | yes | full card number | yes |
| Axis | yes | no | no | your mobile number and last 4 digits | not yet, it follows [Axis's own page](https://www.axis.bank.in/blogs/credit-card/how-to-pay-your-loan-emi-and-credit-card-dues-using-upi) |
| HDFC | yes | yes | no | full card number | **not yet, and HDFC has not published it** |

The readers were written against real statements from a handful of cards. Yours may look different. Every bill is checked: the lines must add up to the total the bank printed, and Cardstack tells you when they do not. If a statement is not read, [open an issue](https://github.com/kartikpuri95/cardstack/issues) without attaching the statement. [Adding a bank](docs/add-a-bank.md) takes one pattern for its mails and one for its PDF.

## Paying a bill

Cardstack never moves money. It fills in a UPI payment, and you approve it in your own UPI app.

1. Press **Pay this bill** and choose the full amount or another amount.
2. The first time, type your mobile number or the card number. Your bank uses it as the card's UPI ID.
3. On a laptop, scan the QR code with any UPI app. On a phone, the UPI app opens by itself.
4. **Check the name your UPI app shows**, then enter your PIN there.

> [!IMPORTANT]
> Pay ₹1 to each card first, using **Other amount**, and look for it in your bank's app. Pay the full bill only after it arrives. If the UPI app shows a name you do not expect, stop.

ICICI and IDFC FIRST mail you when a payment lands, and Cardstack marks it as confirmed. HDFC and Axis send no such mail, so you tell Cardstack yourself. Bills paid in CRED are picked up from its receipts.

## On your phone

Cardstack only listens on your own computer. To open it on your phone too, put both on [Tailscale](https://tailscale.com), a free private network, and run:

```sh
./start --tailscale
```

It prints the address to open. There is no login page, so everyone on your Tailscale network can see your cards. Do not use this on a shared one, and never put Cardstack on the open internet.

## What happens to your data

- Everything stays in one folder, `~/.cardstack`, that only your user account can read. There is no server of ours, no analytics and no account.
- Cardstack connects to Google to read mail, and to nothing else.
- It searches only for card mail from these banks and for CRED payment receipts. It opens your mailbox in read-only mode and never sends, changes or deletes mail.
- A mail counts only when Google confirms that the bank's own domain signed it, so a forged mail cannot add a spend or a payment.
- **An app password can open your whole mailbox.** It is stored unencrypted in that folder, along with your statement passwords and UPI IDs. Use a computer with disk encryption on. You can [delete the app password](https://myaccount.google.com/apppasswords) at any time.

To remove everything, run `./start uninstall`, delete `~/.cardstack` and this folder, and delete the app password at Google.

## When something does not work

| You see | Try this |
|---|---|
| "Gmail did not accept that address and app password" | Make a new app password and paste all 16 letters. A normal Google password never works here. |
| No app passwords page | Turn on 2-Step Verification first. Work and school accounts, and accounts with Advanced Protection, often do not have it. Use [Google sign-in](docs/gmail.md). |
| "No card mail found" | Use the address your bank writes to. Mail forwarded from another account usually works. Mail in Spam or Trash does not. |
| "1 statement is locked" | Tap it and type the password that opens that PDF. Some banks use the last 4 digits of the card. |
| A bill you already paid still shows as due | Open the card and press **Already paid**. |
| An old card that was replaced | **Edit card**, then **Remove card**. Its history is kept. |
| The UPI app refuses to open from the page | Use **Copy UPI ID**, then **Pay to UPI ID** in your UPI app. |
| Your phone cannot open the Tailscale address | Check that Tailscale is on, on both devices. On a Mac with the firewall on, allow Cardstack's Python under **System Settings > Network > Firewall > Options**. `./start --tailscale` prints which file to add. |
| "Something is already running on port 4840" | It may be Cardstack itself: open http://localhost:4840. To use another port: `CARDSTACK_PORT=4850 ./start` |

## For developers

```sh
./start test
```

The tests run the whole setup against a pretend Gmail with made-up mails and locked PDFs. The app is plain Python, SQLite and one HTML file. See [how it works](docs/how-it-works.md) and [CONTRIBUTING.md](CONTRIBUTING.md). The landing page is in `site/`; run `.venv/bin/python site/build.py` after changing the app, so its demo stays the same as the app.

## Please note

Cardstack is a personal project. It is not connected with CRED, any bank, Google or any UPI app, and their names belong to them. It comes without any warranty: check amounts and due dates against your bank before you rely on them, and you are responsible for the payments you make. [MIT licence](LICENSE).
