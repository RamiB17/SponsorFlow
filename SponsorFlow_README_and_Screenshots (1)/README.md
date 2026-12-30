# SponsorFlow

A sponsorship tracker for student organizations to manage contacts, plan follow-ups, and track funding commitments.

I built SponsorFlow while preparing for my role as Director of Sponsorships at the uOttawa MedTech Society. I wanted one place to check who needs a follow-up, what we discussed and how much funding companies have committed.

**Python · FastAPI · SQLite · JavaScript · HTML · CSS**

**[Try the live demo](https://sponsorflow-sigma.vercel.app/)**

The demo opens with fictional sponsors and saves changes in your browser. You can explore it without an account. Use **Reset demo** to restore the sample records.

![SponsorFlow dashboard with sponsor counts, follow-up summaries, confirmed funding, and sponsorship statuses](docs/screenshots/dashboard.webp)

## Features

- **Sponsor records** with a company name, contact person, email, outreach status, dates, sponsorship amount, and notes.
- **Search and filters** for company, contact, or email, combined with sponsorship status and follow-up timing.
- **Follow-up tracking** for overdue, due today, upcoming, and unscheduled contacts.
- **Funding progress** showing confirmed commitments against an editable CAD goal.
- **CSV export** of the filtered sponsor directory for use in Excel.
- **Input validation** that rejects duplicate company names and follow-up dates before the last contact date.

Only confirmed sponsorship amounts count toward the funding goal. These amounts represent commitments rather than payments received.

## Screenshots

### Sponsor directory

Check contact details, sponsorship amounts, status, and follow-up dates in one list. Open **Edit** to update a record.

![Sponsor directory showing sample companies, contact details, sponsorship statuses, and an overdue follow-up](docs/screenshots/sponsor-directory.webp)

### Search and follow-up filters

Combine a search with status and follow-up filters to narrow the directory. **Clear filters** returns to the full list, and **Export CSV** downloads the matching records.

![Sponsor directory filtered by Prospect status with the follow-up options expanded](docs/screenshots/follow-up-filters.webp)

### Add or edit a sponsor

Record the latest conversation, set a follow-up date, and update the proposed sponsorship amount. The form below shows sample entries for demonstration.

<img src="docs/screenshots/sponsor-form.webp" alt="Sponsor form with company and contact fields, outreach status, contact dates, amount in CAD, and notes" width="480">

## Try a workflow

1. Open the live demo and select **Due today**.
2. Edit a sponsor and update its notes or follow-up date.
3. Change a sponsor with a proposed amount to **Confirmed** and check the funding total.
4. Filter the directory and export the matching records to CSV.

## Run the full application

The full application uses FastAPI and a local SQLite database. From the project root in Windows PowerShell with Python 3.11 or later, run

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:create_app --factory --app-dir backend --reload
```

Open the [dashboard](http://127.0.0.1:8000/) or [interactive API documentation](http://127.0.0.1:8000/docs). See the [backend guide](backend/README.md) for API examples.

Run the backend tests with

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend -v
```

## Run the browser demo locally

Use Node.js 20 or later to build the standalone demo from the project root.

```sh
node demo/build.mjs
```

Open `demo/public/index.html` in a browser. This version uses browser storage. The full application stores its records in SQLite.

## Project scope

SponsorFlow is a personal project inspired by student sponsorship work. The public demo contains sample data. The local API currently has no sign-in, so it is intended to run on localhost. Follow-up dates help organize outreach, but the app does not send emails or notifications. Keep databases and exported contact lists out of Git.

