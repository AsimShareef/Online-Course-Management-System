"""Run migration to add Password_Reset_Token table (if using an existing DB)."""
import psycopg2
from config import Config

def run():
    conn = psycopg2.connect(
        host=Config.DB_HOST,
        database=Config.DB_NAME,
        user=Config.DB_USER,
        password=Config.DB_PASS
    )
    cur = conn.cursor()
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Password_Reset_Token (
                id SERIAL PRIMARY KEY,
                email VARCHAR(255) NOT NULL,
                user_id VARCHAR(50) NOT NULL,
                role VARCHAR(20) NOT NULL CHECK (role IN ('student', 'instructor')),
                token VARCHAR(255) UNIQUE NOT NULL,
                expires_at TIMESTAMP NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        print("Migration completed: Password_Reset_Token table ready.")
    except Exception as e:
        conn.rollback()
        print(f"Migration failed: {e}")
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    run()
