# Trackr — self-hosted personal tracker

A responsive, installable-style web app for the PED / peptide / supplement / PCT tracker. It is designed to run on your Pop!_OS desktop and be reachable from Android, iPad and Omarchy.

## Important public-access choice

This build implements **public read-only viewing**: product names, statuses, doses, frequencies, notes and any inventory details entered are visible to anyone who can reach the public site. Only editing is password-protected. Do not publish information you would not want strangers to see. Public information can be copied, indexed or archived.

The app does not embed the admin password in its source. On first launch, visit `/setup` and create a strong password of at least 12 characters. The password is stored as a one-way hash in the SQLite database.

## Run locally on Pop!_OS

1. Install Python 3 and create a virtual environment:
   ```bash
   sudo apt update
   sudo apt install -y python3 python3-venv
   cd trackr
   python3 -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Set a stable secret key and start the app:
   ```bash
   export TRACKR_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
   flask --app app run --host 127.0.0.1 --port 8080
   ```
3. On the host, open `http://127.0.0.1:8080/setup` and create your admin password.
4. Test public viewing at `http://127.0.0.1:8080/` and editing after signing in.

The SQLite database is created in `data/trackr.sqlite3`. Back it up regularly.

## Docker option

From this folder:
```bash
docker compose up -d --build
```
Then open `http://127.0.0.1:8080/setup` on the Pop!_OS machine.

## Make it reachable by anyone on the internet

Do not expose Flask's development server directly to the internet and do not forward port 8080 from your router. Use a domain and a reputable HTTPS reverse tunnel such as Cloudflare Tunnel, configured to forward your hostname to `http://localhost:8080`. The tunnel should terminate HTTPS and only expose this one app. Use a strong, unique admin password. Keep Pop!_OS, Docker and the app updated.

The Docker compose file binds the app to `127.0.0.1` so it is not directly exposed on your LAN or internet. Configure the tunnel on the same host to reach localhost port 8080.

## Use on devices

- Android: open the HTTPS site in Chrome and choose **Add to Home screen** / **Install app** if offered.
- iPad: open in Safari, tap Share, then **Add to Home Screen**.
- Omarchy: open the HTTPS address in Firefox or Chromium. You can create a desktop launcher if desired.

All devices connect to the same live database on the Pop!_OS host. The host must be powered on and connected for remote access.

## Features

- Dashboard counts, category cards, upcoming planned dates and low-stock flags.
- Preloaded products supplied for PEDs, peptides, supplements and PCT / ancillaries.
- Add/edit/delete after admin login.
- Optional inventory fields per product.
- Standalone calculator for reconstituted vials and premixed liquids, with mg/mcg conversion and U-100/U-40 arithmetic.
- No administration history.

## Limitations / notes

- The calculator performs arithmetic only; it does not recommend or validate doses, product identity, sterility, compatibility or injection technique.
- Inventory is manually maintained; there is no administration log and no automatic stock deduction.
- The app is not a medical record system and has not undergone a formal security audit. Public deployment should be treated carefully.
- A first-run setup route is available only until an admin password is created.
