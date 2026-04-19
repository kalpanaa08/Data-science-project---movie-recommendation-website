from recommender import MovieRecommender

# Create the recommender
rec = MovieRecommender()

# Get recommendations for Avatar
print("\n🎬 Movies similar to Avatar:")
recommendations = rec.get_recommendations('Avatar')
for movie in recommendations:
    print(f"  - {movie['title']} (Rating: {movie['vote_average']})")

# Get popular movies
print("\n⭐ Popular movies:")
popular = rec.get_popular_movies(5)
for movie in popular:
    print(f"  - {movie['title']} (Rating: {movie['vote_average']})")