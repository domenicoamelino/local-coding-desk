from collections import defaultdict

def monthly(rows):
    """Return a dict of YYYY-MM to total integer cents from day (date) and cents."""
    totals = defaultdict(int)
    for row in rows:
        key = row['day'].strftime('%Y-%m')
        totals[key] += row['cents']
    return dict(totals)

def expense_count_label(count):
    if count == 1:
        return "1 expense"
    return f"{count} expenses"
