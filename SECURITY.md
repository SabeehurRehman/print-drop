# Security policy

PrintDrop handles customers' private documents, so security reports are taken seriously.

**Please don't open a public issue for security problems.** Report them privately through
GitHub's [private vulnerability reporting](https://github.com/SabeehurRehman/print-drop/security/advisories/new).

## Design notes

- Built for a **trusted local network** (shop Wi-Fi). Don't expose it directly to the internet.
  If you need remote access, put it behind an authenticating tunnel or reverse proxy.
- The counter screen is protected by a PIN, and login attempts are rate-limited. Change the default PIN.
- Uploads are limited by extension, by file signature (magic bytes), by size and by upload rate.
- Customer files are deleted automatically (by default 2 hours after printing, and always after 24 hours).
