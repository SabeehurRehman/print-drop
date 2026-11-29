# PrintDrop: free QR code printing for print shops

**Customers scan a QR code, upload their files from their phone, and you print them with one click. You don't need WhatsApp or email, and you don't download anything.**

PrintDrop is a free, open-source **self-service print system** for photocopy shops, print shops,
cyber cafés, stationery stores, school and office print counters. It runs on the Windows PC that's
already connected to your printer and works over your shop Wi-Fi. You don't need a cloud account, a
subscription or an app.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Platform: Windows](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-blue)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

**[Website](https://sabeehurrehman.github.io/print-drop/)** ·
**[How it works (full guide)](docs/guide.md)** ·
**[Download](https://github.com/SabeehurRehman/print-drop/archive/refs/heads/main.zip)**

<p align="center">
  <img src="docs/screenshots/customer-upload.jpg" alt="Customer uploads files to print from a phone after scanning the shop QR code" width="240">
  &nbsp;
  <img src="docs/screenshots/pickup-code.jpg" alt="Customer gets a pickup code and live print status on the phone" width="240">
</p>
<p align="center">
  <img src="docs/screenshots/counter-screen.jpg" alt="Print shop counter screen showing the print queue with Print and Cancel buttons" width="720">
</p>

---

## Why PrintDrop?

Most print shops still work like this: the customer sends files on WhatsApp or email, the shop
opens the chat, downloads each file, opens it and presses print. That's slow, your personal
WhatsApp fills up with strangers' documents, and private files (CVs, ID cards, bank papers) stay
on your phone forever.

With PrintDrop it works like this:

1. **The customer scans the QR code** on your counter.
2. **They pick their files** and choose copies, black & white or colour, one or both sides, and a page range.
3. **They get a 4-letter pickup code.** The job pops up on your screen with a beep.
4. **You take payment and click Print.** The customer's phone changes to "Printed".
5. **The files are deleted automatically** after printing.

## Features

- **QR code upload page** that works on any phone browser (Android and iPhone) with no app to install
- **Counter screen** with a live print queue, file preview, sound alert and editable print settings
- **Approve before printing**, so nothing prints until you've checked it and been paid
- **Print settings:** copies, colour or B&W, single or double-sided (duplex), page ranges
- **Pickup codes and live status** on the customer's phone
- **Supported files:** PDF, JPG, PNG, Word (DOC/DOCX), Excel (XLS/XLSX), PowerPoint (PPT/PPTX)
- **Printable QR poster** with an optional "join our Wi-Fi" QR code
- **Privacy by default:** files are deleted automatically, only devices on your Wi-Fi can reach it, and the counter is PIN-protected
- **Safe uploads:** checks file types (renamed `.exe` files are refused), limits sizes, rate-limits uploads
- **Silent printing on Windows** through [SumatraPDF](https://www.sumatrapdfreader.org/), with no print dialogs
- **Works offline** on your local network. No cloud, no monthly fee, no customer data leaves the shop
- Also runs on **macOS and Linux** (CUPS), including a Raspberry Pi

## Quick start (Windows)

1. Install [Python 3](https://www.python.org/downloads/) and tick **"Add python.exe to PATH"**.
2. Install [SumatraPDF](https://www.sumatrapdfreader.org/download-free-pdf-viewer), which PrintDrop uses for silent PDF and photo printing.
3. [Download PrintDrop](https://github.com/SabeehurRehman/print-drop/archive/refs/heads/main.zip) and unzip it, for example to `C:\PrintDrop`.
4. Edit `config.ini`: set your shop name, a new **counter PIN**, and your Wi-Fi name and password.
5. Right-click `allow-firewall.bat` and choose **Run as administrator**.
6. Double-click **`start.bat`**. The counter screen opens in your browser.
7. Test with your phone, then set `dry_run = no` in `config.ini` and restart.
8. Click **QR poster**, print it and put it on your counter.

The full step-by-step setup, router tips, configuration reference and troubleshooting are in
**[the guide](docs/guide.md)**.

> **Important:** reserve the PC's IP address in your router (DHCP reservation). The printed QR code
> holds that address, and it stops working if the router hands out a new one.

## How it works

```
 Customer's phone                 Shop PC (PrintDrop)                    Printer
┌────────────────┐  shop Wi-Fi  ┌───────────────────────────┐  USB/LAN  ┌─────────┐
│ scan QR        │ ───────────► │ upload page  :8080        │           │         │
│ choose files   │   upload     │ checks file, saves job    │           │         │
│ pickup code    │ ◄─────────── │ counter screen (PIN)      │ ────────► │  prints │
│ live status    │              │ you click Print           │ SumatraPDF│         │
└────────────────┘              │ auto-deletes files later  │           └─────────┘
                                └───────────────────────────┘
```

PrintDrop is a small Python web server ([Flask](https://flask.palletsprojects.com/) and
[Waitress](https://docs.pylonsproject.org/projects/waitress/)) with a SQLite job database. Read
[the guide](docs/guide.md#how-it-works) for the full walkthrough of the upload, approval,
printing and clean-up steps.

## FAQ

**Do customers need to install an app?**
No. They scan the QR code and the upload page opens in their phone's browser.

**Does it need the internet?**
Only once, to install it. After that it runs entirely on your shop network.

**Can someone outside the shop send print jobs?**
Not by default. Only devices connected to your Wi-Fi can reach the upload page, and nothing prints until you approve it.

**Can it print automatically, without me clicking?**
Not at the moment. Approval before printing is on purpose, to stop spam and unpaid prints.

**Which printers work?**
Any printer installed on the Windows PC: inkjet, laser, network or USB, from HP, Canon, Epson, Brother, Ricoh, Konica Minolta and others.

**Is it free?**
Yes. It's MIT-licensed, so you can use, change and share it, including commercially.

## Contributing

Bug reports, translations (Urdu, Hindi, Arabic and others are very welcome) and pull requests are
welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). To report a security problem, see [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © Sabeeh ur Rehman
