# SponsorFlow API

Track companies, contact details and follow-up dates locally. This version has no login. Use fictional contacts only.

## Run on Windows

From the SponsorFlow project root in PowerShell, use Python 3.11 or later. Skip the first command if .venv already exists.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s backend -v
.\.venv\Scripts\python.exe -m uvicorn main:create_app --factory --app-dir backend --reload
```

Open [the dashboard](http://127.0.0.1:8000/) and click **Add sponsor**. Select a summary card to filter the directory or combine search and filters below. Click **Edit** to change outreach details. Saving returns you to the full list. The dashboard uses the local browser date and includes every status in its counts. Refresh to see changes made elsewhere.

Open [the interactive API](http://127.0.0.1:8000/docs). Expand **POST /sponsors**, click **Try it out**, and enter the example below.

```json
{"name": "Maple Labs"}
```

Click **Execute**. A successful save returns 201 and a new ID. Open **GET /sponsors**, click **Try it out** and **Execute** to see the list. Try adding the same name again in lowercase. A 409 response means the duplicate check worked.

Press Ctrl+C to stop. Run only the last command to restart.

## How it works

FastAPI receives requests and Pydantic checks the name. SQLite stores the display name and a normalized key so spacing and capitalization do not create duplicate companies. The database stays in this folder and Git ignores it. Tests use a separate temporary database.

## Update a sponsor

On startup, existing companies keep their IDs and start with the status `prospect`.
Find the company ID with **GET /sponsors**. In **PATCH /sponsors/{sponsor_id}**, enter that ID and replace the example body with the fields you want to update.

```json
{
  "contact_name": "Sam Lee",
  "email": "sam@example.org",
  "status": "contacted",
  "last_contact": "2026-12-27",
  "follow_up": "2027-01-04",
  "notes": "Send the event proposal."
}
```

Status options are `prospect`, `contacted`, `in_discussion`, `confirmed` and `declined`.
Omitted fields stay unchanged. Set optional fields to `null` to clear them.
Follow-up dates cannot precede the last contact. Dates are recorded locally. The app sends no reminders or emails.

## Find sponsors and plan follow-ups

Open **GET /sponsors** and click **Try it out**. Leave all fields blank to see every company alphabetically. Combine any of these filters to narrow the results.

- `search` matches part of a company name, contact name or email, ignoring capitalization.
- `status` selects one sponsorship status.
- `follow_up` accepts `overdue`, `today`, `upcoming` or `unscheduled`. The server uses its local calendar date. Overdue means before today and upcoming means after today. All statuses are included unless you choose one.

[Overdue follow-ups](http://127.0.0.1:8000/sponsors?follow_up=overdue) appear oldest first. [Today's follow-ups](http://127.0.0.1:8000/sponsors?follow_up=today) are sorted by company name. An empty list means no sponsors match.

## Funding and exports

Set a single CAD goal for your workspace. Enter 0 to clear it. Add a proposed amount to any sponsor. Only **Confirmed** commitments count toward progress, even when you filter the directory. Confirmed amounts represent pledges, not cash received. The chart counts companies by status across the full directory.

**Export CSV** downloads the visible rows, including contact details and notes. Apply filters first to narrow the export. Keep exports private and outside the repository. Amounts in the CSV are in dollars. The API and SQLite store whole cents in `amount_cents` and `goal_cents`. For example, $25.50 is 2550 cents. Existing sponsors start at zero.
