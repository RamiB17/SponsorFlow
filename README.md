# SponsorFlow

SponsorFlow is a web app for student clubs to keep track of sponsors, follow-up dates and funding.

[Try the live demo](https://sponsorflow-sigma.vercel.app/)

## Why I built it

While preparing for my role as Director of Sponsorships at the uOttawa MedTech Society, I wanted a quick way to answer two questions. Who do I need to follow up with today? How much funding have we actually secured?

## Features

- Keep contact details and notes for each company
- See which follow-ups are due today, overdue or coming up
- Track confirmed sponsorships against a funding goal in Canadian dollars
- Search the sponsor list and export the results to CSV

## What I worked on

I built the dashboard and connected it to a Python API that saves sponsor records in SQLite. I also added a check for duplicate companies so that entering the same name with different capitalization or extra spaces won’t create a second record.

One detail I wanted to get right was the funding total. You can enter an amount while you’re still talking to a company, but it only counts toward the goal once you mark the sponsor as **Confirmed**.

## Technologies

- Python, FastAPI and SQLite
- HTML, CSS and JavaScript
- Vercel for the live demo

## How to run it

**Try it online**

Open the [demo](https://sponsorflow-sigma.vercel.app/), click **Due today** and edit **Alder Health**. Change its status to **Confirmed** and save. The funding total should go up by $1,200.

The demo uses fictional companies and saves changes in your browser. **Reset demo** brings back the original examples.

**Run the full app on Windows**

1. Install Python 3.11 or later and download or clone this repository.
2. Open PowerShell in the SponsorFlow folder and run these commands.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:create_app --factory --app-dir backend --reload
```

3. Open the [dashboard](http://127.0.0.1:8000/) and leave PowerShell running while you use it.

The full app stores records on your computer. It has no sign-in, so keep it local and use sample contacts. See the [backend guide](backend/README.md) for the API and tests.

## Screenshots

![SponsorFlow dashboard showing sponsor counts, funding progress and sponsorship statuses](SponsorFlow_README_and_Screenshots%20%281%29/docs/screenshots/dashboard.webp)

![Sponsor directory](SponsorFlow_README_and_Screenshots%20%281%29/docs/screenshots/sponsor-directory.webp)

![Status and follow-up filters](SponsorFlow_README_and_Screenshots%20%281%29/docs/screenshots/follow-up-filters.webp)

<img src="SponsorFlow_README_and_Screenshots%20%281%29/docs/screenshots/sponsor-form.webp" alt="Sponsor details form" width="480">
