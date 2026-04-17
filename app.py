from flask import Flask, render_template, request, redirect, session, url_for
from db_config import get_db_connection

app = Flask(__name__)
app.secret_key = "mysecretkey"


@app.route("/")
def home():
    return render_template("home.html", username=session.get("username"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO users (username, password)
            VALUES (%s, %s)
        """
        cursor.execute(query, (username, password))
        conn.commit()

        cursor.close()
        conn.close()

        return redirect("/login")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT * FROM users
            WHERE username = %s AND password = %s
        """
        cursor.execute(query, (username, password))
        user = cursor.fetchone()

        cursor.close()
        conn.close()

        if user:
            session["userid"] = user["userid"]
            session["username"] = user["username"]
            return redirect("/")
        else:
            return render_template("login.html", error="Invalid username or password")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/my_collection")
def my_collection():
    if "userid" not in session:
        return redirect("/login")

    userid = session["userid"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
        SELECT g.gameid, g.title, ug.hoursplayed, ug.achievements_unlocked
        FROM usergame ug
        JOIN game g ON ug.gameid = g.gameid
        WHERE ug.userid = %s
    """
    cursor.execute(query, (userid,))
    games = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("collection.html", userid=userid, games=games)


@app.route("/games")
def games():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    search = request.args.get("search", "")

    query = """
        SELECT
            g.gameid,
            g.title,
            g.total_achievements,
            ge.genrename,
            GROUP_CONCAT(p.platformname ORDER BY p.platformname SEPARATOR ', ') AS platforms
        FROM game g
        JOIN genre ge ON g.genreid = ge.genreid
        LEFT JOIN game_platform_availability gpa ON g.gameid = gpa.gameid
        LEFT JOIN platform p ON gpa.platformid = p.platformid
        WHERE g.title LIKE %s
        GROUP BY g.gameid, g.title, g.total_achievements, ge.genrename
    """
    cursor.execute(query, (f"%{search}%",))
    games = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("games.html", games=games, search=search)


@app.route("/add_game", methods=["GET", "POST"])
def add_game():
    if "userid" not in session:
        return redirect("/login")

    userid = session["userid"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        gameid = request.form["gameid"]
        hoursplayed = request.form["hoursplayed"]
        achievements_unlocked = int(request.form["achievements_unlocked"])

        check_query = """
            SELECT total_achievements, title
            FROM game
            WHERE gameid = %s
        """
        cursor.execute(check_query, (gameid,))
        selected_game = cursor.fetchone()

        if achievements_unlocked > selected_game["total_achievements"]:
            cursor.execute("SELECT gameid, title FROM game")
            games = cursor.fetchall()

            cursor.close()
            conn.close()

            return render_template(
                "add_game.html",
                games=games,
                error=f'You cannot enter more than {selected_game["total_achievements"]} achievements for {selected_game["title"]}.'
            )

        insert_query = """
            INSERT INTO usergame (userid, gameid, hoursplayed, achievements_unlocked)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(insert_query, (userid, gameid, hoursplayed, achievements_unlocked))
        conn.commit()

        cursor.close()
        conn.close()

        return redirect("/my_collection")

    cursor.execute("SELECT gameid, title FROM game")
    games = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("add_game.html", games=games)


@app.route("/update_game/<int:gameid>", methods=["GET", "POST"])
def update_game(gameid):
    if "userid" not in session:
        return redirect("/login")

    userid = session["userid"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        hoursplayed = request.form["hoursplayed"]
        achievements_unlocked = int(request.form["achievements_unlocked"])

        check_query = """
            SELECT g.title, g.total_achievements
            FROM usergame ug
            JOIN game g ON ug.gameid = g.gameid
            WHERE ug.userid = %s AND ug.gameid = %s
        """
        cursor.execute(check_query, (userid, gameid))
        game_info = cursor.fetchone()

        if achievements_unlocked > game_info["total_achievements"]:
            game = {
                "title": game_info["title"],
                "hoursplayed": hoursplayed,
                "achievements_unlocked": achievements_unlocked
            }

            cursor.close()
            conn.close()

            return render_template(
                "update_game.html",
                game=game,
                error=f'You cannot enter more than {game_info["total_achievements"]} achievements for {game_info["title"]}.'
            )

        update_query = """
            UPDATE usergame
            SET hoursplayed = %s, achievements_unlocked = %s
            WHERE userid = %s AND gameid = %s
        """
        cursor.execute(update_query, (hoursplayed, achievements_unlocked, userid, gameid))
        conn.commit()

        cursor.close()
        conn.close()

        return redirect("/my_collection")

    select_query = """
        SELECT g.title, ug.hoursplayed, ug.achievements_unlocked
        FROM usergame ug
        JOIN game g ON ug.gameid = g.gameid
        WHERE ug.userid = %s AND ug.gameid = %s
    """
    cursor.execute(select_query, (userid, gameid))
    game = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template("update_game.html", game=game)


@app.route("/delete_game/<int:gameid>", methods=["POST"])
def delete_game(gameid):
    if "userid" not in session:
        return redirect("/login")

    userid = session["userid"]

    conn = get_db_connection()
    cursor = conn.cursor()

    delete_query = """
        DELETE FROM usergame
        WHERE userid = %s AND gameid = %s
    """
    cursor.execute(delete_query, (userid, gameid))
    conn.commit()

    cursor.close()
    conn.close()

    return redirect("/my_collection")

@app.route("/analytics")
def analytics():
    if "userid" not in session:
        return redirect("/login")

    userid = session["userid"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    
    user_query = """
        SELECT
            g.title,
            ug.hoursplayed,
            ug.achievements_unlocked,
            g.total_achievements,
            ROUND(
                (
                    (ug.achievements_unlocked / NULLIF(g.total_achievements, 0)) *
                    (ug.achievements_unlocked / (ug.hoursplayed + 1))
                ) * 100,
                2
            ) AS efficiency_score
        FROM usergame ug
        JOIN game g ON ug.gameid = g.gameid
        WHERE ug.userid = %s
    """
    cursor.execute(user_query, (userid,))
    user_analytics = cursor.fetchall()

    
    game_query = """
        SELECT
            g.gameid,
            g.title,
            ROUND(AVG(ug.hoursplayed), 2) AS avg_hoursplayed,
            ROUND(
                AVG((ug.achievements_unlocked / NULLIF(g.total_achievements, 0)) * 100),
                2
            ) AS avg_completion_percent,
            ROUND(
                AVG(
                    (
                        (ug.achievements_unlocked / NULLIF(g.total_achievements, 0)) *
                        (ug.achievements_unlocked / (ug.hoursplayed + 1))
                    ) * 100
                ),
                2
            ) AS avg_efficiency_score
        FROM game g
        JOIN usergame ug ON g.gameid = ug.gameid
        GROUP BY g.gameid, g.title
        ORDER BY avg_efficiency_score DESC
    """
    cursor.execute(game_query)
    game_analytics = cursor.fetchall()

    cursor.close()
    conn.close()

    
    game_titles = [game["title"] for game in game_analytics]
    avg_efficiency_scores = [float(game["avg_efficiency_score"]) for game in game_analytics]
    avg_completion_percentages = [float(game["avg_completion_percent"]) for game in game_analytics]

   
    difficulty_sorted = sorted(game_analytics, key=lambda x: float(x["avg_efficiency_score"]))
    difficulty_titles = [game["title"] for game in difficulty_sorted]
    difficulty_scores = [float(game["avg_efficiency_score"]) for game in difficulty_sorted]

    
    completion_time_titles = [game["title"] for game in game_analytics]
    estimated_completion_times = [float(game["avg_hoursplayed"]) for game in game_analytics]

    return render_template(
        "analytics.html",
        user_analytics=user_analytics,
        game_analytics=game_analytics,
        game_titles=game_titles,
        avg_efficiency_scores=avg_efficiency_scores,
        avg_completion_percentages=avg_completion_percentages,
        difficulty_titles=difficulty_titles,
        difficulty_scores=difficulty_scores,
        completion_time_titles=completion_time_titles,
        estimated_completion_times=estimated_completion_times
    )

if __name__ == "__main__":
    app.run(debug=True)