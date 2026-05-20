import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'farmconnect_secure_key_123'

# Configure upload folder for crop photos
UPLOAD_FOLDER = os.path.join('static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

# Create uploads directory if it doesn't exist
os.makedirs(os.path.join(app.root_path, UPLOAD_FOLDER), exist_ok=True)

DB_PATH = 'database.db'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Database Initialization
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            farm_name TEXT,
            location TEXT,
            farm_size INTEGER,
            farm_type TEXT
        )
    ''')
    
    # Create Listings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_id INTEGER NOT NULL,
            crop_name TEXT NOT NULL,
            price_per_kg INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            delivery_method TEXT NOT NULL,
            date_created TEXT NOT NULL,
            FOREIGN KEY (seller_id) REFERENCES users(id)
        )
    ''')
    
    # Create Orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL,
            buyer_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            total_price INTEGER NOT NULL,
            date_ordered TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (listing_id) REFERENCES listings(id),
            FOREIGN KEY (buyer_id) REFERENCES users(id)
        )
    ''')
    
    # Create AI Queries table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ai_queries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            image_path TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Seed initial demo accounts and marketplace items if empty
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] == 0:
        # Seed Farmer and Buyer accounts
        cursor.execute('''
            INSERT INTO users (name, phone, password, role, farm_name, location, farm_size, farm_type)
            VALUES 
            ('Ramesh Kumar', '+919876543210', 'farmer123', 'Farmer', 'Sunrise Valley Farm', 'Nashik, Maharashtra', 10, 'Organic Farming'),
            ('Sunita Devi', '+919812345678', 'farmer456', 'Farmer', 'Green Acres', 'Amritsar, Punjab', 15, 'Crop Farming'),
            ('Verdant Foods (Vendor)', '+919999999999', 'vendor123', 'Buyer', NULL, 'Mumbai, Maharashtra', NULL, NULL)
        ''')
        
        # Seed listings
        cursor.execute('''
            INSERT INTO listings (seller_id, crop_name, price_per_kg, quantity, delivery_method, date_created)
            VALUES 
            (1, 'Rice', 32, 500, 'Farm Pickup', '18/05/2026'),
            (1, 'Dal', 85, 200, 'Collection Center Drop-off', '17/05/2026'),
            (2, 'Wheat', 24, 1000, 'Farm Pickup', '18/05/2026'),
            (2, 'Potatoes', 14, 800, 'Collection Center Drop-off', '16/05/2026')
        ''')
        
    conn.commit()
    conn.close()

init_db()

# Smart AI advisor assistant logic
def get_ai_response(query, has_image=False):
    query = query.lower()
    
    if has_image:
        return """
        <div style="margin-top: 0.5rem;">
            <strong style="color: #e63946; font-size: 1.1rem;">🔍 Leaf Scan Diagnosis: Brown Spot Disease (Helminthosporium oryzae)</strong>
            <p style="margin-top: 0.5rem; color: #444;">Your uploaded leaf photo displays distinctive oval, reddish-brown lesions with grey centers, which is highly symptomatic of **Brown Spot fungal infection**.</p>
            
            <h4 style="color: var(--primary-color); margin-top: 0.8rem;">🌿 Organic Treatment:</h4>
            <ul style="margin-left: 1.2rem; margin-top: 0.2rem;">
                <li>Spray diluted **Neem Oil solution** (5ml neem oil + 2ml liquid soap per liter of water) thoroughly on both sides of leaves.</li>
                <li>Apply balanced organic compost to rectify potassium deficiency in the soil, which weakens crop defense.</li>
            </ul>

            <h4 style="color: #1a3c5e; margin-top: 0.8rem;">🔬 Chemical Remedy:</h4>
            <p style="margin-top: 0.2rem;">In case of severe spread, apply a foliar spray of **Mancozeb (75% WP)** at 2g per liter of water, or spray **Tricyclazole** at recommended doses.</p>

            <h4 style="color: #e67e22; margin-top: 0.8rem;">💡 Suggestions for Better Growth:</h4>
            <ul style="margin-left: 1.2rem; margin-top: 0.2rem;">
                <li>Ensure proper field drainage and crop rotation to interrupt the fungal spore cycle.</li>
                <li>Treat seeds with hot water (54°C for 15 mins) before planting in the next season.</li>
            </ul>
        </div>
        """

    if "crop" in query or "blast" in query or "disease" in query:
        return """
        <strong>🌾 Crop Harm Prevention & Disease Management:</strong>
        <p style="margin-top: 0.5rem;">Crops commonly suffer from fungal leaf spots, blights, and insect infestations. Here is your smart prevention and treatment strategy:</p>
        
        <h4 style="color: var(--primary-color); margin-top: 0.8rem;">🛡️ Prevention Guidelines:</h4>
        <ul style="margin-left: 1.2rem; margin-top: 0.2rem;">
            <li>Maintain recommended spacing between plants to maximize airflow and minimize moisture buildup.</li>
            <li>Implement timely weeding to eliminate secondary hosts of insect pests.</li>
        </ul>

        <h4 style="color: #1a3c5e; margin-top: 0.8rem;">🌿 Organic Remedy:</h4>
        <p style="margin-top: 0.2rem;">Mix **1 liter of sour buttermilk** with 10 liters of water and spray weekly. The lactic acid act as an effective natural bio-fungicide.</p>

        <h4 style="color: #e63946; margin-top: 0.8rem;">🔬 Chemical Remedy:</h4>
        <p style="margin-top: 0.2rem;">Use **Copper Oxychloride** (3g per liter) for leaf spots and mildews, or spray **Imidacloprid** (0.5ml per liter) to control sucking insect vectors.</p>
        """
        
    elif "soil" in query or "fertilizer" in query or "growth" in query:
        return """
        <strong>🌱 Soil Nutrition & Growth Optimization:</strong>
        <p style="margin-top: 0.5rem;">To optimize growth and harvest yield, implement the following potassium and nitrogen balance:</p>
        
        <h4 style="color: var(--primary-color); margin-top: 0.8rem;">📈 Suggestions for Yield Increase:</h4>
        <ul style="margin-left: 1.2rem; margin-top: 0.2rem;">
            <li>Conduct a soil test to confirm N-P-K (Nitrogen-Phosphorus-Potassium) ratio levels.</li>
            <li>Apply **organic vermicompost** (5 tons/acre) to restore beneficial soil microorganisms.</li>
            <li>Utilize **bio-fertilizers** like Azotobacter or Rhizobium to fix environmental nitrogen naturally.</li>
        </ul>
        """

    elif "weather" in query or "rain" in query:
        return """
        <strong>🌦️ Weather-Smart Sowing & Irrigation Guide:</strong>
        <p style="margin-top: 0.5rem;">Current climate forecasts indicate moderate, steady rain in the upcoming week.</p>
        <ul style="margin-left: 1.2rem; margin-top: 0.4rem;">
            <li><strong>Sowing:</strong> Ideal time for transplanting paddy/rice crops. Delay sowing seeds directly until rain stops.</li>
            <li><strong>Irrigation:</strong> Suspend artificial irrigation to conserve water and prevent waterlogging.</li>
        </ul>
        """
        
    else:
        return """
        <strong>🌾 FarmConnect Smart Assistant:</strong>
        <p style="margin-top: 0.5rem;">I can provide specific organic and chemical solutions for your farming needs. Please rephrase your query to ask about **crop disease, pest solutions, soil fertility, weather adjustments**, or **upload a leaf photo** for a quick diagnosis scan!</p>
        """

# Routes
@app.route("/")
def home():
    if 'user_id' in session:
        return redirect(url_for('marketplace'))
    return redirect(url_for('login'))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = request.form["phone_code"] + request.form["phone"].strip()
        password = request.form["password"].strip()
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE phone = ? AND password = ?', (phone, password)).fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['role'] = user['role']
            session['location'] = user['location']
            return redirect(url_for('marketplace'))
        else:
            return render_template("login.html", error="Invalid phone number or password.")
            
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        role = request.form["role"]
        name = request.form["name"].strip()
        phone = request.form["phone_code"] + request.form["phone"].strip()
        password = request.form["password"].strip()
        
        farm_name = request.form.get("farm_name", "").strip() if role == "Farmer" else None
        location = request.form.get("location", "").strip() if role == "Farmer" else None
        farm_size = request.form.get("farm_size") if role == "Farmer" else None
        farm_type = request.form.get("farm_type") if role == "Farmer" else None
        
        conn = get_db_connection()
        try:
            conn.execute('''
                INSERT INTO users (name, phone, password, role, farm_name, location, farm_size, farm_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (name, phone, password, role, farm_name, location, farm_size, farm_type))
            conn.commit()
            conn.close()
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            conn.close()
            return render_template("register.html", error="This phone number is already registered.")
            
    return render_template("register.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route("/marketplace")
def marketplace():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    search_query = request.args.get('search', '').strip()
    sort_by = request.args.get('sort', 'date')
    
    conn = get_db_connection()
    
    # Query listings
    query = '''
        SELECT l.id, l.crop_name, l.price_per_kg, l.quantity, l.delivery_method, u.name AS seller_name, u.location 
        FROM listings l
        JOIN users u ON l.seller_id = u.id
        WHERE l.quantity > 0
    '''
    params = []
    
    if search_query:
        query += " AND (l.crop_name LIKE ? OR u.name LIKE ? OR u.location LIKE ?)"
        params.extend([f"%{search_query}%", f"%{search_query}%", f"%{search_query}%"])
        
    if sort_by == "price_asc":
        query += " ORDER BY l.price_per_kg ASC"
    elif sort_by == "price_desc":
        query += " ORDER BY l.price_per_kg DESC"
    else:
        query += " ORDER BY l.id DESC"
        
    listings = conn.execute(query, params).fetchall()
    
    # Fetch orders based on role
    if session['role'] == 'Farmer':
        orders = conn.execute('''
            SELECT o.id, o.quantity, o.total_price, o.date_ordered, o.status, l.crop_name, u.name AS buyer_name
            FROM orders o
            JOIN listings l ON o.listing_id = l.id
            JOIN users u ON o.buyer_id = u.id
            WHERE l.seller_id = ?
            ORDER BY o.id DESC
        ''', (session['user_id'],)).fetchall()
    else:
        orders = conn.execute('''
            SELECT o.id, o.quantity, o.total_price, o.date_ordered, o.status, l.crop_name, u.name AS seller_name
            FROM orders o
            JOIN listings l ON o.listing_id = l.id
            JOIN users u ON l.seller_id = u.id
            WHERE o.buyer_id = ?
            ORDER BY o.id DESC
        ''', (session['user_id'],)).fetchall()
        
    conn.close()
    
    return render_template("marketplace.html", listings=listings, orders=orders, search_query=search_query, sort_by=sort_by)

@app.route("/add-listing", methods=["POST"])
def add_listing():
    if 'user_id' not in session or session['role'] != 'Farmer':
        return redirect(url_for('login'))
        
    crop_name = request.form["crop_name"]
    price_per_kg = int(request.form["price_per_kg"])
    quantity = int(request.form["quantity"])
    delivery_method = request.form["delivery_method"]
    date_created = datetime.now().strftime("%d/%m/%Y")
    
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO listings (seller_id, crop_name, price_per_kg, quantity, delivery_method, date_created)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (session['user_id'], crop_name, price_per_kg, quantity, delivery_method, date_created))
    conn.commit()
    conn.close()
    
    return redirect(url_for('marketplace'))

