import sqlite3
import json

conn = sqlite3.connect('data/db/moltbook.db')
cursor = conn.cursor()

# Check tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [t[0] for t in cursor.fetchall()]
print("Tables:", tables)

# Check if ai_insights exists and has data
if 'ai_insights' in tables:
    cursor.execute("SELECT * FROM ai_insights ORDER BY created_at DESC LIMIT 1")
    row = cursor.fetchone()
    if row:
        print("\nAI Insights found:")
        print(f"  ID: {row[0]}")
        print(f"  Themes: {row[1]}")
        print(f"  Top Opportunity: {row[2][:100]}..." if row[2] else "  Top Opportunity: None")
        print(f"  Product Ideas: {row[4][:100]}..." if row[4] else "  Product Ideas: None")
        print(f"  Created: {row[6]}")
    else:
        print("\nNo AI insights found in table")
else:
    print("\nai_insights table does NOT exist!")
    print("Need to recreate database or add table manually")

conn.close()
