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
            self.assertEqual(row["amount_cents"], 0)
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
                             [dict(data, id=1, amount_cents=0, status="contacted", notes=None)])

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


    async def test_goal_persists(self):
        async with self.client() as client:
            self.assertEqual((await client.get("/funding")).json(), {"goal_cents": 0})
            response = await client.put("/funding", json={"goal_cents": 500000})
            self.assertEqual(response.status_code, 200)
        async with self.client() as client:
            self.assertEqual((await client.get("/funding")).json(), {"goal_cents": 500000})

    async def test_invalid_money(self):
        async with self.client() as client:
            for invalid in [-1, 0.5, True, 100000000000]:
                goal = await client.put("/funding", json={"goal_cents": invalid})
                self.assertEqual(goal.status_code, 422)
                sponsor = await client.post("/sponsors", json={"name": "Test", "amount_cents": invalid})
                self.assertEqual(sponsor.status_code, 422)

    async def test_pledge_after_status_change(self):
        async with self.client() as client:
            await client.post("/sponsors", json={"name": "Test", "amount_cents": 12345})
            result = await client.patch("/sponsors/1", json={"status": "confirmed"})
            self.assertEqual(result.json()["amount_cents"], 12345)
            await client.patch("/sponsors/1", json={"amount_cents": 100})
        async with self.client() as client:
            self.assertEqual((await client.get("/sponsors")).json()[0]["amount_cents"], 100)


    async def test_delete_one_sponsor_and_restart(self):
        async with self.client() as client:
            await client.post("/sponsors", json={"name": "A & B", "amount_cents": 500})
            await client.post("/sponsors", json={"name": "Keep"})
            params = {"expected_name": "A & B"}
            self.assertEqual((await client.delete("/sponsors/1", params=params)).status_code, 204)
            self.assertEqual((await client.delete("/sponsors/1", params=params)).status_code, 404)
        async with self.client() as client:
            rows = (await client.get("/sponsors")).json()
            self.assertEqual([s["name"] for s in rows], ["Keep"])

    async def test_delete_rejects_stale_selection(self):
        async with self.client() as client:
            await client.post("/sponsors", json={"name": "New"})
            response = await client.delete("/sponsors/1", params={"expected_name": "Old"})
            self.assertEqual(response.status_code, 409)
            self.assertEqual(len((await client.get("/sponsors")).json()), 1)


class SponsorFilterTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from datetime import date, timedelta

        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        app = create_app(Path(folder.name) / "filters.sqlite3")
        self.api = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
        self.addAsyncCleanup(self.api.aclose)
        today = date.today()
        for name, offset, status in [
            ("Acorn", -1, "contacted"), ("Zinc", -4, "prospect"),
            ("Ottawa Health", 0, "in_discussion"), ("Maple", 1, "contacted"),
            ("Café 50%", None, "prospect"),
        ]:
            data = {"name": name, "status": status}
            if offset is not None:
                data["follow_up"] = (today + timedelta(days=offset)).isoformat()
            if name == "Ottawa Health":
                data.update(contact_name="John Smith", email="john@example.org")
            self.assertEqual((await self.api.post("/sponsors", json=data)).status_code, 201)

    async def names(self, **params):
        response = await self.api.get("/sponsors", params=params)
        self.assertEqual(response.status_code, 200)
        return [row["name"] for row in response.json()]

    async def test_search_company_contact_and_email(self):
        for term in [" OTTawa  health ", "SMITH", "@EXAMPLE"]:
            self.assertEqual(await self.names(search=term), ["Ottawa Health"])

    async def test_literal_search(self):
        for term in ["%", "CAFÉ"]:
            self.assertEqual(await self.names(search=term), ["Café 50%"])

    async def test_due_dates(self):
        self.assertEqual(await self.names(follow_up="today"), ["Ottawa Health"])
        self.assertEqual(await self.names(follow_up="upcoming"), ["Maple"])
        self.assertEqual(await self.names(follow_up="unscheduled"), ["Café 50%"])

    async def test_overdue_oldest_first(self):
        self.assertEqual(await self.names(follow_up="overdue"), ["Zinc", "Acorn"])

    async def test_combined_filters(self):
        self.assertEqual(await self.names(status="contacted"), ["Acorn", "Maple"])
        self.assertEqual(await self.names(search="a", status="contacted", follow_up="upcoming"), ["Maple"])
        self.assertEqual(await self.names(search="smith", status="confirmed"), [])

    async def test_invalid_filters(self):
        for params in [{"follow_up": "yesterday"}, {"status": "unknown"}]:
            self.assertEqual((await self.api.get("/sponsors", params=params)).status_code, 422)


class DashboardTests(unittest.IsolatedAsyncioTestCase):
    async def test_dashboard_assets_and_docs(self):
        with TemporaryDirectory() as folder:
            app = create_app(Path(folder) / "dashboard.sqlite3")
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                home = await client.get("/")
                self.assertEqual(home.status_code, 200)
                self.assertIn("Sponsor dashboard", home.text)
                for path in ["/static/style.css", "/static/app.js"]:
                    self.assertIn(path, home.text)
                    self.assertEqual((await client.get(path)).status_code, 200)
                self.assertEqual((await client.get("/docs")).status_code, 200)
