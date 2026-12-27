# SponsorFlow API

The first feature is a list of prospective sponsors. A shared list helps avoid approaching the same company twice. This version stores data locally and has no login. Use fictional companies only.

## Run on Windows

From the SponsorFlow project root in PowerShell, use Python 3.11 or later. Skip the first command if .venv already exists.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s backend -v
.\.venv\Scripts\python.exe -m uvicorn main:create_app --factory --app-dir backend --reload
```

Open [the interactive API](http://127.0.0.1:8000/docs). Expand **POST /sponsors**, click **Try it out**, and enter the example below.

```json
{"name": "Maple Labs"}
```

Click **Execute**. A successful save returns 201 and a new ID. Open **GET /sponsors**, click **Try it out** and **Execute** to see the list. Try adding the same name again in lowercase. A 409 response means the duplicate check worked.

Press Ctrl+C to stop. Run only the last command to restart.

## How it works

FastAPI receives requests and Pydantic checks the name. SQLite stores the display name and a normalized key so spacing and capitalization do not create duplicate companies. The database stays in this folder and Git ignores it. Tests use a separate temporary database.
