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
        assert res.json()['last_day'] == '2026-02-14'
        assert res.json()['first_day'] == '2026-02-14'
    finally:
        with psycopg.connect() as conn:
            conn.execute('DELETE FROM expenses WHERE description=%s', (label,))

def test_occurrences_leap_year():
    label = 'leap-' + uuid4().hex
    # Dec 31 2027, 3 months -> 2027-12-31, 2028-01-31, 2028-02-29
    payload = {
        'description': label,
        'cents': 100,
        'category': 'Other',
        'day': '2027-12-31',
        'occurrences': 3
    }
    res = request("POST", '/api/expenses', json=payload)
    assert res.status_code == 201
    data_res = res.json()
    assert data_res['count'] == 3
    assert data_res['first_day'] == '2027-12-31'
    
    try:
        data = request("GET", '/api/expenses').json()
        # Verify dates
        items = sorted(data['items'], key=lambda x: x['day'])
        # Find our items specifically to avoid interference
        my_items = [i for i in items if i['description'] == label]
        assert len(my_items) == 3
        assert my_items[0]['day'] == '2027-12-31'
        assert my_items[1]['day'] == '2028-01-31'
        assert my_items[2]['day'] == '2028-02-29'
        
        # Verify summary
        assert data['months']['2027-12'] >= 100
        assert data['months']['2028-01'] >= 100
        assert data['months']['2028-02'] >= 100
        assert data_res['last_day'] == '2028-02-29'
    finally:
        with psycopg.connect() as conn:
            conn.execute('DELETE FROM expenses WHERE description=%s', (label,))

def test_strict_occurrences():
    for val in [0, -1, 13, True, 1.5, "3"]:
        label = 'strict-test-' + uuid4().hex
        payload = {
            'description': label,
            'cents': 100,
            'category': 'Other',
            'day': '2026-01-01',
            'occurrences': val
        }
        try:
            res = request("POST", '/api/expenses', json=payload)
            assert res.status_code == 422
        finally:
            with psycopg.connect() as conn:
                conn.execute('DELETE FROM expenses WHERE description=%s', (label,))

def test_rejection_of_13_occurrences():
    import pytest
    from pydantic import ValidationError
    from api import Expense

    valid = dict(description='upper bound', cents=100, category='Other', day='2026-01-01')
    assert Expense(**valid, occurrences=12).occurrences == 12
    with pytest.raises(ValidationError) as caught:
        Expense(**valid, occurrences=13)
    assert caught.value.errors()[0]['loc'] == ('occurrences',)

def test_minimum_occurrences():
    from api import Expense
    e = Expense(description='lower bound', cents=1, category='Other', day='2026-01-01', occurrences=1)
    assert e.occurrences == 1
    assert e.cents == 1


def test_health_category_integration():
    import pytest
    from pydantic import ValidationError
    from api import Expense

    # Test valid Health category
    label = 'health-test-' + uuid4().hex
    valid_payload = {
        'description': label,
        'cents': 5000,
        'category': 'Health',
        'day': '2026-05-15',
        'occurrences': 1
    }
    
    # 1. Test Pydantic model accepts Health
    try:
        e = Expense(**valid_payload)
        assert e.category == 'Health'
    except ValidationError:
        pytest.fail("Expense model rejected valid 'Health' category")

    # 2. Test API persistence and aggregation
    res = request("POST", '/api/expenses', json=valid_payload)
    assert res.status_code == 201
    
    try:
        data = request("GET", '/api/expenses').json()
        # Verify item exists
        assert any(row['description'] == label and row['category'] == 'Health' for row in data['items'])
        # Verify monthly total includes Health
        assert data['months']['2026-05'] >= 5000
    finally:
        with psycopg.connect() as conn:
            conn.execute('DELETE FROM expenses WHERE description=%s', (label,))

    # 3. Test rejection of unknown category
    invalid_payload = valid_payload.copy()
    invalid_payload['description'] = 'invalid-cat-' + uuid4().hex
    invalid_payload['category'] = 'SpaceTravel'
    
    # Test Pydantic rejection
    with pytest.raises(ValidationError):
        Expense(**invalid_payload)

    # Test API rejection
    res_invalid = request("POST", '/api/expenses', json=invalid_payload)
    assert res_invalid.status_code == 422
