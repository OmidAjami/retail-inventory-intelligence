import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import anthropic
import os
import numpy as np
import random
from datetime import datetime

st.set_page_config(
    page_title="Retail Inventory Intelligence",
    page_icon="🛒",
    layout="wide",
)

# ── AUTO-GENERATE DATABASE ────────────────────────────────────────────────────
def generate_database():
    import numpy as np, random, sqlite3
    from datetime import datetime
    import pandas as pd
    np.random.seed(42); random.seed(42)
    START_DATE = datetime(2024,1,1)
    categories = [
        {"category_id":"C01","name":"Grocery",        "reorder_lead_days":3, "target_days_supply":14},
        {"category_id":"C02","name":"Electronics",    "reorder_lead_days":7, "target_days_supply":30},
        {"category_id":"C03","name":"Apparel",         "reorder_lead_days":10,"target_days_supply":45},
        {"category_id":"C04","name":"Home and Garden", "reorder_lead_days":7, "target_days_supply":30},
        {"category_id":"C05","name":"Pharmacy",        "reorder_lead_days":2, "target_days_supply":21},
        {"category_id":"C06","name":"Frozen Foods",    "reorder_lead_days":2, "target_days_supply":10},
    ]
    stores = [
        {"store_id":"S01","name":"Toronto Downtown",   "region":"Ontario", "size":"Large"},
        {"store_id":"S02","name":"Toronto Scarborough", "region":"Ontario", "size":"Medium"},
        {"store_id":"S03","name":"Vancouver Main",      "region":"BC",      "size":"Large"},
        {"store_id":"S04","name":"Calgary Centre",      "region":"Alberta", "size":"Medium"},
        {"store_id":"S05","name":"Montreal Est",        "region":"Quebec",  "size":"Large"},
        {"store_id":"S06","name":"Halifax Dartmouth",   "region":"Atlantic","size":"Small"},
        {"store_id":"S07","name":"Winnipeg South",      "region":"Manitoba","size":"Medium"},
        {"store_id":"S08","name":"Ottawa West",         "region":"Ontario", "size":"Medium"},
    ]
    product_names = {
        "C01":["Whole Milk 4L","Orange Juice 1.89L","Sliced Bread","Cheddar Cheese 400g","Greek Yogurt 750g",
               "Chicken Breast 1kg","Pasta 900g","Tomato Sauce 680ml","Eggs 12pk","Butter 454g",
               "Basmati Rice 2kg","Coffee Beans 340g","Granola Bars 8pk","Oat Cereal 500g"],
        "C02":["USB-C Cable 2m","Wireless Earbuds","Smart Watch","Bluetooth Speaker","Phone Case",
               "Laptop Stand","Webcam HD","Power Bank 10000mAh","HDMI Cable","Keyboard Wireless"],
        "C03":["Mens T-Shirt","Womens Jeans","Running Shoes","Winter Jacket","Cotton Socks 6pk",
               "Baseball Cap","Hoodie","Yoga Pants","Work Gloves","Rain Boots"],
        "C04":["Laundry Detergent 3L","All-Purpose Cleaner","Dish Soap 946ml","Paper Towels 6pk",
               "Toilet Paper 12pk","Garbage Bags 100pk","Light Bulbs LED 4pk","AA Batteries 16pk",
               "Mop and Bucket Set","Storage Bins 3pk"],
        "C05":["Ibuprofen 200mg","Vitamin D 1000IU","Hand Sanitizer 500ml","Bandages Assorted",
               "Cough Syrup 250ml","Melatonin 5mg","Antacid Tablets","Sunscreen SPF50"],
        "C06":["Frozen Pizza","Chicken Nuggets 1kg","Mixed Vegetables 750g","Ice Cream 1.65L",
               "Frozen Lasagna","Edamame 400g"],
    }
    products = []
    pid = 1
    for cat in categories:
        for name in product_names[cat["category_id"]]:
            uc = round(random.uniform(1.5,45.0),2)
            products.append({"product_id":f"P{pid:03d}","name":name,"category_id":cat["category_id"],
                "unit_cost":uc,"selling_price":round(uc*random.uniform(1.25,1.85),2),
                "reorder_point":random.randint(10,40),"reorder_qty":random.randint(50,200)})
            pid += 1
    df_products = pd.DataFrame(products)
    snapshots = []
    date_range = pd.date_range(START_DATE, periods=52, freq="W")
    size_mult = {"Large":1.5,"Medium":1.0,"Small":0.6}
    for store in stores:
        sm = size_mult[store["size"]]
        for product in products:
            base_stock = int(random.randint(30,150)*sm)
            daily_sales = random.uniform(0.5,8.0)*sm
            is_low = store["store_id"]=="S06" and product["category_id"]=="C01"
            if is_low: base_stock=int(base_stock*0.35); daily_sales*=1.2
            stock = base_stock
            for date in date_range:
                demand = daily_sales*7*random.uniform(0.7,1.4)
                if product["category_id"] in ["C01","C06"] and date.month in [11,12,1,2]: demand*=1.3
                if product["category_id"]=="C02" and date.month in [11,12]: demand*=1.6
                stock = max(0,stock-demand)
                if stock<=product["reorder_point"]: stock+=product["reorder_qty"]
                days_supply = round(stock/max(daily_sales,0.1),1)
                turnover = round(demand/max((stock+demand)/2,1),4)
                status = ("Out of Stock" if stock==0 else "Critical" if stock<=product["reorder_point"]*0.5
                          else "Low" if stock<=product["reorder_point"] else
                          "Overstock" if stock>product["reorder_qty"]*1.5 else "Healthy")
                if is_low and random.random()<0.4: status="Low"
                snapshots.append({
                    "snapshot_id":f"{store['store_id']}_{product['product_id']}_{date.strftime('%Y%m%d')}",
                    "store_id":store["store_id"],"product_id":product["product_id"],
                    "snapshot_date":date.strftime("%Y-%m-%d"),"stock_units":max(0,int(stock)),
                    "weekly_demand":round(demand,1),"daily_sales_avg":round(daily_sales,2),
                    "days_of_supply":min(days_supply,999),"turnover_rate":turnover,
                    "reorder_triggered":int(stock<=product["reorder_point"]),
                    "stock_status":status,"stock_value_cad":round(max(0,int(stock))*product["unit_cost"],2),
                })
    df_snapshots = pd.DataFrame(snapshots)
    df_merged = df_snapshots.merge(df_products[["product_id","category_id"]],on="product_id")
    df_merged["month"] = pd.to_datetime(df_merged["snapshot_date"]).dt.strftime("%Y-%m")
    monthly = []
    for (cat_id,month),grp in df_merged.groupby(["category_id","month"]):
        monthly.append({"category_id":cat_id,"month":month,
            "avg_stock_units":round(grp["stock_units"].mean(),1),
            "avg_days_of_supply":round(grp["days_of_supply"].mean(),1),
            "avg_turnover_rate":round(grp["turnover_rate"].mean(),4),
            "total_stock_value":round(grp["stock_value_cad"].sum(),2),
            "pct_low_stock":round((grp["stock_status"].isin(["Low","Critical","Out of Stock"])).mean()*100,1),
            "reorder_events":int(grp["reorder_triggered"].sum()),})
    conn = sqlite3.connect("retail_inventory.db")
    pd.DataFrame(categories).to_sql("categories",            conn,if_exists="replace",index=False)
    pd.DataFrame(stores).to_sql("stores",                    conn,if_exists="replace",index=False)
    df_products.to_sql("products",                           conn,if_exists="replace",index=False)
    df_snapshots.to_sql("inventory_snapshots",               conn,if_exists="replace",index=False)
    pd.DataFrame(monthly).to_sql("monthly_category_summary", conn,if_exists="replace",index=False)
    conn.close()

