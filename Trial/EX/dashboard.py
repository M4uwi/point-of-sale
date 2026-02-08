import streamlit as st
import pandas as pd
import plotly.express as px
from supabase import create_client
from streamlit_autorefresh import st_autorefresh


# 1. Initialize Supabase
supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

# 2. Page Config & Theme Setup
st.set_page_config(page_title="Poppinos Sale Dashboard", layout="wide")

# Custom CSS for Black & Orange Theme
st.markdown("""
    <style>
    .stApp { background-color: #121212; color: white; }
    h1, h2, h3 { color: #F39C12 !important; }
    .stMetric { background-color: #1E1E1E; padding: 15px; border-radius: 10px; border: 1px solid #333; }
    [data-testid="stMetricValue"] { color: #F39C12 !important; }
    [data-testid="stMetricLabel"] { color: #B3B3B3 !important; }
    .stDataFrame { border: 1px solid #F39C12; border-radius: 5px; }
    </style>
    """, unsafe_allow_html=True)

# 3. SET AUTO-REFRESH (Every 2000 milliseconds = 2 seconds)
count = st_autorefresh(interval=10000, limit=None, key="fizzbuzzcounter")

# --- HEADER ---
col_logo, col_text = st.columns([1, 5])
with col_logo:
    try:
        st.image("Pi7_download.png", width=120)
    except:
        st.title("🍷")

with col_text:
    st.title("POPPINOS SALES DASHBOARD")
    # st.write(f"🔄 Last Update Cycle: {count}")

# --- DATA FETCHING ---
sales_data = supabase.table("sales_cloud").select("*").order("created_at", desc=True).execute().data
items_data = supabase.table("items").select("*").execute().data

df_sales = pd.DataFrame(sales_data)
df_items = pd.DataFrame(items_data)

# --- METRICS ---
st.divider()
m1, m2, m3 = st.columns(3)

if not df_sales.empty:
    total_rev = df_sales['total_price'].sum()
    m1.metric("TOTAL REVENUE", f"KES {total_rev:,.2f}")
    m2.metric("TOTAL SALES", len(df_sales))
else:
    m1.metric("TOTAL REVENUE", "KES 0.00")
    m2.metric("TOTAL SALES", "0")

if not df_items.empty:
    low_stock = len(df_items[df_items['stock_quantity'] < 10])
    m3.metric("LOW STOCK ITEMS", low_stock)

# --- VISUAL ANALYTICS ---
if not df_sales.empty:
    col_chart, col_inv = st.columns([2, 1])
    
    with col_chart:
        st.subheader("REVENUE BY PRODUCT")
        fig = px.bar(df_sales, x='item_name', y='total_price', color='payment_method',
                     labels={'item_name': 'PRODUCT', 'total_price': 'TOTAL KES'},
                     template="plotly_dark", color_discrete_sequence=["#F39C12", "#E67E22", "#D35400"])
        fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig, use_container_width=True)

    with col_inv:
        st.subheader("INVENTORY STATUS")
        if not df_items.empty:
            st.dataframe(df_items[['name', 'stock_quantity']].sort_values(by='stock_quantity'), 
                         use_container_width=True, hide_index=True)

    # --- DETAILED SALES LOG ---
    st.divider()
    st.subheader("📝 RECENT SALES LOG")
    df_sales['date_time'] = pd.to_datetime(df_sales['created_at']).dt.strftime('%Y-%m-%d %H:%M')
    sales_log = df_sales[['date_time', 'item_name', 'quantity', 'total_price', 'payment_method']]
    sales_log.columns = ['DATE/TIME', 'PRODUCT NAME', 'QTY', 'AMOUNT (KES)', 'PAYMENT MODE']
    st.dataframe(sales_log, use_container_width=True, hide_index=True)
else:
    st.info("No data detected. Perform a sale in the POS to see updates.")