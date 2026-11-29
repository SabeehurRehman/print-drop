# PrintDrop guide: how QR code printing works in your shop

This guide explains how PrintDrop works, how to install it on a Windows print-shop PC, every
setting in `config.ini`, and how to fix common problems.

- [How it works](#how-it-works)
- [What you need](#what-you-need)
- [Install on Windows, step by step](#install-on-windows-step-by-step)
- [Keep the QR code working (router setup)](#keep-the-qr-code-working-router-setup)
- [Daily use at the counter](#daily-use-at-the-counter)
- [Settings reference (config.ini)](#settings-reference-configini)
- [Printing details](#printing-details)
- [Privacy and security](#privacy-and-security)
- [macOS, Linux and Raspberry Pi](#macos-linux-and-raspberry-pi)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)

---

## How it works

PrintDrop turns the PC next to your printer into a small **local print server**. Customers' phones
talk to it over your shop Wi-Fi. Nothing goes through the internet, WhatsApp or email.

```
 Customer's phone                 Shop PC (PrintDrop)                    Printer
┌────────────────┐  shop Wi-Fi  ┌───────────────────────────┐  USB/LAN  ┌─────────┐
│ 1 scan QR      │ ───────────► │ upload page  :8080        │           │         │
│ 2 choose files │   upload     │ 3 checks file, saves job  │           │         │
│ 5 pickup code  │ ◄─────────── │ 4 counter screen (PIN)    │ ────────► │ 6 print │
│   live status  │              │   you click Print         │ SumatraPDF│         │
└────────────────┘              │ 7 auto-deletes files      │           └─────────┘
                                └───────────────────────────┘
```

### 1. The customer scans the QR code

The poster on your counter has up to two QR codes:

- **Join our Wi-Fi** (optional): a standard Wi-Fi QR code. Android and iPhone cameras join the
  network with one tap, with no password typing.
- **Scan to upload**: opens the upload page, for example `http://192.168.1.20:8080`, in the
  phone's browser. That's the PC's address on your network.

### 2. The customer chooses files and settings

The upload page works in any phone browser, with no app to install. The customer picks one or more
files and enters their name (and phone number if they want). They also choose:

| Option | Choices |
|---|---|
| Copies | 1 up to `max_copies` |
| Pages | all, or a range like `1-3,5` |
| Colour | Black & white, or Colour |
| Sides | One side, Both sides (book), Both sides (flip up) |
| Note | free text, e.g. "staple it", "A3", "spiral binding" |

### 3. PrintDrop checks and saves the job

The server checks each file before accepting it:

- **Allowed type:** PDF, JPG, PNG, DOC/DOCX, XLS/XLSX, PPT/PPTX.
- **Real file:** the first bytes must match the type (its "magic number"), so a virus renamed to
  `.pdf` is refused.
- **Limits:** total size (`max_upload_mb`), number of files, and uploads per phone per 10 minutes.

Accepted files go to `data/uploads/` with random names. The job goes into a small SQLite database
(`data/printdrop.db`), and PDF page counts are read automatically.

### 4. The job appears on your counter screen

The counter screen (`/counter`, PIN-protected) checks for new jobs every 3 seconds. A new job:

- appears under **Waiting**, oldest first, with a highlight and a **beep** (click *Turn on sound* once),
- shows the pickup code, name, phone, files, page count, note and the customer's settings,
- shows the waiting count in the browser tab title, e.g. `(2) Counter`.

Click a file name to preview it. You can change copies, colour, sides or pages, for example if
the customer changes their mind at the counter.

### 5. The customer sees their pickup code

After uploading, the customer's phone shows a big **4-letter pickup code** (letters chosen so they
can't be confused, with no `0/O` or `1/I`). The page updates by itself:
*waiting → printing → printed*, or *cancelled*.

### 6. You click Print

Clicking **Print** sends every file in the job to the printer chosen in the dropdown (or the Windows
default printer):

- **PDF, JPG, PNG** print silently through **SumatraPDF** with the exact copies, colour, sides and
  pages, scaled to fit the paper.
- **Word, Excel, PowerPoint** print through Microsoft Office, using the printer's default colour and sides.

Jobs print one at a time, in order. If something fails, the card shows the error and a **Try again** button.

### 7. Files are deleted automatically

A background clean-up runs every 10 minutes:

- files of **printed or cancelled** jobs are deleted after `delete_printed_after_hours` (default 2),
- **all** files are deleted after `delete_all_after_hours` (default 24), even if they were never printed,
- job records (names and codes, without files) are removed after 7 days.

You can also click **Delete files** on any job to remove them straight away.

---

## What you need

- A **Windows 10 or 11 PC** with your printer installed (USB or network)
- **Wi-Fi** in the shop that customers can join, on the same router as the PC
- [Python 3.10 or newer](https://www.python.org/downloads/) (free)
- [SumatraPDF](https://www.sumatrapdfreader.org/download-free-pdf-viewer) (free), for silent PDF and photo printing
- Microsoft Office, only if you want to print Word, Excel or PowerPoint files

## Install on Windows, step by step

**1. Install Python.** Download it from python.org and run the installer.
On the first screen, tick **"Add python.exe to PATH"**, then click *Install Now*.

**2. Install SumatraPDF.** Install it normally, *or* download the portable `.exe`, rename it to
`SumatraPDF.exe` and put it in PrintDrop's `tools` folder.

**3. Get PrintDrop.** [Download the ZIP](https://github.com/SabeehurRehman/print-drop/archive/refs/heads/main.zip)
and unzip it somewhere permanent, for example `C:\PrintDrop`.

**4. Edit `config.ini`** (right-click → *Open with* → Notepad):

```ini
[shop]
name = Corner Copy & Print
counter_pin = 2468
wifi_name = CornerPrint-Customers
wifi_password = your-wifi-password
```

**5. Open the firewall.** Right-click `allow-firewall.bat` and choose **Run as administrator**. Then, in
*Windows Settings → Network & internet → Wi-Fi (or Ethernet) → your network*, set
**Network profile type = Private**.

**6. Start it.** Double-click `start.bat`. The first run installs what it needs (about a minute). A
black window stays open. That's PrintDrop running, so don't close it. The counter screen opens in
your browser. Log in with your PIN and pick your printer from the dropdown.

**7. Test safely.** PrintDrop starts in **test mode** (`dry_run = yes`), so nothing really prints.
Click **QR poster**, scan it with your phone, upload a file, and check that it shows up on the counter.
Click **Print** and check that the card changes to "printed".

**8. Go live.** In `config.ini` set `dry_run = no`, close the black window and run `start.bat`
again. Do a real test print.

**9. Print the poster.** On the counter screen click **QR poster** → **Print this poster**, and put
it where customers can see it.

**10. Start automatically (optional).** Press `Win + R`, type `shell:startup`, press Enter, and
put a **shortcut** to `start.bat` in that folder.

## Keep the QR code working (router setup)

The upload QR code contains the PC's local IP address. Two router settings matter:

1. **Reserve the PC's IP address.** Log in to your router (often `192.168.1.1` or `192.168.0.1`).
   Find **DHCP reservation**, **Static lease** or **Address binding**, and reserve the PC's current
   address. Without this, the router may give the PC a new address after a restart, and the
   printed QR code will stop working.
2. **Turn off client isolation.** Many **guest networks** block phones from reaching other
   devices. Customers must be on a network where they can reach the PC. Either use the main
   network, or turn off *AP isolation* or *client isolation* for the guest network.

To check: on a customer's phone on the shop Wi-Fi, open the address printed under the QR code.

## Daily use at the counter

| You want to... | Do this |
|---|---|
| See what to print | Look under **Waiting**. The oldest job is first. |
| Check a file | Click its name to open a preview. |
| Change settings | Edit copies, B&W or colour, sides, or pages on the card before printing. |
| Print | Take payment, then click **Print (N pg)**. |
| Refuse a job | Click **Cancel**. The customer's phone shows "cancelled". |
| Reprint | Click **Print again** on a job under *Done today*. |
| Remove private files now | Click **Delete files**. |
| Switch printer | Use the printer dropdown at the top. It's remembered. |

## Settings reference (config.ini)

| Section | Setting | Default | Meaning |
|---|---|---|---|
| `[shop]` | `name` | My Print Shop | Shown on the upload page and poster |
| | `port` | 8080 | Network port. Change `allow-firewall.bat` too if you change this. |
| | `counter_pin` | 1234 | PIN for the counter screen. **Change it.** |
| | `wifi_name` / `wifi_password` | empty | Adds a "join Wi-Fi" QR code to the poster |
| | `public_url` | empty | Override the address in the QR code (e.g. a fixed hostname) |
| `[limits]` | `max_upload_mb` | 50 | Maximum total upload size |
| | `max_files_per_job` | 10 | Files per upload |
| | `max_copies` | 50 | Highest copies number allowed |
| | `uploads_per_10_min` | 15 | Uploads allowed per phone every 10 minutes |
| `[privacy]` | `delete_printed_after_hours` | 2 | Delete files this long after printing or cancelling |
| | `delete_all_after_hours` | 24 | Delete every file after this long, printed or not |
| `[printing]` | `dry_run` | yes | `yes` = test mode, nothing prints |
| | `sumatra_path` | empty | Full path to `SumatraPDF.exe`, if it isn't found automatically |
| | `open_counter_on_start` | yes | Open the counter screen when PrintDrop starts |

Restart `start.bat` after changing settings.

## Printing details

- **SumatraPDF command used:** `SumatraPDF.exe -print-to "<printer>" -print-settings "<pages>,<N>x,<color|monochrome>,<simplex|duplexlong|duplexshort>,fit" -silent`
- **Colour and duplex** only work if your printer driver supports them. A B&W-only printer ignores *Colour*.
- **"Both sides (book)"** flips on the long edge, as for normal documents. **"Both sides (flip up)"**
  flips on the short edge, as for calendars and landscape pages.
- **Office files** use Windows' own print command, so they always print with the printer's default settings.
  Ask customers for PDFs when exact settings matter.
- On macOS and Linux, PrintDrop uses CUPS `lp` with the matching options.

## Privacy and security

- Customer files never leave the shop. There's no cloud, no WhatsApp and no email.
- Only devices on your network can reach the upload page.
- The counter screen needs your PIN. After 5 wrong tries, logins are blocked for 5 minutes.
- Files are checked by their content, not only by name, and stored under random names.
- Files are deleted automatically (see [step 7](#7-files-are-deleted-automatically)).
- **Don't** expose PrintDrop directly to the internet with port forwarding.

## macOS, Linux and Raspberry Pi

PrintDrop also runs anywhere Python and CUPS run:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

Printers come from `lpstat`, and printing uses `lp`. Add your printer in system settings (or the
CUPS web page at `http://localhost:631`) first.

## Troubleshooting

| Problem | Fix |
|---|---|
| The phone can't open the upload page | Make sure the phone is on the shop Wi-Fi, not mobile data. Run `allow-firewall.bat` as admin. Set the network to **Private**. Turn off guest-network client isolation. |
| The QR code stopped working | The PC's IP changed. Add a DHCP reservation, then reprint the poster. |
| "Python is not installed" | Reinstall Python and tick **Add python.exe to PATH**. |
| A job shows **failed** | Read the message on the card. Check that the printer is on, has paper, and is selected in the dropdown. |
| A yellow "SumatraPDF was not found" warning | Install SumatraPDF, or put `SumatraPDF.exe` in the `tools` folder. |
| Colour or both-sides is ignored | The printer or driver doesn't support it, or SumatraPDF is missing. |
| Word files don't print | Microsoft Office must be installed on the PC. |
| Forgot the PIN | It's `counter_pin` in `config.ini`. |
| Start fresh | Close PrintDrop and delete the `data` folder. |

## FAQ

**Is PrintDrop free?** Yes. It's open source under the MIT license.

**Do customers need an app?** No. It works in the phone's normal browser.

**Does it work without internet?** Yes. It only needs internet once, for installation.

**Can several PCs or printers be used?** One PrintDrop runs per PC. You can switch between that PC's printers from the dropdown.

**Can I charge per page automatically?** Not yet. Payment is taken at the counter. Contributions are welcome!

---

Found a problem or have an idea? [Open an issue](https://github.com/SabeehurRehman/print-drop/issues) on GitHub.
