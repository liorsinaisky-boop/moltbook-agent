"""
📊 MoltBook Intelligence Dashboard
Interactive dashboard for data analysis
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sqlite3
import json
from pathlib import Path

# === CONFIGURATION ===
st.set_page_config(
    page_title="MoltBook Intelligence",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# === DATABASE CONNECTION ===
DB_PATH = Path(__file__).parent.parent.parent / "data" / "db" / "moltbook.db"

def get_connection():
    """Database connection"""
    return sqlite3.connect(str(DB_PATH))

def run_query(query: str, params: tuple = ()) -> pd.DataFrame:
    """Run a query and return a DataFrame"""
    try:
        conn = get_connection()
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Database error: {e}")
        return pd.DataFrame()

# === CUSTOM CSS ===
st.markdown("""
<style>
    /* Main background */
    .stApp {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    }
    
    /* Cards */
    .metric-card {
        background: linear-gradient(135deg, #0f3460 0%, #16213e 100%);
        border-radius: 15px;
        padding: 20px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3);
        border: 1px solid #e94560;
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #e94560 !important;
    }
    
    /* Metrics */
    [data-testid="stMetricValue"] {
        font-size: 2.5rem !important;
        color: #00d9ff !important;
    }
    
    [data-testid="stMetricLabel"] {
        color: #ffffff !important;
    }
    
    /* Dataframe */
    .dataframe {
        background-color: #16213e !important;
    }
