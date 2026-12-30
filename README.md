# SponsorFlow

I built SponsorFlow while preparing for my role as Director of Sponsorships at the uOttawa MedTech Society. I wanted one place to check who needs a follow-up, what we discussed and how much funding companies have committed.

**Python · FastAPI · SQLite · JavaScript · HTML · CSS**

**[Live Demo](https://sponsorflow-sigma.vercel.app/)**

## Try the dashboard

The demo uses fictional sponsors. Select **Due today**, open **Alder Health** and change its status to **Confirmed**. The committed amount increases by $1,200 CAD. Select **Reset demo** to restore the examples.

No installation or account is required. Changes stay in your browser.

![SponsorFlow dashboard showing sponsor counts, funding progress and sponsorship statuses](SponsorFlow_README_and_Screenshots%20%281%29/docs/screenshots/dashboard.webp)

## How it works

- Search for a company, contact or email and filter the results by status and follow-up date.
- Add sponsor details, contact information, notes and proposed sponsorship amounts.
- Edit a record without replacing its other fields. FastAPI validates dates and rejects duplicate company names.
- Compare confirmed commitments with a funding goal. SQLite stores CAD amounts in cents. Proposed amounts stay out of the total until confirmed.
- Export the filtered directory to CSV for Excel.

## Screenshots

### Sponsor directory

View company contacts, sponsorship amounts, outreach statuses and follow-up dates.

![Sponsor directory](SponsorFlow_README_and_Screenshots%20%281%29/docs/screenshots/sponsor-directory.webp)

### Follow-up filters

Combine status and follow-up filters to find overdue, due today, upcoming or unscheduled contacts.

![Status and follow-up filters](SponsorFlow_README_and_Screenshots%20%281%29/docs/screenshots/follow-up-filters.webp)

### Add or edit a sponsor

Update contact details, sponsorship status, dates, amounts and notes.

<img src="SponsorFlow_README_and_Screenshots%20%281%29/docs/screenshots/sponsor-form.webp" alt="Sponsor details form" width="480">

## Run the browser demo locally

Use Node.js 20 or later from the project root.

```sh
node demo/build.mjs
```

Open `demo/public/index.html` in a browser. This standalone version uses browser storage and works without the Python server. Use fictional data only.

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
