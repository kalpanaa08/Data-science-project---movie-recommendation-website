from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, session, flash
from recommender import MovieRecommender
from werkzeug.security import generate_password_hash, check_password_hash
import io
import json
import os

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

rec = MovieRecommender()

users_db = {}

if os.path.exists('users.json'):
    with open('users.json', 'r') as f:
        users_db = json.load(f)

def save_users():
    with open('users.json', 'w') as f:
        json.dump(users_db, f)

@app.route('/')
def index():
    if 'user' in session:
        return redirect(url_for('home'))
    return render_template('index.html')

@app.route('/home')
def home():
    if 'user' not in session:
        return redirect(url_for('login'))
    genre = request.args.get('genre')
    return render_template('home.html', username=session['user'], initial_genre=genre)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.json
        username = data.get('username')
        password = data.get('password')
        
        if username in users_db:
            if check_password_hash(users_db[username]['password'], password):
                session['user'] = username
                return jsonify({'success': True, 'message': 'Login successful!'})
            else:
                return jsonify({'success': False, 'message': 'Invalid password!'})
        else:
            return jsonify({'success': False, 'message': 'User not found!'})
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        data = request.json
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        if username in users_db:
            return jsonify({'success': False, 'message': 'Username already exists!'})
        
        users_db[username] = {
            'email': email,
            'password': generate_password_hash(password),
            'favorites': [],
            'watchlist': []
        }
        save_users()
        
        session['user'] = username
        return jsonify({'success': True, 'message': 'Account created successfully!'})
    
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('index'))

@app.route('/profile')
def profile():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    username = session['user']
    user_data = users_db.get(username, {})
    
    return render_template('profile.html', 
                         username=username,
                         email=user_data.get('email', ''),
                         favorites_count=len(user_data.get('favorites', [])),
                         watchlist_count=len(user_data.get('watchlist', [])))

@app.route('/browse')
def browse():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('browse.html', username=session['user'])

@app.route('/api/popular')
def get_popular():
    n = int(request.args.get('n', 12))
    popular = rec.get_popular_movies(n)
    return jsonify(popular)

@app.route('/api/search')
def search():
    query = request.args.get('q', '')
    if len(query) < 2:
        return jsonify([])
    
    results = rec.search_movies(query)
    return jsonify(results)

@app.route('/api/recommend/<movie_title>')
def recommend(movie_title):
    recommendations = rec.get_recommendations(movie_title, 10)
    return jsonify({
        'movie': movie_title,
        'recommendations': recommendations
    })

@app.route('/api/genres')
def get_genres():
    genres = rec.get_all_genres()
    return jsonify(genres)

@app.route('/api/genre/<genre>')
def get_by_genre(genre):
    n = int(request.args.get('n', 12))
    movies = rec.get_movies_by_genre(genre, n)
    return jsonify(movies)

@app.route('/api/statistics')
def get_statistics():
    stats = rec.get_statistics()
    return jsonify(stats)

@app.route('/api/favorites', methods=['GET', 'POST', 'DELETE'])
def handle_favorites():
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    username = session['user']
    
    if request.method == 'GET':
        return jsonify(users_db[username].get('favorites', []))
    
    elif request.method == 'POST':
        movie = request.json
        if 'favorites' not in users_db[username]:
            users_db[username]['favorites'] = []
        users_db[username]['favorites'].append(movie)
        save_users()
        return jsonify({'success': True})
    
    elif request.method == 'DELETE':
        movie_title = request.json.get('title')
        users_db[username]['favorites'] = [
            m for m in users_db[username].get('favorites', []) 
            if m['title'] != movie_title
        ]
        save_users()
        return jsonify({'success': True})

@app.route('/api/watchlist', methods=['GET', 'POST', 'DELETE'])
def handle_watchlist():
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    username = session['user']
    
    if request.method == 'GET':
        return jsonify(users_db[username].get('watchlist', []))
    
    elif request.method == 'POST':
        movie = request.json
        if 'watchlist' not in users_db[username]:
            users_db[username]['watchlist'] = []
        users_db[username]['watchlist'].append(movie)
        save_users()
        return jsonify({'success': True})
    
    elif request.method == 'DELETE':
        movie_title = request.json.get('title')
        users_db[username]['watchlist'] = [
            m for m in users_db[username].get('watchlist', []) 
            if m['title'] != movie_title
        ]
        save_users()
        return jsonify({'success': True})

@app.route('/api/export', methods=['POST'])
def export_recommendations():
    data = request.json
    movie_title = data.get('movie')
    recommendations = data.get('recommendations', [])
    
    content = f"Movie Recommendations Based on: {movie_title}\n"
    content += "=" * 60 + "\n\n"
    
    for i, movie in enumerate(recommendations, 1):
        content += f"{i}. {movie['title']}\n"
        content += f"   Rating: ⭐ {movie['vote_average']}/10\n"
        if movie.get('year'):
            content += f"   Year: {movie['year']}\n"
        if movie.get('genres'):
            content += f"   Genres: {', '.join(movie['genres'][:3])}\n"
        content += "\n"
    
    content += "\n" + "=" * 60 + "\n"
    content += "Generated by CineCore - Movie Recommender System\n"
    
    buffer = io.BytesIO()
    buffer.write(content.encode('utf-8'))
    buffer.seek(0)
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f'recommendations_{movie_title.replace(" ", "_")}.txt',
        mimetype='text/plain'
    )

if __name__ == '__main__':
    app.run(debug=True)