import psycopg2
from config import Config
from werkzeug.security import generate_password_hash

def seed_database():
    # Connect to the database using settings from config.py
    conn = psycopg2.connect(
        host=Config.DB_HOST,
        database=Config.DB_NAME,
        user=Config.DB_USER,
        password=Config.DB_PASS
    )
    cur = conn.cursor()

    try:
        print("--- Seeding Database ---")

        # 1. Create Administrator Account
        # user_id: 'admin', password: 'admin123'
        print("Creating Admin account...")
        cur.execute("""
            INSERT INTO Administrator (user_id, password_hash) 
            VALUES (%s, %s)
            ON CONFLICT (user_id) DO NOTHING;
        """, ('admin', 'admin123')) 
        # Note: In a real app, hash this password! For this lab, plain text is often used for testing 
        # unless your login logic expects hashes. If app.py uses check_password_hash, 
        # use generate_password_hash('admin123') here.

        # 2. Create Data Analyst Account
        # user_id: 'analyst', password: 'analyst123'
        print("Creating Analyst account...")
        cur.execute("""
            INSERT INTO Data_Analyst (user_id, password_hash) 
            VALUES (%s, %s)
            ON CONFLICT (user_id) DO NOTHING;
        """, ('analyst', 'analyst123'))

        # 3. Create a Dummy University (Required for Courses)
        print("Creating University...")
        cur.execute("""
            INSERT INTO University (univ_id, name) 
            VALUES (1, 'Tech University')
            ON CONFLICT (univ_id) DO NOTHING;
        """)

        # 4. Create a Dummy Course
        print("Creating Course...")
        cur.execute("""
            INSERT INTO Course (course_id, course_name, duration_months, type, description) 
            VALUES (101, 'Intro to Database Systems', 4, 'Core', 'Learn SQL and Relational Design')
            ON CONFLICT (course_id) DO NOTHING;
        """)

        # 5. Create a Dummy Student
        print("Creating Student...")
        cur.execute("""
            INSERT INTO Student (student_id, name, email, password_hash, skill_level) 
            VALUES ('s1', 'John Doe', 'john@example.com', 'pass123', 'Beginner')
            ON CONFLICT (student_id) DO NOTHING;
        """)

        # 6. Enroll Student in Course (Populate 'Takes' table for Analytics)
        print("Enrolling Student...")
        cur.execute("""
            INSERT INTO Takes (student_id, course_id, evaluation_score, date_of_enrollment) 
            VALUES ('s1', 101, 85.5, '2023-01-15')
            ON CONFLICT (student_id, course_id) DO NOTHING;
        """)

        conn.commit()
        print("--- Success! Database Seeded ---")
        print("You can now login with:")
        print("Admin   -> User: admin   | Pass: admin123")
        print("Analyst -> User: analyst | Pass: analyst123")

    except Exception as e:
        print(f"Error seeding database: {e}")
        conn.rollback()

    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    seed_database()