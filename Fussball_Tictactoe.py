import streamlit as st
import requests
import random
import time

# === API SETUP ===
API_KEY = "76b63419cdf5236faae54d55d143dde3"
BASE_URL = "https://v3.football.api-sports.io"
headers = {"x-apisports-key": API_KEY}

# === API FUNCTIONS ===
@st.cache_data(ttl=60*60*24)
def get_all_seasons():
    """Lädt alle verfügbaren Saisons aus der API."""
    try:
        resp = requests.get(f"{BASE_URL}/seasons", headers=headers).json()["response"]
        return sorted(resp)
    except:
        return list(range(2005, 2024))  # Fallback falls API nicht erreichbar

@st.cache_data(ttl=60*60*24)
def get_random_teams(n=6, league_id=39, season=2023):
    """Lädt zufällige Teams und deren Logos, falls API verfügbar."""
    url = f"{BASE_URL}/teams?league={league_id}&season={season}"
    try:
        resp = requests.get(url, headers=headers).json()["response"]
        return random.sample([(t["team"]["name"], t["team"]["logo"]) for t in resp], n)
    except:
        return [("FC Barcelona", ""), ("Real Madrid", ""), ("PSG", ""), ("Liverpool", ""), ("Bayern", ""), ("Juventus", "")]

def search_player_suggestions(query):
    if len(query) < 2:
        return []
    try:
        resp = requests.get(f"{BASE_URL}/players?search={query}", headers=headers).json()["response"]
        return [p["player"]["name"] for p in resp]
    except:
        return []

def search_player_id(name):
    try:
        resp = requests.get(f"{BASE_URL}/players?search={name}", headers=headers).json()["response"]
        return resp[0]["player"]["id"]
    except:
        return None

def get_player_teams_all_seasons(player_id):
    teams = set()
    for season in get_all_seasons():
        try:
            resp = requests.get(f"{BASE_URL}/players/teams?player={player_id}&season={season}", headers=headers).json()["response"]
            for t in resp:
                teams.add(t["team"]["name"].lower())
        except:
            pass
    return teams

def played_with(pid, famous_name):
    famous_id = search_player_id(famous_name)
    if not famous_id:
        return False
    for season in get_all_seasons():
        try:
            t1 = requests.get(f"{BASE_URL}/players/teams?player={pid}&season={season}", headers=headers).json()["response"]
            t2 = requests.get(f"{BASE_URL}/players/teams?player={famous_id}&season={season}", headers=headers).json()["response"]
            for club1 in t1:
                for club2 in t2:
                    if club1["team"]["id"] == club2["team"]["id"]:
                        return True
        except:
            pass
    return False

def player_meets_criteria(name, crit):
    pid = search_player_id(name)
    if not pid:
        return False
    if crit.lower().startswith("played with"):
        famous = crit.replace("Played with ", "").strip()
        return played_with(pid, famous)
    else:
        teams = get_player_teams_all_seasons(pid)
        return crit.lower() in teams

# === INITIAL GAME STATE ===
if "cols" not in st.session_state:
    # Zufällige Teams holen
    current_season = max(get_all_seasons())
    team_data = get_random_teams(6, season=current_season)
    teams_name = [t[0] for t in team_data]
    teams_logo = {t[0]: t[1] for t in team_data}
    special_rules = ["Played with Messi", "Played with Ronaldo", "Played with Neuer"]

    st.session_state.cols = random.sample(teams_name + special_rules, 3)
    st.session_state.rows = random.sample(teams_name + special_rules, 3)
    st.session_state.logos = teams_logo
    st.session_state.board = [["" for _ in range(3)] for _ in range(3)]
    st.session_state.current_player = "X"
    st.session_state.timer_start = time.time()
    st.session_state.scores = {"X": 0, "O": 0}

# === TIMER ===
elapsed = int(time.time() - st.session_state.timer_start)
remaining = 60 - elapsed
if remaining <= 0:
    st.session_state.current_player = "O" if st.session_state.current_player == "X" else "X"
    st.session_state.timer_start = time.time()
    remaining = 60

# === UI ===
st.title("⚽ Fussball TicTacToe – Best of 5")
st.markdown(f"**Spieler:** {st.session_state.current_player} — ⏳ {remaining}s übrig")
st.write(f"**Scoreboard:** X = {st.session_state.scores['X']} | O = {st.session_state.scores['O']}")

# Spalten Kopfzeilen mit Logos/Text
col_headers = []
for c in st.session_state.cols:
    if c in st.session_state.logos and st.session_state.logos[c]:
        col_headers.append(f"![]({st.session_state.logos[c]})<br>{c}")
    else:
        col_headers.append(c)
st.markdown(" | ".join([" "] + col_headers))
st.markdown("---")

# === BOARD ===
for r in range(3):
    row_elements = []
    row_label = st.session_state.rows[r]
    # Zeilen Kopfzeilen mit Logos/Text
    if row_label in st.session_state.logos and st.session_state.logos[row_label]:
        row_elements.append(f"![]({st.session_state.logos[row_label]})<br>{row_label}")
    else:
        row_elements.append(row_label)

    for c in range(3):
        cell = st.session_state.board[r][c]
        if cell == "":
            if st.button(f"{r+1},{c+1}", key=f"{r}-{c}"):
                st.session_state.selected = (r, c)
        else:
            color = "🟥" if cell == "X" else "🟦"
            row_elements.append(color)
    st.write(" | ".join(row_elements))

# === Spieler Auswahl / Eingabe ===
if "selected" in st.session_state:
    r, c = st.session_state.selected
    st.subheader(f"Kriterien: {st.session_state.rows[r]} UND {st.session_state.cols[c]}")
    player_name = st.text_input("Spieler eingeben", key="pname_input")

    suggestions = search_player_suggestions(player_name)
    if suggestions:
        st.write("Vorschläge:")
        for s in suggestions:
            if st.button(s, key=f"suggest-{s}"):
                if player_meets_criteria(s, st.session_state.rows[r]) and player_meets_criteria(s, st.session_state.cols[c]):
                    st.session_state.board[r][c] = st.session_state.current_player

                    # Gewinner prüfen
                    b = st.session_state.board
                    winner = None
                    for i in range(3):
                        if b[i][0] == b[i][1] == b[i][2] != "":
                            winner = b[i][0]
                        if b[0][i] == b[1][i] == b[2][i] != "":
                            winner = b[0][i]
                    if b[0][0] == b[1][1] == b[2][2] != "":
                        winner = b[0][0]
                    if b[0][2] == b[1][1] == b[2][0] != "":
                        winner = b[0][2]

                    if winner:
                        st.session_state.scores[winner] += 1
                        st.session_state.board = [["" for _ in range(3)] for _ in range(3)]
                        if st.session_state.scores[winner] >= 3:
                            st.success(f"🎉 Spieler {winner} gewinnt das Best-of-5!")
                        else:
                            st.info(f"🏆 Spieler {winner} gewinnt diese Runde!")
                    st.session_state.current_player = "O" if st.session_state.current_player == "X" else "X"
                    st.session_state.timer_start = time.time()
                    del st.session_state["selected"]
                else:
                    st.error(f"{s} erfüllt nicht beide Kriterien!")