if not os.path.exists("retail_inventory.db"):
    generate_database()

DB_PATH = "retail_inventory.db"

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  /* Metric cards */
  .metric-row { display: grid; grid-template-columns: repeat(5,1fr); gap: 12px; margin-bottom: 2rem; }
  .metric-card {
    background: linear-gradient(135deg, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0.02) 100%);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 16px; padding: 20px 22px;
    position: relative; overflow: hidden;
  }
  .metric-card::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3px;
  }
  .metric-card.green::before  { background: linear-gradient(90deg, #10b981, #34d399); }
  .metric-card.emerald::before{ background: linear-gradient(90deg, #059669, #10b981); }
  .metric-card.amber::before  { background: linear-gradient(90deg, #f59e0b, #fbbf24); }
  .metric-card.teal::before   { background: linear-gradient(90deg, #0d9488, #14b8a6); }
  .metric-card.red::before    { background: linear-gradient(90deg, #ef4444, #f87171); }
  .metric-label { font-size: 10px; font-weight: 600; color: rgba(255,255,255,0.45);
                   text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 8px; }
  .metric-value { font-size: 28px; font-weight: 700; color: #f1f5f9; line-height: 1; }
  .metric-sub   { font-size: 11px; margin-top: 6px; font-weight: 500; }

  /* Store grid */
  .store-grid { display: grid; grid-template-columns: repeat(4,1fr); gap: 12px; margin-bottom: 20px; }
  .store-card {
    background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08);
    border-radius: 14px; padding: 16px; transition: border-color 0.2s;
  }
  .store-card:hover { border-color: rgba(255,255,255,0.18); }
  .store-card.healthy { border-bottom: 2px solid #10b981; }
  .store-card.watch   { border-bottom: 2px solid #f59e0b; }
  .store-card.atrisk  { border-bottom: 2px solid #ef4444; }
  .store-name   { font-size: 13px; font-weight: 600; color: #f1f5f9; margin-bottom: 2px; }
  .store-region { font-size: 11px; color: rgba(255,255,255,0.4); margin-bottom: 12px; }
  .store-pct    { font-size: 24px; font-weight: 700; margin-bottom: 2px; }
  .store-pct-label { font-size: 10px; color: rgba(255,255,255,0.4); margin-bottom: 10px; }
  .store-stat   { display: flex; justify-content: space-between; padding: 4px 0;
                   border-top: 1px solid rgba(255,255,255,0.05); }
  .store-stat-label { font-size: 11px; color: rgba(255,255,255,0.4); }
  .store-stat-val   { font-size: 11px; font-weight: 500; color: #e2e8f0; }
  .status-tag { display: inline-block; font-size: 10px; font-weight: 600;
                 padding: 2px 8px; border-radius: 20px; margin-bottom: 10px; }
  .tag-green  { background: rgba(16,185,129,0.15); color: #34d399; }
  .tag-amber  { background: rgba(245,158,11,0.15); color: #fbbf24; }
  .tag-red    { background: rgba(239,68,68,0.15);  color: #f87171; }

  /* Alert */
  .alert-strip {
    background: rgba(239,68,68,0.08); border: 1px solid rgba(239,68,68,0.25);
    border-left: 4px solid #ef4444; border-radius: 10px;
    padding: 14px 18px; margin-bottom: 1.5rem; display: flex; align-items: flex-start; gap: 12px;
  }
  .alert-title { font-size: 13px; font-weight: 600; color: #f87171; margin-bottom: 3px; }
  .alert-body  { font-size: 12px; color: rgba(248,113,113,0.8); line-height: 1.6; }

  /* Risk cards */
  .risk-row { display: grid; grid-template-columns: repeat(3,1fr); gap: 10px; margin-bottom: 1.5rem; }
  .risk-card {
    background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px; padding: 14px 16px;
  }
  .risk-card.crit { border-color: rgba(239,68,68,0.4); background: rgba(239,68,68,0.05); }
  .risk-card.low  { border-color: rgba(245,158,11,0.4); background: rgba(245,158,11,0.05); }
  .risk-product { font-size: 12px; font-weight: 600; color: #f1f5f9; margin-bottom: 2px; }
  .risk-meta    { font-size: 11px; color: rgba(255,255,255,0.4); margin-bottom: 10px; }
  .risk-days    { font-size: 22px; font-weight: 700; line-height: 1; }
  .risk-days-label { font-size: 10px; color: rgba(255,255,255,0.4); margin-top: 2px; }

  /* AI output */
  .ai-box {
    background: rgba(16,185,129,0.06); border: 1px solid rgba(16,185,129,0.2);
    border-radius: 12px; padding: 18px 20px; margin-top: 14px;
  }
  .ai-label { display: inline-flex; align-items: center; gap: 6px; font-size: 10px;
               font-weight: 600; color: #34d399; margin-bottom: 10px;
               background: rgba(16,185,129,0.1); padding: 3px 10px; border-radius: 20px; }
  .ai-text  { font-size: 13px; color: #d1fae5; line-height: 1.8; }

  /* Section header */
  .sec-head { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; }
  .sec-title{ font-size: 14px; font-weight: 600; color: #f1f5f9; }
  .sec-badge{ font-size: 10px; padding: 2px 8px; border-radius: 20px;
               background: rgba(16,185,129,0.12); color: #34d399; font-weight: 500; }
</style>
""", unsafe_allow_html=True)

# ── HELPERS ───────────────────────────────────────────────────────────────────
def run_query(sql):
    conn = sqlite3.connect(DB_PATH)
    try:    df = pd.read_sql(sql, conn)
    finally: conn.close()
    return df

@st.cache_data
def get_schema():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in cur.fetchall()]
    parts = []
    for t in tables:
        cur.execute(f"PRAGMA table_info({t})")
        cols = [f"  {r[1]} ({r[2]})" for r in cur.fetchall()]
        parts.append(f"TABLE {t}:\n"+"\n".join(cols))
    conn.close()
    return "\n\n".join(parts)

def get_client():
    key = os.getenv("ANTHROPIC_API_KEY") or st.session_state.get("api_key","")
    return anthropic.Anthropic(api_key=key) if key else None

def ask_claude(system, user, max_tokens=500):
    client = get_client()
    if not client: return "Please enter your Anthropic API key in the sidebar."
    msg = client.messages.create(model="claude-sonnet-4-20250514", max_tokens=max_tokens,
        system=system, messages=[{"role":"user","content":user}])
    return msg.content[0].text

def nl_to_sql(q):
    schema = get_schema()
    sql = ask_claude(f"""SQL expert for Canadian retail inventory database.
Convert question to valid SQLite. Return ONLY SQL — no markdown, no backticks.
Schema:\n{schema}
Rules: stock_status in ('Healthy','Low','Critical','Out of Stock','Overstock').
Always JOIN stores/products/categories for names.""", q).strip()
    if sql.startswith("```"): sql = "\n".join(sql.split("\n")[1:-1])
    return sql

def store_cls(pct):
    if pct < 5:  return "healthy","tag-green","Healthy","#10b981"
    if pct < 15: return "watch",  "tag-amber","Watch",  "#f59e0b"
    return "atrisk","tag-red","At Risk","#ef4444"

# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🛒 Inventory Intelligence")
    st.markdown("---")
    st.markdown("**Anthropic API Key**")
    key_in = st.text_input("", type="password", placeholder="sk-ant-...", label_visibility="collapsed")
    if key_in:
        st.session_state["api_key"] = key_in
        st.success("✓ Saved")
    st.markdown("---")
    st.markdown("**Dataset**")
    st.caption("58 products · 8 stores · 6 categories · 2024")
    st.markdown("---")
    st.markdown("**Built by**")
    st.markdown("Omid Ajami")
    st.markdown("Data Analyst — Operations & AI")
    st.markdown("[LinkedIn](https://linkedin.com/in/omidajami) · [Portfolio](https://omidajami.github.io)")

# ── HEADER ────────────────────────────────────────────────────────────────────
st.markdown("# 🛒 Retail Inventory Intelligence")
st.caption("AI-powered inventory analytics for Canadian retail — Built by Omid Ajami")
st.markdown("---")

tab1, tab2, tab3, tab4 = st.tabs(["📊 Dashboard", "⚠️ Risk Analysis", "🤖 AI Query", "📋 Reorder Memo"])

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
with tab1:
    df_latest = run_query("""
        SELECT i.*, p.name as product_name, p.unit_cost, p.reorder_point,
               c.name as category_name, s.name as store_name, s.region
        FROM inventory_snapshots i
        JOIN products p ON i.product_id=p.product_id
        JOIN categories c ON p.category_id=c.category_id
        JOIN stores s ON i.store_id=s.store_id
        WHERE i.snapshot_date=(SELECT MAX(snapshot_date) FROM inventory_snapshots)
    """)

    total_skus  = len(df_latest)
    total_value = df_latest["stock_value_cad"].sum()
    pct_low     = (df_latest["stock_status"].isin(["Low","Critical","Out of Stock"])).mean()*100
    avg_dos     = df_latest["days_of_supply"].mean()
    critical_ct = (df_latest["stock_status"].isin(["Critical","Out of Stock"])).sum()

    low_col   = "#10b981" if pct_low < 10 else "#ef4444"
    low_arrow = "↓ Below" if pct_low < 10 else "↑ Above"
    crit_col  = "#10b981" if critical_ct == 0 else "#ef4444"
    crit_msg  = "All clear" if critical_ct == 0 else "Action needed"

    st.markdown(f"""
    <div class="metric-row">
      <div class="metric-card green">
        <div class="metric-label">Total SKUs</div>
        <div class="metric-value">{total_skus:,}</div>
        <div class="metric-sub" style="color:rgba(255,255,255,0.4);">8 stores tracked</div>
      </div>
      <div class="metric-card emerald">
        <div class="metric-label">Stock value</div>
        <div class="metric-value">${total_value/1e6:.2f}M</div>
        <div class="metric-sub" style="color:rgba(255,255,255,0.4);">CAD total</div>
      </div>
      <div class="metric-card amber">
        <div class="metric-label">Low stock rate</div>
        <div class="metric-value">{pct_low:.1f}%</div>
        <div class="metric-sub" style="color:{low_col};">{low_arrow} 10% threshold</div>
      </div>
      <div class="metric-card teal">
        <div class="metric-label">Avg days of supply</div>
        <div class="metric-value">{avg_dos:.0f}d</div>
        <div class="metric-sub" style="color:rgba(255,255,255,0.4);">Network average</div>
      </div>
      <div class="metric-card red">
        <div class="metric-label">Critical / OOS</div>
        <div class="metric-value">{critical_ct}</div>
        <div class="metric-sub" style="color:{crit_col};">{crit_msg}</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Store cards
    df_store = run_query("""
        SELECT s.name as store, s.region, s.size,
               ROUND(AVG(i.days_of_supply),1) as avg_dos,
               ROUND(SUM(i.stock_value_cad),0) as stock_value,
               ROUND(SUM(CASE WHEN i.stock_status IN ('Low','Critical','Out of Stock') THEN 1 ELSE 0 END)*100.0/COUNT(*),1) as pct_low
        FROM inventory_snapshots i JOIN stores s ON i.store_id=s.store_id
        WHERE i.snapshot_date=(SELECT MAX(snapshot_date) FROM inventory_snapshots)
        GROUP BY s.store_id ORDER BY pct_low DESC
    """)

    st.markdown('<div class="sec-head"><div class="sec-title">Store inventory scorecard</div><div class="sec-badge">Latest week</div></div>', unsafe_allow_html=True)

    cards = '<div class="store-grid">'
    for _, r in df_store.iterrows():
        cls, tag_cls, tag_lbl, color = store_cls(r["pct_low"])
        cards += f"""
        <div class="store-card {cls}">
          <div class="store-name">{r['store']}</div>
          <div class="store-region">{r['region']} · {r['size']}</div>
          <span class="status-tag {tag_cls}">{tag_lbl}</span>
          <div class="store-pct" style="color:{color};">{r['pct_low']}%</div>
          <div class="store-pct-label">low stock rate</div>
          <div class="store-stat"><span class="store-stat-label">Days supply</span><span class="store-stat-val">{r['avg_dos']}d</span></div>
          <div class="store-stat"><span class="store-stat-label">Stock value</span><span class="store-stat-val">${int(r['stock_value']):,}</span></div>
        </div>"""
    cards += "</div>"

    worst = df_store.iloc[0]
    cards += f"""
    <div class="alert-strip">
      <div style="font-size:18px;flex-shrink:0;">🔴</div>
      <div>
        <div class="alert-title">Action required — {worst['store']}</div>
        <div class="alert-body">{worst['pct_low']}% of SKUs are low or critical — highest across the network.
        Average days of supply: {worst['avg_dos']} days. Immediate reorder review recommended for this location.</div>
      </div>
    </div>"""
    st.markdown(cards, unsafe_allow_html=True)

    # Charts
    col1, col2 = st.columns(2)
    CHART_STYLE = dict(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                       font_color="#94a3b8", margin=dict(l=0,r=0,t=10,b=0), height=280)

    with col1:
        st.markdown('<div class="sec-head"><div class="sec-title">Stock status by category</div></div>', unsafe_allow_html=True)
        df_cat = run_query("""
            SELECT c.name as category, i.stock_status, COUNT(*) as count
            FROM inventory_snapshots i
            JOIN products p ON i.product_id=p.product_id
            JOIN categories c ON p.category_id=c.category_id
            WHERE i.snapshot_date=(SELECT MAX(snapshot_date) FROM inventory_snapshots)
            GROUP BY category, i.stock_status
        """)
        fig = px.bar(df_cat, x="category", y="count", color="stock_status",
                     color_discrete_map={"Healthy":"#10b981","Overstock":"#14b8a6",
                                         "Low":"#f59e0b","Critical":"#ef4444","Out of Stock":"#7f1d1d"},
                     labels={"count":"SKUs","category":"","stock_status":"Status"})
        fig.update_layout(**CHART_STYLE, legend=dict(orientation="h",y=-0.3,font_color="#94a3b8"))
        fig.update_xaxes(gridcolor="rgba(255,255,255,0.05)",linecolor="rgba(255,255,255,0.08)")
        fig.update_yaxes(gridcolor="rgba(255,255,255,0.05)",linecolor="rgba(255,255,255,0.08)")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown('<div class="sec-head"><div class="sec-title">Days of supply vs target</div></div>', unsafe_allow_html=True)
        df_dos = run_query("""
            SELECT c.name as category, ROUND(AVG(i.days_of_supply),1) as avg_dos,
                   cat.target_days_supply as target
            FROM inventory_snapshots i
            JOIN products p ON i.product_id=p.product_id
            JOIN categories c ON p.category_id=c.category_id
            JOIN categories cat ON p.category_id=cat.category_id
            WHERE i.snapshot_date=(SELECT MAX(snapshot_date) FROM inventory_snapshots)
            GROUP BY category ORDER BY avg_dos
        """)
        colors = ["#10b981" if r["avg_dos"] >= r["target"] else "#f59e0b" for _, r in df_dos.iterrows()]
        fig2 = go.Figure()
        fig2.add_trace(go.Bar(x=df_dos["category"], y=df_dos["avg_dos"],
                               name="Actual", marker_color=colors, opacity=0.9))
        fig2.add_trace(go.Scatter(x=df_dos["category"], y=df_dos["target"], mode="markers",
                                   name="Target", marker=dict(color="#38bdf8",size=10,symbol="diamond")))
        fig2.update_layout(**CHART_STYLE, legend=dict(orientation="h",y=-0.3,font_color="#94a3b8"))
        fig2.update_xaxes(gridcolor="rgba(255,255,255,0.05)",linecolor="rgba(255,255,255,0.08)")
        fig2.update_yaxes(gridcolor="rgba(255,255,255,0.05)",linecolor="rgba(255,255,255,0.08)")
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<div class="sec-head"><div class="sec-title">Monthly low-stock rate trend</div><div class="sec-badge">Jan–Dec 2024</div></div>', unsafe_allow_html=True)
    df_trend = run_query("""
        SELECT m.month, c.name as category, m.pct_low_stock
        FROM monthly_category_summary m JOIN categories c ON m.category_id=c.category_id
        ORDER BY month
    """)
    fig3 = px.line(df_trend, x="month", y="pct_low_stock", color="category",
                   labels={"pct_low_stock":"Low stock %","month":"","category":"Category"})
    fig3.update_layout(**{**CHART_STYLE,"height":260},
                       legend=dict(orientation="h",y=-0.25,font_color="#94a3b8"))
    fig3.update_xaxes(gridcolor="rgba(255,255,255,0.05)")
    fig3.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
    st.plotly_chart(fig3, use_container_width=True)

    st.markdown("---")
    st.markdown('<div class="sec-head"><div class="sec-title">AI executive briefing</div><div class="sec-badge">Claude AI</div></div>', unsafe_allow_html=True)
    if st.button("Generate briefing", type="primary"):
        data = f"Low stock:{pct_low:.1f}% | Critical:{critical_ct} | Value:${total_value:,.0f}\n{df_store[['store','pct_low','avg_dos']].to_string(index=False)}"
        with st.spinner("Claude is writing your briefing..."):
            result = ask_claude("You are a senior retail inventory analyst. Write a 4-5 sentence executive briefing: overall network health, worst store and why, best store, one strategic recommendation. Be specific with numbers.", data, 400)
        st.markdown(f'<div class="ai-box"><div class="ai-label">✦ Claude AI</div><div class="ai-text">{result}</div></div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — RISK
# ═══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown("### ⚠️ Out-of-stock risk analysis")
    st.caption("Products ranked by urgency — sorted by days of supply remaining.")

    df_risk = run_query("""
        SELECT p.name as product, c.name as category, s.name as store, s.region,
               i.stock_units, i.days_of_supply, i.daily_sales_avg, i.stock_status, p.reorder_point
        FROM inventory_snapshots i
        JOIN products p ON i.product_id=p.product_id
        JOIN categories c ON p.category_id=c.category_id
        JOIN stores s ON i.store_id=s.store_id
        WHERE i.snapshot_date=(SELECT MAX(snapshot_date) FROM inventory_snapshots)
          AND i.stock_status IN ('Low','Critical','Out of Stock')
        ORDER BY i.days_of_supply ASC LIMIT 50
    """)

    if len(df_risk) > 0:
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("At-risk SKUs", len(df_risk))
        c2.metric("Avg days supply", f"{df_risk['days_of_supply'].mean():.1f}d")
        c3.metric("Stores affected", df_risk['store'].nunique())
        c4.metric("Categories affected", df_risk['category'].nunique())
        st.markdown("---")

        # Top 6 risk cards
        st.markdown('<div class="sec-head"><div class="sec-title">Highest urgency items</div><div class="sec-badge">Top 6</div></div>', unsafe_allow_html=True)
        cards = '<div class="risk-row">'
        for _, r in df_risk.head(6).iterrows():
            cls = "crit" if r["stock_status"] in ["Critical","Out of Stock"] else "low"
            color = "#f87171" if cls=="crit" else "#fbbf24"
            tag = f'<span class="status-tag {"tag-red" if cls=="crit" else "tag-amber"}">{r["stock_status"]}</span>'
            cards += f"""
            <div class="risk-card {cls}">
              <div class="risk-product">{r['product']}</div>
              <div class="risk-meta">{r['store']} · {r['category']}</div>
              <div class="risk-days" style="color:{color};">{r['days_of_supply']:.1f}d</div>
              <div class="risk-days-label">days of supply left</div>
              <div style="margin-top:8px;">{tag}</div>
              <div style="font-size:11px;color:rgba(255,255,255,0.35);margin-top:6px;">{int(r['stock_units'])} units · ${r['daily_sales_avg']:.1f} avg daily sales</div>
            </div>"""
        cards += "</div>"
        st.markdown(cards, unsafe_allow_html=True)

        # Scatter
        fig_r = px.scatter(df_risk, x="days_of_supply", y="daily_sales_avg",
                           color="stock_status", size="stock_units",
                           hover_data=["product","store","category"],
                           color_discrete_map={"Low":"#f59e0b","Critical":"#ef4444","Out of Stock":"#7f1d1d"},
                           labels={"days_of_supply":"Days of supply","daily_sales_avg":"Daily avg sales","stock_status":"Status"})
        fig_r.add_vline(x=7, line_dash="dash", line_color="rgba(255,255,255,0.2)",
                        annotation_text="7-day line", annotation_font_color="rgba(255,255,255,0.4)")
        fig_r.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                            font_color="#94a3b8", height=300, margin=dict(l=0,r=0,t=10,b=0))
        fig_r.update_xaxes(gridcolor="rgba(255,255,255,0.05)")
        fig_r.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
        st.plotly_chart(fig_r, use_container_width=True)
        st.caption("Items left of the 7-day line require immediate reorder action.")

        if st.button("AI: prioritise risks and recommend actions", type="primary"):
            with st.spinner("Analysing..."):
                result = ask_claude(
                    "You are a senior retail inventory analyst. Review these at-risk products. Write 3-4 sentences on the most urgent issues and specific reorder actions. Be direct.",
                    df_risk.head(12).to_string(index=False), 350)
            st.markdown(f'<div class="ai-box"><div class="ai-label">✦ Claude AI</div><div class="ai-text">{result}</div></div>', unsafe_allow_html=True)

        st.markdown("---")
        st.dataframe(df_risk[["product","category","store","stock_units","days_of_supply","stock_status"]],
                     use_container_width=True, hide_index=True)
    else:
        st.success("✅ No critical stock issues in current snapshot.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 — AI QUERY
# ═══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("### 🤖 Ask your inventory data anything")
    st.caption("Plain English → SQL → plain English insight. Powered by Claude.")

    examples = [
        "Which store has the lowest days of supply?",
        "Top 5 products at risk of stocking out?",
        "Compare turnover rates across categories",
        "Which category has the most reorder events?",
        "Out-of-stock products in Atlantic region?",
    ]
    cols = st.columns(5)
    for i, q in enumerate(examples):
        if cols[i].button(q, key=f"ex_{i}"):
            st.session_state["inv_q"] = q

    question = st.text_input("Your question", value=st.session_state.get("inv_q",""),
                              placeholder="e.g. Which store has the most low-stock products this week?")
    if st.button("Run →", type="primary") and question:
        with st.spinner("Converting to SQL..."):
            sql = nl_to_sql(question)
        with st.expander("View generated SQL"):
            st.code(sql, language="sql")
        try:
            df_r = run_query(sql)
            st.dataframe(df_r, use_container_width=True)
            with st.spinner("Generating insight..."):
                insight = ask_claude(
                    "Senior retail inventory analyst. Write 2-3 sentences of plain-English insight. Be specific with numbers.",
                    f"Question: {question}\nResults:\n{df_r.head(10).to_string(index=False)}", 250)
            st.markdown(f'<div class="ai-box"><div class="ai-label">✦ Claude AI</div><div class="ai-text">{insight}</div></div>', unsafe_allow_html=True)
        except Exception as e:
            st.error(f"SQL error: {e}")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4 — REORDER MEMO
# ═══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown("### 📋 Reorder recommendation assistant")
    st.caption("Describe an inventory situation — Claude writes a formatted reorder memo.")

    examples_r = {
        "Grocery low stock": "Halifax Dartmouth store has critically low grocery stock. Dairy and bread are under 3 days supply. Lead time is 3 days.",
        "Electronics overstock": "Toronto Downtown has 90+ days supply on Smart Watches and Bluetooth Speakers. Holiday season ended, demand dropped.",
        "Pharmacy critical": "Three Ontario stores are critically low on Ibuprofen and Vitamin D. 2-day lead time. High-frequency purchase items.",
    }
    c1,c2,c3 = st.columns(3)
    for i,(label,text) in enumerate(examples_r.items()):
        if [c1,c2,c3][i].button(label, key=f"ro_{i}"):
            st.session_state["ro_input"] = text

    situation = st.text_area("Describe the inventory situation",
                              value=st.session_state.get("ro_input",""),
                              height=130,
                              placeholder="Describe the stock situation, affected products, store, lead times...")
    if st.button("Generate reorder memo →", type="primary") and situation:
        with st.spinner("Claude is writing your memo..."):
            memo = ask_claude("""Senior retail inventory manager writing a reorder recommendation memo.
Format:
- Situation Summary
- Urgency Level (Critical / High / Medium)
- Recommended Actions (numbered)
- Quantities to Order
- Expected Timeline
Be specific and operational. Max 300 words.""", situation, 500)
        st.markdown(f'<div class="ai-box"><div class="ai-label">✦ Claude AI — Reorder Memo</div><div class="ai-text">{memo}</div></div>', unsafe_allow_html=True)
        st.download_button("⬇️ Download memo (.txt)", memo, file_name="reorder_memo.txt")
