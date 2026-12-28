# Security

Found a way to read someone's data, change a payment or fake a bank mail? Please do not open a public issue. Use **Report a vulnerability** under the repository's **Security** tab.

Things to know:

- There is no login. Anyone who can use your computer account, or who is on your Tailscale network when you run `./start --tailscale`, can see your cards.
- The Gmail key, statement passwords and UPI IDs are stored unencrypted in `~/.carddocket`, readable only by your user account.
- Never put CardDocket on the open internet or behind a public web address.
