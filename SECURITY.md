# Security

Found a way to read someone's data, change a payment or fake a bank mail? Please do not open a public issue. Use **Report a vulnerability** under the repository's **Security** tab.

Things to know:

- There is no login. While CardDocket runs, every program and every user account on your computer can see your cards and change a UPI ID, and so can anyone on your Tailscale network when you run `./start --tailscale`. Check the name in your UPI app before you enter your PIN.
- The Gmail key, statement passwords and UPI IDs are stored unencrypted in `~/.carddocket`, readable only by your user account.
- Never put CardDocket on the open internet or behind a public web address.
