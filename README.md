# SponsorFlow

I built SponsorFlow while preparing for my role as Director of Sponsorships at the uOttawa MedTech Society. I wanted one place to check who needs a follow-up, what we discussed and how much funding companies have committed.

**Python · FastAPI · SQLite · JavaScript · HTML · CSS**

## Try the dashboard

The demo uses fictional sponsors. Select **Due today**, open **Alder Health** and change its status to **Confirmed**. The committed amount increases by $1,200 CAD. Select **Reset demo** to restore the examples.

To run the demo locally, use Node.js 20 or later from the project root.

```sh
node demo/build.mjs
```

Open `demo/public/index.html` in a browser. This standalone version uses browser storage and works without the Python server. Use fictional data only.

## How it works

- Search for a company, contact or email and filter the results by status and follow-up date.
- Edit a record without replacing its other fields. FastAPI validates dates and rejects duplicate company names.
- Compare confirmed commitments with a funding goal. SQLite stores CAD amounts in cents. Proposed amounts stay out of the total until confirmed.
- Export the filtered directory to CSV for Excel.

## Run the full application

The full application uses FastAPI and a local SQLite database. From the project root in Windows PowerShell with Python 3.11 or later, run

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s backend -v
.\.venv\Scripts\python.exe -m uvicorn main:create_app --factory --app-dir backend --reload
```

Open the [dashboard](http://127.0.0.1:8000/) or [interactive API documentation](http://127.0.0.1:8000/docs). See the [backend guide](backend/README.md) for API examples.

The local API has no sign-in. Keep it on localhost and keep the database and CSV exports out of Git. For a public demo, serve only the generated `demo/public` directory.

**[Live Demo](YOUR-VERCEL-URL)**

Try the interactive demo using fictional sponsor data.
No installation or account is required.

https://sponsorflow-sigma.vercel.app/

## Screenshots

<img width="1917" height="1078" alt="Screenshot 2026-12-28 130315" src="https://github.com/user-attachments/assets/1720166f-023a-4e5e-a234-9589227ba056" />

<img width="1950" height="1130" alt="Screenshot 2026-12-28 133238" src="https://github.com/user-attachments/assets/d741238f-cb3f-49a5-a8a5-dda4f1a14cb9" />


