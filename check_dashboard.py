import sqlite3
import pandas as pd
import json

# Same query as dashboard
conn = sqlite3.connect('data/db/moltbook.db')
df = pd.read_sql_query("""
    SELECT themes, top_opportunity, insights, product_ideas, recommended_action, created_at
    FROM ai_insights 
    ORDER BY created_at DESC 
    LIMIT 1
""", conn)
conn.close()

if not df.empty:
    row = df.iloc[0]
    print("Dashboard would see:")
    print(f"  Themes: {json.loads(row['themes'])}")
    print(f"  Top Opportunity: {json.loads(row['top_opportunity'])}")
    print(f"  Product Ideas count: {len(json.loads(row['product_ideas']))}")
    ideas = json.loads(row['product_ideas'])
    for i, idea in enumerate(ideas, 1):
        print(f"\n  Idea #{i}: {idea.get('name', 'N/A')}")
        print(f"    Tagline: {idea.get('tagline', 'N/A')}")
else:
    print("No data found!")