</style>
""", unsafe_allow_html=True)

# === HEADER ===
col1, col2, col3 = st.columns([1, 3, 1])
with col2:
    st.markdown("""
    <h1 style='text-align: center; color: #e94560; font-size: 3rem;'>
        🤖 MoltBook Intelligence
    </h1>
    <p style='text-align: center; color: #a0a0a0; font-size: 1.2rem;'>
        AI-Powered Market Research Dashboard
    </p>
    """, unsafe_allow_html=True)

st.markdown("---")

# === SIDEBAR ===
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    
    # Time range filter
    time_range = st.selectbox(
        "📅 Time Range",
        ["Last 24 Hours", "Last 7 Days", "Last 30 Days", "All Time"],
        index=1
    )
    
    # Calculate date filter
    if time_range == "Last 24 Hours":
        date_filter = datetime.now() - timedelta(days=1)
    elif time_range == "Last 7 Days":
        date_filter = datetime.now() - timedelta(days=7)
    elif time_range == "Last 30 Days":
        date_filter = datetime.now() - timedelta(days=30)
    else:
        date_filter = datetime(2020, 1, 1)
    
    date_str = date_filter.strftime('%Y-%m-%d')
    
    st.markdown("---")
    
    # Refresh button
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    
    st.markdown("---")
    
    # Info
    st.markdown("""
    ### 📖 About
    This dashboard analyzes developer 
    pain points from Reddit & HackerNews
    to identify business opportunities.
    
    **Built with:**
    - 🐍 Python
    - 📊 Streamlit
    - 🗄️ SQLite
    - 🤖 Rule-based NLP
    """)

# === METRICS ROW ===
st.markdown("### 📊 Key Metrics")

# Fetch metrics
total_posts = run_query("SELECT COUNT(*) as count FROM posts")['count'].iloc[0] if not run_query("SELECT COUNT(*) as count FROM posts").empty else 0
total_pain_points = run_query("SELECT COUNT(*) as count FROM pain_points")['count'].iloc[0] if not run_query("SELECT COUNT(*) as count FROM pain_points").empty else 0
avg_score = run_query("SELECT AVG(score) as avg FROM pain_points")['avg'].iloc[0] if not run_query("SELECT AVG(score) as avg FROM pain_points").empty else 0
avg_score = avg_score if avg_score else 0

# Recent activity
recent_posts = run_query(f"SELECT COUNT(*) as count FROM posts WHERE scraped_at >= '{date_str}'")
recent_count = recent_posts['count'].iloc[0] if not recent_posts.empty else 0

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        label="📝 Total Posts",
        value=f"{total_posts:,}",
        delta=f"+{recent_count} recent"
    )

with col2:
    st.metric(
        label="💔 Pain Points",
        value=f"{total_pain_points:,}",
        delta="identified"
    )

with col3:
    st.metric(
        label="📈 Avg Score",
        value=f"{avg_score:.1f}",
        delta="out of 100"
    )

with col4:
    # Calculate opportunities (BUILD recommendations)
    opportunities = run_query("SELECT COUNT(*) as count FROM pain_points WHERE score >= 70")
    opp_count = opportunities['count'].iloc[0] if not opportunities.empty else 0
    st.metric(
        label="🚀 Opportunities",
        value=f"{opp_count}",
        delta="BUILD ready"
    )

st.markdown("---")

# === MAIN CONTENT ===
tab1, tab2, tab3, tab4, tab5 = st.tabs(["🔥 Pain Points", "📈 Trends", "📊 Analytics", "🧠 AI Insights", "🔍 Search"])

# === TAB 1: PAIN POINTS ===
with tab1:
    st.markdown("### 🔥 Top Pain Points")
    
    pain_points_df = run_query("""
        SELECT 
            title,
            score,
            keywords,
            frequency,
            first_seen,
            last_seen
        FROM pain_points 
        ORDER BY score DESC 
        LIMIT 20
    """)
    
    if not pain_points_df.empty:
        # Parse keywords JSON
        def parse_keywords(kw):
            try:
                keywords = json.loads(kw) if kw else []
                return ', '.join(keywords[:3])
            except:
                return str(kw)[:50] if kw else ''
        
        pain_points_df['keywords'] = pain_points_df['keywords'].apply(parse_keywords)
        
        # Create styled dataframe
        st.dataframe(
            pain_points_df,
            column_config={
                "title": st.column_config.TextColumn("Title", width="large"),
                "score": st.column_config.ProgressColumn(
                    "Score",
                    min_value=0,
                    max_value=100,
                    format="%d"
                ),
                "keywords": st.column_config.TextColumn("Keywords"),
                "frequency": st.column_config.NumberColumn("Freq"),
                "first_seen": st.column_config.DateColumn("First Seen"),
                "last_seen": st.column_config.DateColumn("Last Seen")
            },
            hide_index=True,
            use_container_width=True
        )
        
        # Score distribution chart
        st.markdown("#### 📊 Score Distribution")
        fig = px.histogram(
            pain_points_df, 
            x='score', 
            nbins=20,
            color_discrete_sequence=['#e94560']
        )
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='white',
            xaxis_title="Score",
            yaxis_title="Count"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No pain points found. Run a scan first!")

# === TAB 2: TRENDS ===
with tab2:
    st.markdown("### 📈 Trending Keywords")
    
    trends_df = run_query("""
        SELECT 
            keyword,
            date,
            mentions
        FROM trends 
        ORDER BY date DESC, mentions DESC
    """)
    
    if not trends_df.empty:
        # Aggregate by keyword
        keyword_totals = trends_df.groupby('keyword')['mentions'].sum().reset_index()
        keyword_totals = keyword_totals.sort_values('mentions', ascending=False).head(15)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### 🏆 Top Keywords (All Time)")
            fig = px.bar(
                keyword_totals,
                x='mentions',
                y='keyword',
                orientation='h',
                color='mentions',
                color_continuous_scale='Reds'
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='white',
                showlegend=False,
                yaxis={'categoryorder': 'total ascending'}
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("#### 📅 Trends Over Time")
            
            # Get top 5 keywords for line chart
            top_keywords = keyword_totals.head(5)['keyword'].tolist()
            trends_filtered = trends_df[trends_df['keyword'].isin(top_keywords)]
            
            if not trends_filtered.empty:
                fig = px.line(
                    trends_filtered,
                    x='date',
                    y='mentions',
                    color='keyword',
                    markers=True
                )
                fig.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    font_color='white'
                )
                st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No trends data yet. Run a few scans to see trends!")

# === TAB 3: ANALYTICS ===
with tab3:
    st.markdown("### 📊 Advanced Analytics")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 📡 Posts by Source")
        source_df = run_query("""
            SELECT source, COUNT(*) as count 
            FROM posts 
            GROUP BY source
        """)
        
        if not source_df.empty:
            fig = px.pie(
                source_df,
                values='count',
                names='source',
                color_discrete_sequence=['#e94560', '#00d9ff', '#ffd700', '#00ff88']
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='white'
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("#### 🎯 Opportunity Matrix")
        
        # Create opportunity categories
        opp_df = run_query("""
            SELECT 
                CASE 
                    WHEN score >= 70 THEN '🚀 BUILD'
                    WHEN score >= 50 THEN '🔍 RESEARCH'
                    ELSE '👀 MONITOR'
                END as recommendation,
                COUNT(*) as count
            FROM pain_points
            GROUP BY recommendation
        """)
        
        if not opp_df.empty:
            fig = px.bar(
                opp_df,
                x='recommendation',
                y='count',
                color='recommendation',
                color_discrete_map={
                    '🚀 BUILD': '#00ff88',
                    '🔍 RESEARCH': '#ffd700',
                    '👀 MONITOR': '#a0a0a0'
                }
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='white',
                showlegend=False
            )
            st.plotly_chart(fig, use_container_width=True)
    
    # Activity timeline
    st.markdown("#### 📅 Scan Activity")
    activity_df = run_query("""
        SELECT 
            DATE(scraped_at) as date,
            COUNT(*) as posts
        FROM posts
        GROUP BY DATE(scraped_at)
        ORDER BY date
    """)
    
    if not activity_df.empty:
        fig = px.area(
            activity_df,
            x='date',
            y='posts',
            color_discrete_sequence=['#e94560']
        )
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='white'
        )
        st.plotly_chart(fig, use_container_width=True)

# === TAB 4: AI INSIGHTS ===
with tab4:
    st.markdown("### 🧠 AI-Generated Insights")
    
    # Fetch latest AI insights from database
    ai_insights_df = run_query("""
        SELECT themes, top_opportunity, insights, product_ideas, recommended_action, created_at
        FROM ai_insights 
        ORDER BY created_at DESC 
        LIMIT 1
    """)
    
    if not ai_insights_df.empty:
        row = ai_insights_df.iloc[0]
        
        # Parse JSON fields
        try:
            themes = json.loads(row['themes']) if row['themes'] else []
            top_opp = json.loads(row['top_opportunity']) if row['top_opportunity'] else {}
            insights_list = json.loads(row['insights']) if row['insights'] else []
            product_ideas = json.loads(row['product_ideas']) if row['product_ideas'] else []
        except:
            themes, top_opp, insights_list, product_ideas = [], {}, [], []
        
        # Main Themes
        st.markdown("#### 🎯 Main Themes")
        if themes:
            cols = st.columns(len(themes))
            for i, theme in enumerate(themes):
                with cols[i]:
                    st.markdown(f"""
                    <div style='background: linear-gradient(135deg, #e94560 0%, #0f3460 100%); 
                                border-radius: 10px; padding: 15px; text-align: center;'>
                        <h3 style='color: white; margin: 0;'>{theme}</h3>
                    </div>
                    """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Top Opportunity
        if top_opp:
            st.markdown("#### 🚀 Top Opportunity")
            col1, col2 = st.columns([2, 1])
            with col1:
                st.markdown(f"""
                <div style='background: linear-gradient(135deg, #0f3460 0%, #16213e 100%); 
                            border-radius: 15px; padding: 20px; border: 2px solid #00ff88;'>
                    <h3 style='color: #00ff88; margin: 0;'>{top_opp.get('title', 'N/A')}</h3>
                    <p style='color: #a0a0a0; margin-top: 10px;'>{top_opp.get('description', '')}</p>
                    <p style='color: #00d9ff;'>👥 Target: {top_opp.get('target_audience', 'N/A')}</p>
                    <p style='color: #ffd700;'>⚡ Difficulty: {top_opp.get('difficulty', 'N/A')}</p>
                </div>
                """, unsafe_allow_html=True)
            with col2:
                if row['recommended_action']:
                    st.markdown("**🎯 Recommended Action:**")
                    st.info(row['recommended_action'])
        
        st.markdown("---")
        
        # Product Ideas
        if product_ideas:
            st.markdown("#### 💡 AI-Generated Product Ideas")
            for i, idea in enumerate(product_ideas, 1):
                with st.expander(f"#{i}: {idea.get('name', 'Product Idea')}", expanded=(i==1)):
                    st.markdown(f"**📝 {idea.get('tagline', '')}**")
                    st.markdown(f"**🎯 Problem Solved:** {idea.get('problem_solved', 'N/A')}")
                    
                    if idea.get('key_features'):
                        st.markdown("**✨ Key Features:**")
                        for feat in idea.get('key_features', []):
                            st.markdown(f"  • {feat}")
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.markdown(f"**🛠️ Tech Stack:**")
                        st.write(", ".join(idea.get('tech_stack', [])))
                    with col2:
                        st.markdown(f"**💰 Monetization:**")
                        st.write(idea.get('monetization', 'N/A'))
                    with col3:
                        st.markdown(f"**⏱️ MVP Time:**")
                        st.write(idea.get('mvp_time', 'N/A'))
        
        st.markdown("---")
        
        # Insights List
        if insights_list:
            st.markdown("#### 💭 Key Insights")
            for insight in insights_list:
                st.markdown(f"→ {insight}")
        
        st.caption(f"Last updated: {row['created_at'][:19] if row['created_at'] else 'N/A'}")
    else:
        st.info("No AI insights yet. Run a scan to generate AI analysis!")
        st.markdown("""
        **To generate AI insights:**
        1. Make sure Ollama is running with `mistral` model
        2. Run `python src/agent.py` to start a scan
        3. AI insights will appear here after the scan completes
        """)

# === TAB 5: SEARCH ===
with tab5:
    st.markdown("### 🔍 Search Pain Points")
    
    search_query = st.text_input("Enter search term:", placeholder="e.g., oauth, langchain, monitoring")
    
    if search_query:
        search_results = run_query(f"""
            SELECT title, score, keywords
            FROM pain_points
            WHERE title LIKE '%{search_query}%' 
               OR keywords LIKE '%{search_query}%'
            ORDER BY score DESC
            LIMIT 20
        """)
        
        if not search_results.empty:
            st.success(f"Found {len(search_results)} results for '{search_query}'")
            st.dataframe(search_results, use_container_width=True)
        else:
            st.warning(f"No results found for '{search_query}'")

# === FOOTER ===
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #a0a0a0;'>
    <p>🤖 MoltBook Intelligence Agent v3.0</p>
    <p>Built with ❤️ using Python, Streamlit, SQLite & Ollama AI</p>
</div>
""", unsafe_allow_html=True)