"""Local SponsorFlow API. Use fictional companies while developing."""

import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator


Status = Literal["prospect", "contacted", "in_discussion", "confirmed", "declined"]
FollowUp = Literal["overdue", "today", "upcoming", "unscheduled"]


class FundingGoal(BaseModel):
    goal_cents: int = Field(strict=True, ge=0, le=99999999999)


class SponsorDetails(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    contact_name: str | None = Field(None, min_length=1, max_length=120)
    email: str | None = Field(None, max_length=254, pattern=r"^[^@\s]+@[^@\s.]+(\.[^@\s.]+)+$")
    status: Status = "prospect"
    last_contact: date | None = None
    follow_up: date | None = None
    amount_cents: int = Field(default=0, strict=True, ge=0, le=99999999999)
    notes: str | None = Field(None, max_length=2000)


class NewSponsor(SponsorDetails):
    name: str = Field(min_length=1, max_length=120, examples=["Maple Labs"])

    @model_validator(mode="after")
    def check_dates(self):
        if self.last_contact and self.follow_up and self.follow_up < self.last_contact:
            raise ValueError("Follow-up cannot be earlier than the last contact.")
        return self


class Sponsor(NewSponsor):
    id: int


# Only these fixed column names are used to build SQL statements.
COLUMNS = {
    "contact_name": "TEXT",
    "email": "TEXT",
    "status": "TEXT NOT NULL DEFAULT 'prospect'",
    "last_contact": "TEXT",
    "follow_up": "TEXT",
    "notes": "TEXT",
    "amount_cents": "INTEGER NOT NULL DEFAULT 0",
}
FIELDS = ", ".join(COLUMNS)
SELECT = f"SELECT id, name, {FIELDS} FROM sponsors"


def initialize(database):
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""
            CREATE TABLE IF NOT EXISTS sponsors (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                name_key TEXT NOT NULL UNIQUE
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS funding (
                id INTEGER PRIMARY KEY CHECK(id = 1),
                goal_cents INTEGER NOT NULL DEFAULT 0
            )
        """)
        db.execute("INSERT OR IGNORE INTO funding (id) VALUES (1)")
        existing = {row[1] for row in db.execute("PRAGMA table_info(sponsors)")}
        for column, definition in COLUMNS.items():
            if column not in existing:
                db.execute(f"ALTER TABLE sponsors ADD COLUMN {column} {definition}")


def create_app(database: Path = Path(__file__).with_name("db.sqlite3")) -> FastAPI:
    app = FastAPI(title="SponsorFlow", version="0.6.0",
                  description="Track prospective sponsors and follow-ups locally.")
    initialize(database)
    static = Path(__file__).with_name("static")
    app.mount("/static", StaticFiles(directory=static), name="static")

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(static / "index.html")

    @app.get("/funding")
    def funding() -> FundingGoal:
        with closing(sqlite3.connect(database)) as db:
            goal = db.execute("SELECT goal_cents FROM funding WHERE id = 1").fetchone()
            return FundingGoal(goal_cents=goal[0])

    @app.put("/funding")
    def save_goal(goal: FundingGoal) -> FundingGoal:
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("UPDATE funding SET goal_cents = ? WHERE id = 1", (goal.goal_cents,))
        return goal

    @app.post("/sponsors", status_code=201,
              responses={409: {"description": "Sponsor already listed"}})
    def add_sponsor(sponsor: NewSponsor) -> Sponsor:
        name = " ".join(sponsor.name.split())
        values = sponsor.model_dump(mode="json")
        with closing(sqlite3.connect(database)) as db, db:
            placeholders = ", ".join("?" for _ in range(len(COLUMNS) + 2))
            result = db.execute(
                f"INSERT INTO sponsors (name, name_key, {FIELDS}) "
                f"VALUES ({placeholders}) ON CONFLICT(name_key) DO NOTHING",
                (name, name.casefold(), *(values[key] for key in COLUMNS)),
            )
            if not result.rowcount:
                raise HTTPException(409, "This sponsor is already listed.")
            return Sponsor(id=result.lastrowid, **{**values, "name": name})

    @app.get("/sponsors")
    def list_sponsors(
        search: str = "",
        status: Status | None = None,
        follow_up: FollowUp | None = None,
    ) -> list[Sponsor]:
        """Search company, contact or email. Follow-ups use the server's local date."""
        clauses = []
        params = []
        if status:
            clauses.append("status = ?")
            params.append(status)
        if follow_up == "unscheduled":
            clauses.append("follow_up IS NULL")
        elif follow_up:
            # SQLite stores these dates in YYYY-MM-DD order.
            operator = {"overdue": "<", "today": "=", "upcoming": ">"}[follow_up]
            clauses.append(f"follow_up {operator} ?")
            params.append(date.today().isoformat())

        query = SELECT
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY follow_up, name_key" if follow_up else " ORDER BY name_key"
        with closing(sqlite3.connect(database)) as db:
            db.row_factory = sqlite3.Row
            needle = " ".join(search.casefold().split())
            results = []
            for row in db.execute(query, params):
                fields = (row["name"], row["contact_name"], row["email"])
                if not needle or any(needle in " ".join(value.casefold().split())
                                     for value in fields if value):
                    results.append(Sponsor(**dict(row)))
            return results

    @app.patch("/sponsors/{sponsor_id}", responses={404: {"description": "Sponsor not found"}})
    def update_sponsor(sponsor_id: int, changes: SponsorDetails) -> Sponsor:
        """Send only fields to change. Use null to clear optional fields."""
        with closing(sqlite3.connect(database)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(SELECT + " WHERE id = ?", (sponsor_id,)).fetchone()
            if row is None:
                raise HTTPException(404, "Sponsor not found.")
            # Check both dates even when only one of them was edited.
            try:
                updated = Sponsor(**(dict(row) | changes.model_dump(exclude_unset=True)))
            except ValidationError as error:
                raise HTTPException(422, error.errors()[0]["msg"]) from error
            values = updated.model_dump(mode="json")
            assignments = ", ".join(f"{key} = ?" for key in COLUMNS)
            db.execute(f"UPDATE sponsors SET {assignments} WHERE id = ?",
                       (*(values[key] for key in COLUMNS), sponsor_id))
            return updated

    @app.delete("/sponsors/{sponsor_id}", status_code=204,
                responses={404: {"description": "Sponsor not found"},
                           409: {"description": "Sponsor has changed"}})
    def delete_sponsor(sponsor_id: int, expected_name: str):
        """Match the name too, in case another tab has reused a deleted ID."""
        with closing(sqlite3.connect(database)) as db, db:
            result = db.execute("DELETE FROM sponsors WHERE id = ? AND name = ?",
                                (sponsor_id, expected_name))
            if not result.rowcount:
                if db.execute("SELECT 1 FROM sponsors WHERE id = ?", (sponsor_id,)).fetchone():
                    raise HTTPException(409, "Sponsor changed. Refresh before deleting.")
                raise HTTPException(404, "Sponsor not found.")

    return app
