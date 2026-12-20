import asyncio
import httpx
from api import app
import psycopg
from uuid import uuid4

def request(method, path, **kwargs):
    async def perform():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            return await client.request(method, path, **kwargs)
    return asyncio.run(perform())

def test_invalid():
    assert request("POST", '/api/expenses',json={'description':'x','day':'2026-02-14','cents':0,'category':'Food'}).status_code==422

def test_database_round_trip():
    label='test-'+uuid4().hex
    res=request("POST", '/api/expenses',json={'description':label,'day':'2026-02-14','cents':713,'category':'Travel'})
    assert res.status_code==201
    try:
        data=request("GET", '/api/expenses').json()
        assert any(row['description']==label and row['cents']==713 for row in data['items'])
        assert data['months']['2026-02']>=713
    finally:
        with psycopg.connect() as conn:
            conn.execute('DELETE FROM expenses WHERE id=%s AND description=%s',(res.json()['id'],label))
