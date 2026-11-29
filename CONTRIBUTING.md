# Contributing to PrintDrop

Thanks for helping! PrintDrop is meant to stay **simple enough for a shop owner to install**, so
please keep changes small and dependency-light.

## Run it locally

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip
PRINTDROP_DRY_RUN=1 .venv/bin/python app.py   # test mode: nothing really prints
```

Open `http://localhost:8080/` (customer page) and `http://localhost:8080/counter` (PIN `1234`).

Environment overrides that are handy for development: `PRINTDROP_DRY_RUN=1`, `PRINTDROP_PORT=8090`,
`PRINTDROP_NO_BROWSER=1`.

## Ideas we'd love help with

- Translations of the customer page (Urdu, Hindi, Arabic, Bengali, Spanish, ...)
- Price calculation (per page, colour and B&W) shown to the customer
- A Windows installer or service, so it starts without a console window
- Paper size and tray selection
- Converting Word and Excel files to PDF so their settings can be applied

## Pull requests

1. Open an issue first for anything big.
2. Test the full flow in dry-run mode: upload, then counter, then print, then the status page.
3. Describe what you changed and how you tested it.
