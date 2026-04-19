import pandas as pd

# Load the movie data
movies = pd.read_csv('data/tmdb_5000_movies.csv')

# Show first 5 movies
print("Here are 5 movies:")
print(movies[['title', 'vote_average']].head())

# Show total number of movies
print(f"\nTotal movies: {len(movies)}")