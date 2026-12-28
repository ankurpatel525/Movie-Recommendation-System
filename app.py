import streamlit as st
import pickle
import pandas as pd
import requests
import uuid
import os

# ✅ Page setup
st.set_page_config(page_title="Movie Recommender System", layout="wide")

# 🎨 Netflix-style design
page_bg = """
<style>
[data-testid="stAppViewContainer"] {
background-image: url("https://wallpaperaccess.com/full/329583.jpg");
background-size: cover;
background-position: center;
background-attachment: fixed;
}
[data-testid="stHeader"] {
background: rgba(0, 0, 0, 0);
}
.block-container {
background-color: rgba(0, 0, 0, 0.75);
padding: 2rem;
border-radius: 15px;
box-shadow: 0px 4px 20px rgba(0,0,0,0.5);
}
h1, h2, h3, h4, h5, h6, label, p {
color: white !important;
}
.stTextInput > div > div > input, 
.stNumberInput > div > div > input,
.stSelectbox > div > div > div {
background-color: rgba(255,255,255,0.1);
color: white;
border: 1px solid #ff0000;
border-radius: 8px;
}
.stButton button {
background-color: #e50914;
color: white;
border-radius: 8px;
font-weight: bold;
transition: 0.3s;
}
.stButton button:hover {
background-color: #b20710;
transform: scale(1.05);
}

/* Avatar + dropdown */
.avatar-btn {
background-color: #e50914;
color: white;
font-weight: bold;
border: none;
width: 70px;
height: 70px;
border-radius: 50%;
font-size: 30px;
cursor: pointer;
transition: all 0.3s ease;
box-shadow: 0 0 25px rgba(255,0,0,0.6);
display: flex;
align-items: center;
justify-content: center;
margin: auto;
}
.avatar-btn:hover {
transform: scale(1.1);
box-shadow: 0 0 35px rgba(255,0,0,0.9);
}
.dropdown-card {
background-color: rgba(0,0,0,0.85);
padding: 15px;
border-radius: 10px;
margin-top: 10px;
text-align: center;
box-shadow: 0 0 20px rgba(255,0,0,0.4);
animation: fadeIn 0.4s ease;
}
.dropdown-card p {
margin: 5px 0;
color: white;
font-weight: 500;
}
@keyframes fadeIn {
from {opacity: 0; transform: translateY(-10px);}
to {opacity: 1; transform: translateY(0);}
}

/* ✨ Animated Title */
.title-container {
display: flex;
justify-content: center;
align-items: center;
gap: 10px;
margin-top: 20px;
animation: fadeIn 2s ease-in-out;
}
.title-icon {
font-size: 45px;
animation: bounce 2s infinite;
}
.title-text {
font-size: 45px;
font-weight: 900;
color: white;
text-shadow: 0 0 10px #ff4b2b, 0 0 20px #ff416c, 0 0 30px #ff416c;
animation: glow 3s ease-in-out infinite alternate;
}
@keyframes bounce {
0%, 20%, 50%, 80%, 100% { transform: translateY(0); }
40% { transform: translateY(-10px); }
60% { transform: translateY(-5px); }
}
@keyframes glow {
from { text-shadow: 0 0 5px #ff4b2b, 0 0 10px #ff416c, 0 0 20px #ff416c; }
to { text-shadow: 0 0 20px #ff4b2b, 0 0 40px #ff416c, 0 0 60px #ff416c; }
}
</style>
"""
st.markdown(page_bg, unsafe_allow_html=True)

# 🎬 Animated Title
st.markdown("""
    <div class="title-container">
        <div class="title-icon">🎬</div>
        <div class="title-text">Movie Recommender System</div>
    </div>
""", unsafe_allow_html=True)

# 🎬 Center Image
st.markdown("""
    <div style='text-align: center; margin-top: 10px; margin-bottom: 40px;'>
        <img src='https://upload.wikimedia.org/wikipedia/en/7/7a/Avengers_Assemble_%282012%29_poster.jpg' 
             width='220' 
             style='border-radius: 15px; box-shadow: 0px 0px 25px rgba(255,0,0,0.7);'>
    </div>
""", unsafe_allow_html=True)

# Initialize session states
if "user" not in st.session_state:
    st.session_state.user = None
if "show_signup" not in st.session_state:
    st.session_state.show_signup = False
if "recommended" not in st.session_state:
    st.session_state.recommended = None
if "show_user_menu" not in st.session_state:
    st.session_state.show_user_menu = False

# ✅ Create file for liked movies
if not os.path.exists("liked_movies.csv"):
    pd.DataFrame(columns=["name", "email", "movie"]).to_csv("liked_movies.csv", index=False)

# ✅ Function to save liked movies
def save_liked_movie(name, email, movie):
    df = pd.read_csv("liked_movies.csv")
    if not ((df["email"] == email) & (df["movie"] == movie)).any():
        new = {"name": name, "email": email, "movie": movie}
        df = pd.concat([df, pd.DataFrame([new])], ignore_index=True)
        df.to_csv("liked_movies.csv", index=False)

# ✅ Function to show profile and liked movies
def show_profile():
    user = st.session_state.user
    st.subheader("👤 Your Profile")
    st.write(f"**Name:** {user['name']}")
    st.write(f"**Email:** {user['email']}")
    df = pd.read_csv("liked_movies.csv")
    user_likes = df[df["email"] == user["email"]]
    st.write("### ❤️ Your Liked Movies:")
    if not user_likes.empty:
        for movie in user_likes["movie"]:
            st.write(f"🎬 {movie}")
    else:
        st.info("No liked movies yet.")

