from datetime import date, timedelta
import psycopg
import calendar
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from psycopg.rows import dict_row
from summary import monthly

app=FastAPI()
class Expense(BaseModel):
    description: str=Field(min_length=1,max_length=100)
    cents: int=Field(gt=0,le=100000000,strict=True)
    category: str=Field(pattern='^(Food|Travel|Home|Other|Health)$')
    day: date
    occurrences: int = Field(default=1, ge=1, le=12, strict=True)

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
        with conn.transaction():
            first_id = None
            count = 0
            current_date = record.day
            original_day = record.day.day
            
            for i in range(record.occurrences):
                # Calculate year and month for the current occurrences
                # We use the original date to derive the sequence of months
                # But we need to increment the month correctly
                
                # Determine the target year and month
                # First occurrences is based on record.day
                # Subsequent occurrences are incremented months
                
                # Using a simple month increment logic
                # Calculate total months from year 0 to current_date to handle year rollovers easily
                total_months = current_date.year * 12 + (current_date.month - 1)
                target_total_months = total_months + i
                
                target_year = target_total_months // 12
                target_month = (target_total_months % 12) + 1
                
                # Find last day of the target month
                _, last_day = calendar.monthrange(target_year, target_month)
                
                # Clamp original day to last day of month
                clamped_day = min(original_day, last_day)
                occurrences_date = date(target_year, target_month, clamped_day)
                
                res = conn.execute(
                    'INSERT INTO expenses(description,cents,category,day) VALUES (%s,%s,%s,%s) RETURNING id',
                    (record.description, record.cents, record.category, occurrences_date)
                ).fetchone()
                
                if i == 0:
                    first_id = res['id']
                count += 1
                
            return {'id': first_id, 'count': count, 'last_day': occurrences_date.isoformat(), 'first_day': record.day.isoformat()}
