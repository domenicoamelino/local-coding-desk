from datetime import date
import psycopg
from fastapi import FastAPI
from pydantic import BaseModel,Field
from psycopg.rows import dict_row
from summary import monthly

app=FastAPI()
class Expense(BaseModel):
    description: str=Field(min_length=1,max_length=100)
    cents: int=Field(gt=0,le=100000000,strict=True)
    category: str=Field(pattern='^(Food|Travel|Home|Other)$')
    day: date

def connection():
    conn=psycopg.connect(row_factory=dict_row)
    conn.execute('CREATE TABLE IF NOT EXISTS expenses(id SERIAL PRIMARY KEY, description TEXT, cents INTEGER, category TEXT, day DATE)')
    return conn

@app.get('/api/expenses')
def expenses():
    with connection() as conn:
        rows=conn.execute('SELECT * FROM expenses ORDER BY day DESC,id DESC').fetchall()
    return {'items':rows,'months':monthly(rows)}

@app.post('/api/expenses',status_code=201)
def create(record:Expense):
    with connection() as conn:
        return conn.execute('INSERT INTO expenses(description,cents,category,day) VALUES (%s,%s,%s,%s) RETURNING id',(record.description,record.cents,record.category,record.day)).fetchone()