# Load data
movies_dict = pickle.load(open('movie_dict.pkl', 'rb'))
movies = pd.DataFrame(movies_dict)
similarity = pickle.load(open('similarity.pkl', 'rb'))

# --- Fetch movie details ---
def fetch_movie_details(movie_id):
    url = f'https://api.themoviedb.org/3/movie/{movie_id}?api_key=c28ba31c854cdc89295adfb7bbfcf803&language=en-US'
    response = requests.get(url)
    data = response.json()
    credits_url = f'https://api.themoviedb.org/3/movie/{movie_id}/credits?api_key=c28ba31c854cdc89295adfb7bbfcf803&language=en-US'
    credits_response = requests.get(credits_url)
    credits_data = credits_response.json()
    actors = [actor['name'] for actor in credits_data.get('cast', [])[:3]]

    return {
        'poster': "https://image.tmdb.org/t/p/w185" + data.get('poster_path', ''),
        'title': data.get('title', 'N/A'),
        'release_date': data.get('release_date', 'N/A'),
        'overview': data.get('overview', 'N/A'),
        'rating': data.get('vote_average', 'N/A'),
        'genres': [genre['name'] for genre in data.get('genres', [])],
        'runtime': data.get('runtime', 'N/A'),
        'actors': actors
    }

# --- Recommend movies ---
def recommend(movie):
    movie_index = movies[movies['title'] == movie].index[0]
    distances = similarity[movie_index]
    movies_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:6]
    recommended_movies = []
    for i in movies_list:
        movie_id = movies.iloc[i[0]].movie_id
        details = fetch_movie_details(movie_id)
        recommended_movies.append(details)
    return recommended_movies

# --- Top: Create Account / Avatar ---
with st.container():
    colT1, colT2 = st.columns([5, 1])
    with colT2:
        if st.session_state.user is None:
            if not st.session_state.show_signup:
                if st.button("Create Account"):
                    st.session_state.show_signup = True
            else:
                with st.form("signup_form"):
                    st.markdown("### 📝 Create Account")
                    name = st.text_input("Name")
                    email = st.text_input("Email")
                    age = st.number_input("Age", min_value=1, max_value=120)
                    password = st.text_input("Password", type="password")
                    submit = st.form_submit_button("Submit")
                    if submit:
                        if name and email and password:
                            st.session_state.user = {"name": name, "email": email, "age": age}
                            st.session_state.show_signup = False
                            st.success(f"Welcome, {name}! 🎉")
                        else:
                            st.warning("Please fill all fields.")
        else:
            user = st.session_state.user
            first_letter = user["name"][0].upper()
            st.markdown(f"<div class='avatar-btn'>{first_letter}</div>", unsafe_allow_html=True)

            if st.button("Profile / Logout"):
                st.session_state.show_user_menu = not st.session_state.show_user_menu

            if st.session_state.show_user_menu:
                st.markdown(f"<div class='dropdown-card'><p><b>{user['name']}</b></p><p>{user['email']}</p>", unsafe_allow_html=True)
                if st.button("View Profile"):
                    show_profile()
                if st.button("Logout"):
                    st.session_state.user = None
                    st.session_state.recommended = None
                    st.session_state.show_user_menu = False
                    st.info("You have been logged out.")
                st.markdown("</div>", unsafe_allow_html=True)

# --- Movie selection ---
st.markdown("### 🎞️ Select a movie to get recommendations:")
selected_movie_name = st.selectbox("", movies['title'].values)

if st.button("Recommend"):
    st.session_state["recommended"] = recommend(selected_movie_name)

# --- Recommended movies ---
if st.session_state["recommended"]:
    st.markdown("---")
    st.header("🍿 Recommended Movies for You")

    genre_emojis = {
        'Action': '🔥', 'Adventure': '🗺️', 'Animation': '🎨', 'Comedy': '😂',
        'Crime': '🕵️‍♂️', 'Documentary': '📚', 'Drama': '🎭', 'Family': '👪',
        'Fantasy': '🧙‍♂️', 'History': '🏰', 'Horror': '👻', 'Music': '🎵',
        'Mystery': '🔍', 'Romance': '❤️', 'Science Fiction': '👽',
        'TV Movie': '📺', 'Thriller': '😱', 'War': '⚔️', 'Western': '🤠'
    }

    for details in st.session_state["recommended"]:
        with st.container():
            st.image(details['poster'], width=150)
            st.subheader(details['title'])
            st.write(f"**Release Date:** {details['release_date']}")
            st.write(f"**Rating:** {details['rating']}")
            st.write(f"**Runtime:** {details['runtime']} mins")
            st.write(f"**Actors:** {', '.join(details['actors'])}")
            genre_display = " ".join([f"{genre_emojis.get(g, '')} {g}" for g in details['genres']])
            st.write(f"**Genres:** {genre_display}")

            colA, colB, colC = st.columns(3)
            with colA:
                if st.button("👍 Like", key=f"{details['title']}_like_{uuid.uuid4()}"):
                    save_liked_movie(st.session_state.user['name'], st.session_state.user['email'], details['title'])
                    st.success("✅ Added to your liked movies!")
            with colB:
                if st.button("👎 Dislike", key=f"{details['title']}_dislike_{uuid.uuid4()}"):
                    st.error("❌ Disliked!")
            with colC:
                if st.button("❤️ Watchlist", key=f"{details['title']}_watch_{uuid.uuid4()}"):
                    st.info("📌 Added to Watchlist!")