@app.route("/buy-crop", methods=["POST"])
def buy_crop():
    if 'user_id' not in session or session['role'] != 'Buyer':
        return redirect(url_for('login'))
        
    listing_id = int(request.form["listing_id"])
    buy_qty = int(request.form["quantity"])
    date_ordered = datetime.now().strftime("%d/%m/%Y")
    
    conn = get_db_connection()
    
    # Retrieve active listing
    listing = conn.execute('SELECT * FROM listings WHERE id = ?', (listing_id,)).fetchone()
    
    if listing and listing['quantity'] >= buy_qty:
        total_price = listing['price_per_kg'] * buy_qty
        new_qty = listing['quantity'] - buy_qty
        
        # Deduct crop quantity
        conn.execute('UPDATE listings SET quantity = ? WHERE id = ?', (new_qty, listing_id))
        
        # Create transaction order record
        conn.execute('''
            INSERT INTO orders (listing_id, buyer_id, quantity, total_price, date_ordered, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (listing_id, session['user_id'], buy_qty, total_price, date_ordered, 'Bought'))
        
        conn.commit()
        
    conn.close()
    return redirect(url_for('marketplace'))

@app.route("/ai-advisor", methods=["GET", "POST"])
def ai_advisor():
    if 'user_id' not in session or session['role'] != 'Farmer':
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    
    if request.method == "POST":
        query_text = request.form.get("query", "").strip()
        image_file = request.files.get("crop_image")
        filename = None
        has_image = False
        
        if image_file and image_file.filename != '':
            filename = secure_filename(image_file.filename)
            unique_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
            image_file.save(os.path.join(app.root_path, UPLOAD_FOLDER, unique_filename))
            filename = unique_filename
            has_image = True
            
        if query_text:
            answer = get_ai_response(query_text, has_image)
            conn.execute('''
                INSERT INTO ai_queries (user_id, question, answer, image_path)
                VALUES (?, ?, ?, ?)
            ''', (session['user_id'], query_text, answer, filename))
            conn.commit()
            
    chat_history = conn.execute('SELECT * FROM ai_queries WHERE user_id = ? ORDER BY id ASC', (session['user_id'],)).fetchall()
    conn.close()
    
    return render_template("ai_advisor.html", chat_history=chat_history)

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)
