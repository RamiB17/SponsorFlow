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
            self.assertEqual(saved.json(), [{"id": 1, "name": "Maple Labs"}])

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
