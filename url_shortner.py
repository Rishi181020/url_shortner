import sqlite3
import string
import random
from flask import Flask,request,redirect,jsonify,render_template_string,g

DATABASE = 'url.db'
SHORT_CODE_LENGTH = 6
BASE_URL = 'http://127.0.0.1:5000/'

app = Flask(__name__)

def getdb():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory =  sqlite3.Row
    return g.db

def close_db(exception):
    db = g.pop('db',None)
    if db is not None:
        db.close()
        
def init_db():
    with app.app_context():
        db = getdb()
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            long_url TEXT NOT NULL,
            short_code TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        db.execute(create_table_sql)
        db.commit()
        print("Database Created")

def generate_short_code(length=SHORT_CODE_LENGTH):
    characters = string.ascii_letters+string.digits
    while True:
        short_code = ''.join(random.choices(characters,k=length))
        db = getdb()
        cursor = db.execute("SELECT id FROM links WHERE short_code = ?", (short_code,
                                                                          ))
        if not cursor.fetchone():
            return short_code

def is_valid_url(url):
    return url.startswith('http://') or url.startswith('https://')


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Python URL Shortener</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; }
    </style>
</head>
<body class="bg-gray-100 flex items-center justify-center min-h-screen">
    <div class="bg-white p-8 md:p-12 rounded-xl shadow-lg w-full max-w-lg">
        <h1 class="text-3xl font-bold text-center text-gray-800 mb-6">URL Shortener</h1>
        
        <form action="/shorten" method="POST" class="space-y-4">
            <div>
                <label for="url" class="block text-sm font-medium text-gray-700 mb-1">Enter your long URL:</label>
                <input type="url" id="url" name="url" 
                       class="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition" 
                       placeholder="https://www.example.com/..." required>
            </div>
            <button type="submit" 
                    class="w-full bg-blue-600 text-white font-semibold py-3 px-4 rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 transition duration-200">
                Shorten!
            </button>
        </form>
        
        {% if short_url %}
        <div class="mt-8 p-4 bg-blue-50 border border-blue-200 rounded-lg text-center">
            <p class="text-gray-700">Your shortened URL:</p>
            <a href="{{ short_url }}" target="_blank" 
               class="text-blue-600 font-medium text-lg break-all hover:underline">{{ short_url }}</a>
        </div>
        {% endif %}
        
        {% if error %}
        <div class="mt-8 p-4 bg-red-50 border border-red-200 rounded-lg text-center">
            <p class="text-red-700 font-medium">{{ error }}</p>
        </div>
        {% endif %}
    </div>
</body>
</html>
"""

@app.route('/',methods=['GET'])
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/shorten',methods=['POST'])
def shorten_url():
    if not request.form['url']:
        return render_template_string(HTML_TEMPLATE, error="No URL provided."), 400
    else:    
        long_url=request.form['url']
        if not is_valid_url(long_url):
            return render_template_string(HTML_TEMPLATE, error="Invalid URL. Must start with http:// or https://"), 400
        print("goes here")
        db = getdb()
        cursor = db.execute("SELECT short_code FROM links WHERE long_url = ?",(long_url,))
        existing = cursor.fetchone()
        if existing:
            short_code = existing['short_code']
            short_url = f"{BASE_URL}{short_code}"
            return render_template_string(HTML_TEMPLATE,short_url=short_url), 200
        else:
            short_code = generate_short_code()
            
            try:
                db.execute("Insert into links (long_url,short_code) values (?,?)",(long_url,short_code,))
                db.commit()
            except sqlite3.IntegrityError:
                return render_template_string(HTML_TEMPLATE,error="An error occurred. Please try again."), 500
    
@app.route('/<short_code>',methods=['GET'])
def redirect_url(short_code):
    print(f"\n[DEBUG] redirect_to_url() CALLED with short_code: '{short_code}'")
    db = getdb()
    cursor = db.execute("select long_url from links where short_code = ?",(short_code,))
    link = cursor.fetchone()
    if link:
        long_url = link['long_url']
        return redirect(location=long_url,code=302)
    else:
        return render_template_string(HTML_TEMPLATE, error="Short URL not found."), 404

if __name__ == '__main__':
    init_db()
    print(f"Starting Flask server on {BASE_URL}")
    app.run(debug=True)

            
            