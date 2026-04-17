import mysql.connector

def get_db_connection():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="12354",
        database="videogame_collection"
    )
    return conn


if __name__ == "__main__":
    try:
        conn = get_db_connection()
        print("Database connected successfully!")
        conn.close()
    except mysql.connector.Error as err:
        print("Error:", err)