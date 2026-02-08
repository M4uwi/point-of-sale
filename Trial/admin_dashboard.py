import streamlit as st
import mysql.connector
import pandas as pd
import plotly.express as px
from datetime import datetime

# Page Config (Black & Orange Theme style)
st.set_page_config(page_title="Poppinos Admin", layout="wide")

# Custom CSS for Orange Accents
st.markdown("""
    <style>
    .stApp { background-color: #0a0a0a; color: white; }
    .stButton>button { background-color: #FF8C00; color: black; border-radius: 10px; font-weight: bold; }
    .stTextInput>div>div>input { background-color: #1a1a1a; color: white; border-color: #333; }
    </style>
    """, unsafe_allow_html=True)

# Database Connection
def get_db_conn():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="984224Letmep@ss",
        database="poppinos_db"
    )

# --- SIDEBAR NAVIGATION ---
st.sidebar.image("static/logo.png", width=150)
st.sidebar.title("Poppinos Management")
page = st.sidebar.radio("Navigate", ["📊 Sales Analytics", "📦 Inventory Control", "☁️ Cloud Sync Status"])

# --- PAGE 1: SALES ANALYTICS ---
if page == "📊 Sales Analytics":
    st.title("Business Intelligence")
    
    conn = get_db_conn()
    df_sales = pd.read_sql("SELECT * FROM offline_queue", conn)
    conn.close()

    # Filters
    col1, col2 = st.columns(2)
    with col1:
        date_range = st.date_input("Filter by Date", [])
    with col2:
        search = st.text_input("Search Item Name")

    # Metrics
    total_rev = df_sales['total'].sum()
    total_qty = df_sales['qty'].sum()
    st.columns(3)[0].metric("Total Revenue", f"KES {total_rev:,.2f}")
    st.columns(3)[1].metric("Bottles Sold", int(total_qty))

    # Chart: Sales over Time
    fig = px.line(df_sales, x='created_at', y='total', title="Revenue Stream", template="plotly_dark", color_discrete_sequence=['#FF8C00'])
    st.plotly_chart(fig, use_container_width=True)

# --- PAGE 2: INVENTORY CONTROL (SEARCH & UPDATE) ---
elif page == "📦 Inventory Control":
    st.title("Stock Management")
    
    search_term = st.text_input("🔍 Search Inventory (e.g. 'Heineken' or '3358...')")
    
    conn = get_db_conn()
    query = "SELECT Name, Barcode, Price, Stock, Category FROM inventory"
    if search_term:
        query += f" WHERE Name LIKE '%{search_term}%' OR Barcode LIKE '%{search_term}%'"
    
    df_inv = pd.read_sql(query, conn)
    
    # Display Editable Dataframe
    st.write(f"Found {len(df_inv)} items")
    edited_df = st.data_editor(df_inv, num_rows="dynamic", use_container_width=True)

    if st.button("💾 Save All Changes to Database"):
        # Logic to sync edited_df back to MySQL
        cursor = conn.cursor()
        for index, row in edited_df.iterrows():
            cursor.execute("UPDATE inventory SET Price=%s, Stock=%s WHERE Name=%s", 
                           (row['Price'], row['Stock'], row['Name']))
        conn.commit()
        st.success("Database Updated Successfully!")
    conn.close()