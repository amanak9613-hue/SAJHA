**PostgreSQL + PostGIS** See [POSTGRES.md](POSTGRES.md) for the Docker demo on port 5206 and testing. Keep SQLite on port 5205 for offline use.

# SAJHA · Windows setup and demo guide

After signing in, use the bottom bar for Home, Explore, Saved, Messages and Profile. Rentals and settings are in the header or the mobile menu.

Open **Settings > Appearance** to choose Light or Dark. The choice is saved per browser and site address, persists after logout and reload, and synchronizes across tabs on the same origin. New browsers start in light mode.

## Run the local demo on Windows

Open the SAJHA folder and double-click **Start-SAJHA.cmd**. The launcher runs the offline Python server on port 5205. Keep the terminal open. Once it prints the page address, open [http://127.0.0.1:5205/](http://127.0.0.1:5205/). This uses the compiled app, SQLite and local sessions. Python 3.15.2 worked in testing. No pip or npm install is required for this mode.

To start manually, open PowerShell inside the extracted SAJHA folder.

```powershell
python -u preview.py 5205
```

Stop the server with Ctrl+C in its terminal. If 5205 is occupied, use `python -u preview.py 5207` and open the corresponding URL.

### If Chrome or Edge times out

Run these commands from a second PowerShell window on the same Windows machine that started the server.

```powershell
Test-NetConnection 127.0.0.1 -Port 5205
curl.exe --noproxy "*" -i http://127.0.0.1:5205/
curl.exe --noproxy "*" -s http://127.0.0.1:5205/api/state
```

Expect a successful TCP check, HTTP 200 and JSON containing products. If the server prints an error, read it before reopening the browser. If the server checks itself successfully but the TCP check fails, launch the included script in a normal local Windows terminal. The live in-app browser displayed the demo on port 5205. Leave firewall protection enabled. A phone’s loopback address points to the phone, so these links are for the PC running the server.

## Try a complete rental

Use fictional data and non-sensitive test photos. Open a normal browser window for Aarav and a private window for Meera. Separate windows with the same cookie store share an account.

1. Select **Log in → Aarav**. Find the mirrorless travel camera. Choose today for pickup and return. Accept the rental terms and request the booking. The camera costs ₹450 per day with a separate ₹1,800 refundable deposit.

2. As **Meera**, open Rentals & orders → Incoming and approve. As Aarav, simulate the ₹2,250 total. No real money moves.

3. Meera uploads the before photo and confirms handover. Aarav confirms receipt, then uploads the return photo and requests return. Meera inspects and confirms return. Both can leave reviews and see the event history.

4. For a dispute test, make another booking. Either participant can report a problem after simulated payment. Both can submit evidence. In another session use Admin → Disputes, enter a reason and resume the workflow or issue a full simulated refund. There is no automatic deduction. The demo cannot establish a real identity.

Sample accounts are Aarav, Meera, Kabir, Naina and Admin. On the login screen, expand **Try a sample account** to use the quick-login buttons or the lowercase first name followed by `@sajha.test` with the local-only password `LocalDemo!26`. Do not expose these accounts to the internet.

## Run Flask with an isolated Python environment

The Flask path uses Waitress and PyJWT. The bundled offline path uses a standard-library HTTP server and opaque sessions. Both call the same marketplace service. Installing the following dependencies requires access to PyPI. The integration path has not been run here.

```powershell
python -m venv .venv-sajha
.\.venv-sajha\Scripts\python.exe -m pip install --upgrade pip
.\.venv-sajha\Scripts\python.exe -m pip install -r requirements.txt
```

If a package lacks a compatible Windows wheel for Python 3.15, install a supported Python 3.12 or 3.13 interpreter and use `py -3.12 -m venv .venv-sajha312` or its 3.13 equivalent. Use that environment’s Python executable throughout. No global Flask installation is necessary.

## Configure a dedicated MySQL database

The MySQL 8.0.46 binaries were found under Program Files. Server status and credentials were not verified. The full path works even when mysql.exe is absent from PATH. Check the service name and use an existing administrator account to connect. If the service is stopped, start the correct instance from Windows Services. If no service is configured, complete MySQL Server setup first.

```powershell
Get-Service -Name '*mysql*'
$mysql = 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe'
& $mysql -h 127.0.0.1 -P 3306 -u root -p
```

At the MySQL prompt, use a fresh database and dedicated local account. Replace the password placeholder with a unique random value. If either name is already in use, choose a new name for both the SQL and environment values. Do not reuse another application’s schema.

```sql
CREATE DATABASE sajha_demo CHARACTER SET utf8mb4;
CREATE USER 'sajha_local'@'127.0.0.1' IDENTIFIED BY 'REPLACE_WITH_A_RANDOM_PASSWORD';
GRANT CREATE, SELECT, INSERT, UPDATE, DELETE ON sajha_demo.* TO 'sajha_local'@'127.0.0.1';
EXIT;
```

Run the following in the project folder, in the same PowerShell session. Enter the dedicated password when prompted. A fresh JWT secret invalidates previously issued tokens. For repeated runs, use a stable secret stored outside the project.

```powershell
$env:SAJHA_DEMO = '1'
$env:DB_ENGINE = 'mysql'
$env:DB_HOST = '127.0.0.1'
$env:DB_PORT = '3306'
$env:DB_USER = 'sajha_local'
$env:DB_NAME = 'sajha_demo'
$credential = Get-Credential -UserName 'sajha_local' -Message 'Enter local MySQL password'
$env:DB_PASSWORD = $credential.GetNetworkCredential().Password
$env:JWT_SECRET = & .\.venv-sajha\Scripts\python.exe -c "import secrets;print(secrets.token_urlsafe(48))"
.\.venv-sajha\Scripts\python.exe app.py
```

Visit [http://127.0.0.1:5206/](http://127.0.0.1:5206/) and confirm the footer says MySQL. Flask creates tables and seeds an empty demo database. SQLite data is separate and does not migrate automatically. To test Flask with SQLite, set `$env:DB_ENGINE = "sqlite"` before launching app.py. To end the session, stop the server and close that terminal.

## Rebuild and test

The included dist folder is ready to serve. For source edits, use Node.js and npm from the SAJHA directory. Rebuild before reopening the launcher. The Vite development proxy still points to port 5191. If using npm run dev, change both proxy targets in vite.config.js to match your running backend first.

```powershell
npm.cmd install
npm.cmd run build
python test_sajha.py
```

Nine offline tests passed against a temporary SQLite database. They cover sign-up and reset, HTTP responses and login cookies, listing moderation, messaging and saved items, purchases and exchanges and donations, pricing, simultaneous approvals, photo privacy and returns, and dispute refunds. The automated suite does not exercise MySQL or external delivery. The UI was also checked at simulated desktop and phone widths in the in-app browser. Physical devices were not tested.

## What still needs production work

**Trust and transactions.** All payments, deposits and refunds are simulations. The Razorpay adapter is disconnected. Provider credentials, the optional Razorpay Python SDK, webhook handling, reconciliation and real refund controls remain to be implemented and tested. Do not collect real funds. Demo codes are shown onscreen and cannot create verified badges.

**Services.** The Flask integration supports Cloudinary with `CLOUDINARY_URL` for listing photos. Evidence stays on the local disk. For a separate non-demo deployment, configure SMTP_HOST, SMTP_PORT, MAIL_FROM, SMTP_USER, SMTP_PASSWORD, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN and TWILIO_FROM. External delivery and Cloudinary were not tested. Map links open OpenStreetMap searches. Nearby recommendations use cities and saved categories. Matching uses filters and rules, without distance routing or AI.

**Deployment.** Keep the prototype private. Use a clean MySQL database with no demo accounts, secure secrets, HTTPS, a properly provisioned administrator, backups and access controls before any non-demo pilot. Add rate limits, operational monitoring, retention policies for sensitive photos, service tests and cross-device QA. The offline demo is intended only for local evaluation.
