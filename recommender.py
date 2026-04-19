import pandas as pd
import requests
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from collections import Counter

class MovieRecommender:
    def __init__(self):
        # YOUR OMDB API KEY HERE
        self.omdb_api_key = "ee68c472"  # ← PASTE YOUR KEY HERE!
        self.omdb_base_url = "http://www.omdbapi.com/"
        
        # Load movies
        print("📚 Loading movie data...")
        self.movies = pd.read_csv('data/tmdb_5000_movies.csv')
        
        # Clean up
        self.movies = self.movies[self.movies['overview'].notna()]
        self.movies['description'] = self.movies['overview'].fillna('')
        
        # Extract year from release_date
        self.movies['year'] = pd.to_datetime(self.movies['release_date'], errors='coerce').dt.year
        
        # Parse genres (they're in JSON format)
        self.movies['genres_list'] = self.movies['genres'].apply(self.extract_genres)
        
        # Calculate similarity
        print("🧠 Training recommendation model...")
        tfidf = TfidfVectorizer(stop_words='english', max_features=5000)
        tfidf_matrix = tfidf.fit_transform(self.movies['description'])
        self.similarity = cosine_similarity(tfidf_matrix, tfidf_matrix)
        
        print("✅ Recommender ready with advanced features!")
    
    def extract_genres(self, genres_str):
        """Extract genre names from JSON string"""
        try:
            genres = json.loads(genres_str.replace("'", '"'))
            return [g['name'] for g in genres]
        except:
            return []
    
    def get_poster_from_omdb(self, movie_title):
        """Get poster URL from OMDb API"""
        try:
            params = {
                'apikey': self.omdb_api_key,
                't': movie_title,
                'type': 'movie'
            }
            
            response = requests.get(self.omdb_base_url, params=params, timeout=5)
            data = response.json()
            
            if data.get('Response') == 'True' and data.get('Poster') != 'N/A':
                return data['Poster']
            
            return None
        except Exception as e:
            return None
    
    def get_recommendations(self, movie_title, n=10):
        """Get movies similar to the one you like with posters"""
        try:
            idx = self.movies[self.movies['title'] == movie_title].index[0]
        except:
            return []
        
        # Get similarity scores
        sim_scores = list(enumerate(self.similarity[idx]))
        sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
        sim_scores = sim_scores[1:n+1]
        
        # Get movie data
        movie_indices = [i[0] for i in sim_scores]
        recommendations = []
        
        print(f"🎬 Fetching recommendations for '{movie_title}'...")
        for idx in movie_indices:
            movie = self.movies.iloc[idx]
            movie_data = {
                'title': movie['title'],
                'vote_average': float(movie['vote_average']),
                'poster': self.get_poster_from_omdb(movie['title']),
                'year': int(movie['year']) if pd.notna(movie['year']) else None,
                'genres': movie['genres_list']
            }
            recommendations.append(movie_data)
        
        return recommendations
    
    def get_popular_movies(self, n=20):
        """Get top rated popular movies with posters"""
        popular = self.movies.sort_values('vote_average', ascending=False).head(n)
        
        movies_list = []
        print(f"🎬 Fetching {n} popular movies...")
        for _, movie in popular.iterrows():
            movie_data = {
                'title': movie['title'],
                'vote_average': float(movie['vote_average']),
                'poster': self.get_poster_from_omdb(movie['title']),
                'year': int(movie['year']) if pd.notna(movie['year']) else None,
                'genres': movie['genres_list']
            }
            movies_list.append(movie_data)
        
        return movies_list
    
    def search_movies(self, query):
        """Search for movies by title with posters"""
        query = query.lower()
        results = self.movies[self.movies['title'].str.lower().str.contains(query)].head(10)
        
        movies_list = []
        for _, movie in results.iterrows():
            movie_data = {
                'title': movie['title'],
                'vote_average': float(movie['vote_average']),
                'poster': self.get_poster_from_omdb(movie['title']),
                'year': int(movie['year']) if pd.notna(movie['year']) else None,
                'genres': movie['genres_list']
            }
            movies_list.append(movie_data)
        
        return movies_list
    
    def get_movies_by_genre(self, genre, n=20):
        """Get movies filtered by genre"""
        filtered = self.movies[self.movies['genres_list'].apply(lambda x: genre in x)]
        top_movies = filtered.sort_values('vote_average', ascending=False).head(n)
        
        movies_list = []
        for _, movie in top_movies.iterrows():
            movie_data = {
                'title': movie['title'],
                'vote_average': float(movie['vote_average']),
                'poster': self.get_poster_from_omdb(movie['title']),
                'year': int(movie['year']) if pd.notna(movie['year']) else None,
                'genres': movie['genres_list']
            }
            movies_list.append(movie_data)
        
        return movies_list
    
    def get_statistics(self):
        """Get database statistics for visualization"""
        all_genres = []
        for genres in self.movies['genres_list']:
            all_genres.extend(genres)
        
        genre_counts = Counter(all_genres).most_common(10)
        
        # Movies per year
        year_counts = self.movies['year'].value_counts().sort_index().tail(20)
        
        # Rating distribution
        rating_ranges = ['0-2', '2-4', '4-6', '6-8', '8-10']
        rating_counts = []
        for i in range(0, 10, 2):
            count = len(self.movies[(self.movies['vote_average'] >= i) & 
                                   (self.movies['vote_average'] < i+2)])
            rating_counts.append(count)
        
        return {
            'genres': [{'name': g[0], 'count': g[1]} for g in genre_counts],
            'years': [{'year': int(y), 'count': int(c)} for y, c in year_counts.items()],
            'ratings': [{'range': rating_ranges[i], 'count': rating_counts[i]} 
                       for i in range(len(rating_ranges))]
        }
    
    def get_all_genres(self):
        """Get list of all unique genres"""
        all_genres = set()
        for genres in self.movies['genres_list']:
            all_genres.update(genres)
        return sorted(list(all_genres))