import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from main import create_app


class SponsorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "test.sqlite3"

    def client(self):
        transport = httpx.ASGITransport(app=create_app(self.database))
        return httpx.AsyncClient(transport=transport, base_url="http://test")

    async def test_empty_list(self):
        async with self.client() as client:
            self.assertEqual((await client.get("/sponsors")).json(), [])

    async def test_persists_after_restart(self):
        async with self.client() as client:
            response = await client.post("/sponsors", json={"name": "Maple Labs"})
            self.assertEqual(response.status_code, 201)
        async with self.client() as client:
            saved = await client.get("/sponsors")
            self.assertEqual(saved.json(), [response.json()])

    async def test_duplicate_company(self):
        async with self.client() as client:
            await client.post("/sponsors", json={"name": "Maple Labs"})
            duplicate = await client.post("/sponsors", json={"name": " maple  LABS "})
            self.assertEqual(duplicate.status_code, 409)

    async def test_blank_name(self):
        async with self.client() as client:
            response = await client.post("/sponsors", json={"name": "   "})
            self.assertEqual(response.status_code, 422)

    async def test_alphabetical_order(self):
        async with self.client() as client:
            for name in ["West Labs", "Acorn Health"]:
                await client.post("/sponsors", json={"name": name})
            rows = (await client.get("/sponsors")).json()
            self.assertEqual([row["name"] for row in rows], ["Acorn Health", "West Labs"])

    async def test_upgrade_original_database(self):
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("CREATE TABLE sponsors (id INTEGER PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE)")
            db.execute("INSERT INTO sponsors VALUES (8, 'Maple Labs', 'maple labs')")
        async with self.client() as client:
            row = (await client.get("/sponsors")).json()[0]
            self.assertEqual((row["id"], row["name"], row["status"]), (8, "Maple Labs", "prospect"))
            self.assertEqual((await client.post("/sponsors", json={"name": "MAPLE LABS"})).status_code, 409)

    async def test_outreach_updates_survive_restart(self):
        data = dict(name="Maple Labs", contact_name="Sam", email="sam@example.org",
                    last_contact="2027-01-04", follow_up="2027-01-11", notes="Send proposal")
        async with self.client() as client:
            created = await client.post("/sponsors", json=data)
            self.assertEqual(created.status_code, 201)
            result = await client.patch("/sponsors/1", json={"status": "contacted", "notes": None})
            self.assertEqual(result.status_code, 200)
        async with self.client() as client:
            self.assertEqual((await client.get("/sponsors")).json(),
                             [dict(data, id=1, status="contacted", notes=None)])

    async def test_invalid_fields(self):
        async with self.client() as client:
            for fields in [{"email": "bad"}, {"status": "oops"}, {"follow_up": "2027-02-30"},
                           {"last_contact": "2027-01-12", "follow_up": "2027-01-11"}]:
                response = await client.post("/sponsors", json=dict(fields, name="Example"))
                self.assertEqual(response.status_code, 422)

    async def test_invalid_edit_preserves_saved_date(self):
        async with self.client() as client:
            await client.post("/sponsors", json={"name": "Example", "last_contact": "2027-01-04"})
            response = await client.patch("/sponsors/1", json={"follow_up": "2027-01-03"})
            self.assertEqual(response.status_code, 422)
            self.assertIsNone((await client.get("/sponsors")).json()[0]["follow_up"])

    async def test_unknown_sponsor(self):
        async with self.client() as client:
            response = await client.patch("/sponsors/99", json={"notes": "Call"})
            self.assertEqual(response.status_code, 404)
