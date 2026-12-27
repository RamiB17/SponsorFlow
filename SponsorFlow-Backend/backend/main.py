"""Local SponsorFlow API. Use fictional companies while developing."""

import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field


class NewSponsor(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=120, examples=["Maple Labs"])


class Sponsor(NewSponsor):
    id: int


def create_app(database: Path = Path(__file__).with_name("db.sqlite3")) -> FastAPI:
    app = FastAPI(title="SponsorFlow", description="Track prospective sponsors locally.")

    with closing(sqlite3.connect(database)) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS sponsors (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                name_key TEXT NOT NULL UNIQUE
            )
        """)
        db.commit()

    @app.get("/", include_in_schema=False)
    def home():
        return RedirectResponse("/docs")

    @app.post("/sponsors", status_code=201)
    def add_sponsor(sponsor: NewSponsor) -> Sponsor:
        # Preserve the original spelling but detect duplicates regardless of case.
        name = " ".join(sponsor.name.split())
        with closing(sqlite3.connect(database)) as db:
            try:
                result = db.execute(
                    "INSERT INTO sponsors (name, name_key) VALUES (?, ?)",
                    (name, name.casefold()),
                )
                db.commit()
            except sqlite3.IntegrityError as error:
                raise HTTPException(409, "This sponsor is already listed.") from error
            return Sponsor(id=result.lastrowid, name=name)

    @app.get("/sponsors")
    def list_sponsors() -> list[Sponsor]:
        with closing(sqlite3.connect(database)) as db:
            rows = db.execute("SELECT id, name FROM sponsors ORDER BY name_key")
            return [Sponsor(id=row[0], name=row[1]) for row in rows]

    return app
