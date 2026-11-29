# PrintDrop: scan, upload, print

Customers scan a QR code in your shop, pick their files on their phone, and the job
shows up on your counter screen. You check it, take payment, and tap **Print**.
You don't need WhatsApp or email, and you don't have to download anything.

```
Customer phone ──(shop Wi-Fi)──► Your Windows PC (PrintDrop) ──► Printer
   scan QR, upload                 counter screen: Print / Cancel
   gets pickup code "K7QA"
```

- Customers choose copies, B&W or colour, one or both sides, page range, and can add a note.
- Each job gets a 4-letter **pickup code**, and the customer's phone shows its status live.
- You'll hear a beep when a new job arrives (click **Turn on sound** once).
- You can change the settings before printing, preview files, reprint or cancel.
- Customer files are **deleted automatically**: 2 hours after printing, or after 24 hours in any case.
- Only phones on your shop Wi-Fi can reach it. The counter screen needs a PIN.

---

## Setup on the shop PC (Windows), about 15 minutes, done once

**1. Install Python** from https://www.python.org/downloads/.
On the first install screen, tick **"Add python.exe to PATH"**.

**2. Install SumatraPDF** (free) from https://www.sumatrapdfreader.org/download-free-pdf-viewer.
PrintDrop uses it to print PDFs and photos silently with the right copies, colour and sides.
Either install it normally, or download the *portable* `.exe`, rename it to `SumatraPDF.exe`
and put it in the `tools` folder inside PrintDrop.

**3. Copy this `print-drop` folder** to the PC, for example to `C:\PrintDrop`.

**4. Edit `config.ini`** with Notepad:
- `name`: your shop name
- `counter_pin`: your own PIN (not 1234)
- `wifi_name` / `wifi_password`: your shop Wi-Fi, so the poster can show a "join Wi-Fi" QR code

**5. Allow it through the firewall:** right-click `allow-firewall.bat` and choose **Run as administrator**.
In Windows Settings → Network → Wi-Fi/Ethernet → your network, set **Network profile = Private**.

**6. Double-click `start.bat`.** The first run takes a minute to set up. The counter screen opens in
your browser. Log in with your PIN and pick your printer from the dropdown.

**7. Test it first.** `dry_run = yes` is set in `config.ini`, so nothing really prints yet.
Scan the QR from the **QR poster** button with your phone, upload a file, and check that it shows
up on the counter. When that works, change `dry_run = no`, close the black window and run
`start.bat` again.

**8. Print the poster** (counter → **QR poster** → **Print this poster**) and stick it on the counter.

### Keep the QR code working

The QR code contains the PC's address on your Wi-Fi (for example `http://192.168.1.20:8080`).
If the router gives the PC a different address later, the printed QR stops working. To prevent that:
- In your router's admin page, find **DHCP reservation / Static lease / Address binding** and
  reserve the current IP for this PC. This is the easiest fix and you only do it once.
- The PC must be on the **same Wi-Fi/router** as the customers. Many routers' **Guest network**
  blocks phones from reaching other devices ("client isolation"). Put customers on the main
  network, or turn isolation off.

### Start automatically when the PC turns on

Press `Win + R`, type `shell:startup`, press Enter, and drag a **shortcut** of `start.bat` into that folder.

---

## Daily use

1. A customer uploads. You hear a beep and the job appears under **Waiting**.
2. Click a file name to preview it. Change copies, colour, sides or pages if they asked at the counter.
3. Take payment, then click **Print**. The customer's phone changes to "Printed".
4. **Cancel** rejects a job. **Delete files** removes a customer's files straight away.

## Supported files

| Type | How it prints |
|---|---|
| PDF, JPG, PNG | Through SumatraPDF, with your copies, colour, sides and page settings |
| Word, Excel, PowerPoint | Through Microsoft Office (it must be installed), using the printer's default colour and sides |

Tip: ask customers to send PDFs when they can, because they print exactly as they look.

## Troubleshooting

| Problem | Fix |
|---|---|
| Phone can't open the page | Is the phone on the shop Wi-Fi (not mobile data)? Was `allow-firewall.bat` run? Is the network set to Private? Is the guest network isolating phones? |
| QR stopped working | The PC's IP changed. Reserve it in the router, then reprint the poster. |
| Job shows "failed" | Read the message on the card. Check that the printer is on and selected in the dropdown. |
| Colour/sides ignored | SumatraPDF is missing (the counter shows a yellow warning), or the printer driver doesn't support duplex. |
| Forgot the PIN | It's `counter_pin` in `config.ini`. |

Files live in `data\uploads` and are cleaned automatically. Delete the `data` folder to reset everything.
