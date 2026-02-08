from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import mysql.connector
from supabase import create_client
import threading
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'poppinos_secret_key'

# ==========================================
# CONFIGURATION
# ==========================================
URL = "https://etmtbnordatnsbuqtyrv.supabase.co".strip()
KEY = "sb_publishable_s29dUqDYl_5VemjOP9fg3Q_ps7qnAbQ".strip()
supabase = create_client(URL, KEY)

MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "984224Letmep@ss", 
    "database": "poppinos_db"
}

def get_db_conn():
    return mysql.connector.connect(**MYSQL_CONFIG)

# --- AUTHENTICATION ---
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = request.form['username']
        pw = request.form['password']
        conn = get_db_conn(); cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s AND password = %s", (user, pw))
        account = cursor.fetchone()
        conn.close()

        if account:
            session['role'] = account['role']
            session['user'] = account['username']
            return redirect(url_for('admin' if account['role'] == 'admin' else 'pos'))
        return "Invalid Credentials", 401
    return render_template('login.html')

# --- ADMIN: INVENTORY MANAGEMENT (MERGED & FIXED) ---
@app.route('/admin/inventory', methods=['GET', 'POST'])
def manage_inventory():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    conn = get_db_conn(); cursor = conn.cursor(dictionary=True)

    # 1. Handle POST Actions (Update/Add/Remove)
    if request.method == 'POST':
        action = request.form.get('action')
        name = request.form.get('name')
        if action == 'update':
            price = request.form.get('price')
            stock = request.form.get('stock')
            cursor.execute("UPDATE inventory SET Price = %s, Stock = %s WHERE Name = %s", (price, stock, name))
        elif action == 'add':
            price = request.form.get('price')
            stock = request.form.get('stock')
            barcode = request.form.get('barcode')
            cursor.execute("INSERT INTO inventory (Name, Price, Stock, Barcode) VALUES (%s, %s, %s, %s)", (name, price, stock, barcode))
        elif action == 'remove':
            cursor.execute("DELETE FROM inventory WHERE Name = %s", (name,))
        conn.commit()

    # 2. Handle Search Query
    search_query = request.args.get('search', '')

    # 3. Fetch Reports (Best Sellers)
    cursor.execute("SELECT item_name, SUM(qty) as total_sold, SUM(total) as revenue FROM offline_queue GROUP BY item_name ORDER BY total_sold DESC LIMIT 10")
    reports = cursor.fetchall()

    # 4. Fetch Inventory Items (Filtered or Limited)
    if search_query:
        cursor.execute("SELECT * FROM inventory WHERE Name LIKE %s ORDER BY Name ASC", (f'%{search_query}%',))
    else:
        cursor.execute("SELECT * FROM inventory ORDER BY Name ASC LIMIT 100")
        
    items = cursor.fetchall()
    conn.close()
    return render_template('manage_inventory.html', items=items, reports=reports, search_query=search_query)

# --- API: POS SEARCH & BARCODE ---
@app.route('/api/search_inventory')
def search_inventory():
    query = request.args.get('q', '')
    conn = get_db_conn(); cursor = conn.cursor(dictionary=True)
    if query == "":
        cursor.execute("SELECT Name, Price, Stock FROM inventory ORDER BY Name ASC LIMIT 100")
    else:
        cursor.execute("SELECT Name, Price, Stock FROM inventory WHERE Name LIKE %s LIMIT 50", (f'%{query}%',))
    results = cursor.fetchall()
    conn.close()
    return jsonify(results)

@app.route('/api/get_product/<barcode>')
def get_product(barcode):
    conn = get_db_conn(); cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT Name, Price FROM inventory WHERE Barcode = %s", (barcode,))
    item = cursor.fetchone()
    conn.close()
    return jsonify(item) if item else jsonify(None)

# --- POS & CHECKOUT ---
@app.route('/pos')
def pos():
    if 'role' not in session: return redirect(url_for('login'))
    return render_template('pos.html')

@app.route('/api/checkout', methods=['POST'])
def checkout():
    data = request.json
    items = data['items']
    payment = data['payment']
    try:
        conn = get_db_conn(); cursor = conn.cursor()
        for item in items:
            cursor.execute("INSERT INTO offline_queue (item_name, qty, total, payment) VALUES (%s, %s, %s, %s)",
                           (item['name'], item['qty'], item['total'], payment))
            cursor.execute("UPDATE inventory SET Stock = Stock - %s WHERE Name = %s", (item['qty'], item['name']))
        conn.commit(); conn.close()
        threading.Thread(target=sync_to_cloud).start()
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# --- ADMIN DASHBOARD ---
@app.route('/admin')
def admin():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    
    # Get filter parameters
    date_filter = request.args.get('date', '')
    search_query = request.args.get('search', '')
    
    conn = get_db_conn(); cursor = conn.cursor(dictionary=True)
    
    # Base Query for Sales
    query = "SELECT * FROM offline_queue WHERE 1=1"
    params = []
    
    if date_filter:
        query += " AND DATE(created_at) = %s"
        params.append(date_filter)
    
    if search_query:
        query += " AND item_name LIKE %s"
        params.append(f'%{search_query}%')
        
    query += " ORDER BY created_at DESC LIMIT 100"
    
    cursor.execute(query, params)
    sales = cursor.fetchall()
    
    # Get inventory for the "Low Stock" KPI
    cursor.execute("SELECT Name, Price, Stock FROM inventory")
    inventory = cursor.fetchall()
    
    conn.close()
    return render_template('admin.html', sales=sales, inventory=inventory, 
                           date_filter=date_filter, search_query=search_query)


# --- STAFF MANAGEMENT ---
@app.route('/admin/staff', methods=['GET', 'POST'])
def manage_staff():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    conn = get_db_conn(); cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        action = request.form.get('action')
        username = request.form.get('username')
        if action == 'add':
            pw = request.form.get('password'); role = request.form.get('role'); full_name = request.form.get('full_name')
            cursor.execute("INSERT INTO users (username, password, role, full_name) VALUES (%s, %s, %s, %s)", (username, pw, role, full_name))
        elif action == 'remove':
            cursor.execute("DELETE FROM users WHERE username = %s", (username,))
        conn.commit()
    cursor.execute("SELECT username, role, full_name FROM users"); staff = cursor.fetchall(); conn.close()
    return render_template('manage_staff.html', staff=staff)

# --- CLOUD SYNC ---
def sync_to_cloud():
    try:
        conn = get_db_conn(); cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM offline_queue WHERE synced = 0")
        unsynced = cursor.fetchall()
        for rec in unsynced:
            supabase.table("sales_cloud").insert({
                "item_name": rec['item_name'], "quantity": rec['qty'],
                "total_price": float(rec['total']), "payment_method": rec['payment']
            }).execute()
            up_cur = conn.cursor()
            up_cur.execute("UPDATE offline_queue SET synced = 1 WHERE id = %s", (rec['id'],))
            conn.commit(); up_cur.close()
        conn.close()
    except Exception as e:
        print(f"Cloud Sync Error: {e}")

if __name__ == '__main__':
    # '0.0.0.0' makes the server accessible on the local network
    app.run(host='0.0.0.0', debug=True, port=5000)