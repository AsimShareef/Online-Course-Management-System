from flask import Flask, render_template, request, redirect, url_for, flash, session
import psycopg2
from psycopg2.extras import RealDictCursor
from config import Config
from werkzeug.security import generate_password_hash, check_password_hash
import secrets
from datetime import datetime, timedelta, date

app = Flask(__name__)
app.config.from_object(Config)

# --- Database Connection Helper ---
def get_db_connection():
    conn = psycopg2.connect(
        host=app.config['DB_HOST'],
        database=app.config['DB_NAME'],
        user=app.config['DB_USER'],
        password=app.config['DB_PASS']
    )
    return conn

# --- Routes ---

@app.route('/')
def index():
    if 'user_id' in session:
        role = session.get('role')
        if role == 'admin': return redirect(url_for('admin_users'))
        elif role == 'analyst': return redirect(url_for('analyst_dashboard'))
        elif role == 'student': return redirect(url_for('student_dashboard'))
        elif role == 'instructor': return redirect(url_for('instructor_dashboard'))
    return render_template('index.html')

# --- Authentication ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_id = request.form['user_id']
        password = request.form['password']
        
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        def password_matches(stored, given):
            if not stored or not given: return False
            if '$' in stored and ':' in stored:
                try: return check_password_hash(stored, given)
                except: return stored == given
            return stored == given

        # 1. Admin
        cur.execute("SELECT * FROM Administrator WHERE user_id = %s", (user_id,))
        user = cur.fetchone()
        if user and password_matches(user['password_hash'], password):
            session['user_id'] = user_id; session['role'] = 'admin'
            cur.close(); conn.close(); return redirect(url_for('admin_users'))

        # 2. Analyst
        cur.execute("SELECT * FROM Data_Analyst WHERE user_id = %s", (user_id,))
        user = cur.fetchone()
        if user and password_matches(user['password_hash'], password):
            session['user_id'] = user_id; session['role'] = 'analyst'
            cur.close(); conn.close(); return redirect(url_for('analyst_dashboard'))

        # 3. Student
        cur.execute("SELECT * FROM Student WHERE student_id = %s OR email = %s", (user_id, user_id))
        user = cur.fetchone()
        if user and password_matches(user['password_hash'], password):
            session['user_id'] = user['student_id']; session['role'] = 'student'
            session['name'] = user['name']
            cur.close(); conn.close(); return redirect(url_for('student_dashboard'))

        # 4. Instructor
        cur.execute("SELECT * FROM Instructor WHERE instructor_id = %s OR email = %s", (user_id, user_id))
        user = cur.fetchone()
        if user and password_matches(user['password_hash'], password):
            session['user_id'] = user['instructor_id']; session['role'] = 'instructor'
            session['name'] = user['name']
            cur.close(); conn.close(); return redirect(url_for('instructor_dashboard'))
        
        flash('Invalid credentials', 'danger')
        cur.close(); conn.close()
        
    return render_template('auth/login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

def _get_next_sequential_id(cur, prefix):
    col = 'student_id' if prefix == 'STU' else 'instructor_id'
    tbl = 'Student' if prefix == 'STU' else 'Instructor'
    cur.execute(f"SELECT {col} FROM {tbl} WHERE {col} LIKE %s ORDER BY {col} DESC LIMIT 1", (f"{prefix}_%",))
    row = cur.fetchone()
    id_val = row[col] if row and isinstance(row, dict) else (row[0] if row else None)
    if id_val:
        try: next_num = int(str(id_val).split('_')[1]) + 1
        except: next_num = 1
    else: next_num = 1
    return f"{prefix}_{next_num:04d}"

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        role = request.form.get('role', 'student')
        email = request.form.get('email', '').strip()
        name = request.form.get('name', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        skill_level = request.form.get('skill_level', 'Beginner')
        specialization = request.form.get('specialization', '').strip()

        if role not in ('student', 'instructor'):
            flash('Please select Student or Instructor.', 'danger')
            return render_template('auth/signup.html')
        if not email or not name or not password:
            flash('Email, name, and password are required.', 'danger')
            return render_template('auth/signup.html')
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('auth/signup.html')
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/signup.html')

        pwd_hash = generate_password_hash(password)
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        try:
            if role == 'student':
                new_id = _get_next_sequential_id(cur, 'STU')
                cur.execute(
                    "INSERT INTO Student (student_id, name, email, password_hash, skill_level) VALUES (%s, %s, %s, %s, %s)",
                    (new_id, name, email, pwd_hash, skill_level)
                )
            else:
                new_id = _get_next_sequential_id(cur, 'INS')
                cur.execute(
                    "INSERT INTO Instructor (instructor_id, name, email, password_hash, specialization) VALUES (%s, %s, %s, %s, %s)",
                    (new_id, name, email, pwd_hash, specialization or None)
                )
            conn.commit()
            flash(f'Account created! Your ID is {new_id}.', 'success')
            return redirect(url_for('login'))
        except psycopg2.IntegrityError:
            conn.rollback()
            flash('An account with this email already exists.', 'danger')
        finally:
            cur.close(); conn.close()
            
    return render_template('auth/signup.html')

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        cur.execute("SELECT student_id as uid, email FROM Student WHERE email = %s", (email,))
        user = cur.fetchone()
        role = 'student'
        if not user:
            cur.execute("SELECT instructor_id as uid, email FROM Instructor WHERE email = %s", (email,))
            user = cur.fetchone()
            role = 'instructor'
            
        if not user:
            flash('No account found with that email.', 'danger')
        else:
            token = secrets.token_urlsafe(32)
            expires = datetime.utcnow() + timedelta(hours=1)
            try:
                cur.execute("INSERT INTO Password_Reset_Token (email, user_id, role, token, expires_at) VALUES (%s, %s, %s, %s, %s)",
                            (email, user['uid'], role, token, expires))
                conn.commit()
                reset_url = url_for('reset_password', token=token, _external=True)
                flash(f'Debug Link: {reset_url}', 'info')
            except:
                conn.rollback()
                flash('Error creating reset link.', 'danger')
        
        cur.close(); conn.close()
        return redirect(url_for('login'))
    return render_template('auth/forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM Password_Reset_Token WHERE token = %s AND expires_at > %s", (token, datetime.utcnow()))
    row = cur.fetchone()
    cur.close(); conn.close()
    
    if not row:
        flash('Invalid or expired link.', 'danger')
        return redirect(url_for('forgot_password'))
        
    if request.method == 'POST':
        pwd = request.form.get('password')
        confirm = request.form.get('confirm_password')
        if pwd != confirm:
            flash('Passwords do not match', 'danger')
            return render_template('auth/reset_password.html', token=token)
            
        pwd_hash = generate_password_hash(pwd)
        table = 'Student' if row['role'] == 'student' else 'Instructor'
        col = 'student_id' if row['role'] == 'student' else 'instructor_id'
        
        conn = get_db_connection()
        cur = conn.cursor()
        try:
            cur.execute(f"UPDATE {table} SET password_hash = %s WHERE {col} = %s", (pwd_hash, row['user_id']))
            cur.execute("DELETE FROM Password_Reset_Token WHERE token = %s", (token,))
            conn.commit()
            flash('Password updated.', 'success')
            return redirect(url_for('login'))
        except:
            conn.rollback()
            flash('Error updating password.', 'danger')
        finally:
            cur.close(); conn.close()
            
    return render_template('auth/reset_password.html', token=token)

# ==========================================
#          ADMINISTRATOR ROUTES
# ==========================================

@app.route('/admin/users')
def admin_users():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    # 1. Search & Fetch Instructors
    q_inst = request.args.get('q_inst', '').strip()
    if q_inst:
        term = f"%{q_inst}%"
        cur.execute("SELECT * FROM Instructor WHERE name ILIKE %s OR email ILIKE %s OR instructor_id ILIKE %s ORDER BY instructor_id", (term, term, term))
    else:
        cur.execute("SELECT * FROM Instructor ORDER BY instructor_id")
    instructors = cur.fetchall()
    
    # 2. Search & Fetch Students
    q_stu = request.args.get('q_stu', '').strip()
    if q_stu:
        term = f"%{q_stu}%"
        cur.execute("SELECT * FROM Student WHERE name ILIKE %s OR email ILIKE %s OR student_id ILIKE %s ORDER BY student_id", (term, term, term))
    else:
        cur.execute("SELECT * FROM Student ORDER BY student_id")
    students = cur.fetchall()
    
    # 3. Search & Fetch Courses (With Topics!)
    q_course = request.args.get('q_course', '').strip()
    # Updated query to include STRING_AGG for topics
    course_query = """
        SELECT c.course_id, c.course_name, c.duration_months, c.type, c.description,
               u.univ_id, u.name as univ_name,
               STRING_AGG(t.topic_name, ', ') as topics_str
        FROM Course c
        LEFT JOIN Provided_By pb ON c.course_id = pb.course_id
        LEFT JOIN University u ON pb.univ_id = u.univ_id
        LEFT JOIN Course_Topics ct ON c.course_id = ct.course_id
        LEFT JOIN Topics t ON ct.topic_id = t.topic_id
    """
    
    if q_course:
        term = f"%{q_course}%"
        course_query += " WHERE c.course_name ILIKE %s OR u.name ILIKE %s"
        course_query += " GROUP BY c.course_id, c.course_name, c.duration_months, c.type, c.description, u.univ_id, u.name"
        course_query += " ORDER BY c.course_name"
        cur.execute(course_query, (term, term))
    else:
        course_query += " GROUP BY c.course_id, c.course_name, c.duration_months, c.type, c.description, u.univ_id, u.name"
        course_query += " ORDER BY c.course_name"
        cur.execute(course_query)
        
    course_univ_rows = cur.fetchall()
    
    # 4. Fetch Dropdown Data
    cur.execute("SELECT course_id, course_name FROM Course ORDER BY course_name")
    courses = cur.fetchall()
    cur.execute("SELECT univ_id, name FROM University ORDER BY name")
    universities = cur.fetchall()
    
    # 5. Fetch Relations
    cur.execute("SELECT t.instructor_id, c.course_id, c.course_name FROM Teaches t JOIN Course c ON t.course_id = c.course_id")
    teaches_rows = cur.fetchall()
    cur.execute("SELECT t.student_id, c.course_id, c.course_name FROM Takes t JOIN Course c ON t.course_id = c.course_id")
    takes_rows = cur.fetchall()
    
    cur.close(); conn.close()

    # Organize Relations
    teaches_map = {i['instructor_id']: [] for i in instructors}
    for row in teaches_rows:
        if row['instructor_id'] in teaches_map: teaches_map[row['instructor_id']].append(row)
            
    takes_map = {s['student_id']: [] for s in students}
    for row in takes_rows:
        if row['student_id'] in takes_map: takes_map[row['student_id']].append(row)

    active_tab = 'instructors'
    if q_stu: active_tab = 'students'
    elif q_course: active_tab = 'affiliations'

    return render_template('admin/manage_users.html', 
                           instructors=instructors, students=students,
                           courses=courses, universities=universities,
                           teaches_map=teaches_map, takes_map=takes_map,
                           course_univ_rows=course_univ_rows,
                           active_tab=active_tab)

@app.route('/admin/add_user', methods=['POST'])
def add_user():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    role = request.form['role']
    uid = request.form['user_id']
    name = request.form['name']
    email = request.form['email']
    pwd = request.form['password']
    pwd_hash = generate_password_hash(pwd)
    
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        if role == 'instructor':
            cur.execute("INSERT INTO Instructor (instructor_id, name, email, password_hash) VALUES (%s, %s, %s, %s)",
                        (uid, name, email, pwd_hash))
        elif role == 'student':
            cur.execute("INSERT INTO Student (student_id, name, email, password_hash) VALUES (%s, %s, %s, %s)",
                        (uid, name, email, pwd_hash))
        conn.commit()
        flash(f'Added {role} successfully.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error adding user: {str(e)}', 'danger')
    finally:
        cur.close(); conn.close()
    return redirect(url_for('admin_users'))

@app.route('/admin/edit_user', methods=['POST'])
def edit_user():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    role = request.form.get('role')
    uid = request.form.get('user_id')
    name = request.form.get('name')
    email = request.form.get('email')
    
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        if role == 'instructor':
            cur.execute("UPDATE Instructor SET name=%s, email=%s WHERE instructor_id=%s", (name, email, uid))
        elif role == 'student':
            cur.execute("UPDATE Student SET name=%s, email=%s WHERE student_id=%s", (name, email, uid))
        conn.commit()
        flash(f'{role.capitalize()} details updated.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error updating user: {str(e)}', 'danger')
    finally:
        cur.close(); conn.close()
    return redirect(url_for('admin_users'))

# --- NEW: EDIT COURSE with TOPICS ---
@app.route('/admin/edit_course', methods=['POST'])
def edit_course():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    
    cid = request.form.get('course_id')
    name = request.form.get('name')
    duration = request.form.get('duration')
    ctype = request.form.get('type')
    desc = request.form.get('description')
    topic_input = request.form.get('topic', '').strip()
    
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # 1. Update basic info
        cur.execute("""
            UPDATE Course 
            SET course_name=%s, duration_months=%s, type=%s, description=%s 
            WHERE course_id=%s
        """, (name, duration, ctype, desc, cid))
        
        # 2. Update Topics (Delete all old -> Insert new)
        # This is safer than diffing to ensure clean state
        cur.execute("DELETE FROM Course_Topics WHERE course_id = %s", (cid,))
        
        if topic_input:
            topic_list = [t.strip() for t in topic_input.split(',') if t.strip()]
            for t_name in topic_list:
                # Resolve Topic ID
                cur.execute("SELECT topic_id FROM Topics WHERE LOWER(topic_name) = LOWER(%s)", (t_name,))
                row = cur.fetchone()
                if row: 
                    t_id = row[0]
                else:
                    cur.execute("SELECT COALESCE(MAX(topic_id), 0) + 1 FROM Topics")
                    t_id = cur.fetchone()[0]
                    cur.execute("INSERT INTO Topics (topic_id, topic_name) VALUES (%s, %s)", (t_id, t_name))
                
                # Link
                cur.execute("INSERT INTO Course_Topics (course_id, topic_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", (cid, t_id))

        conn.commit()
        flash('Course details and topics updated.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error updating course: {str(e)}', 'danger')
    finally:
        cur.close(); conn.close()
        
    return redirect(url_for('admin_users'))

# --- NEW: DELETE COURSE ROUTE ---
@app.route('/admin/delete_course/<int:course_id>', methods=['POST'])
def delete_course(course_id):
    if session.get('role') != 'admin': return redirect(url_for('login'))
    
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # Must delete in specific order due to foreign key constraints
        
        # 1. Videos & Notes (depend on Module)
        cur.execute("DELETE FROM Videos WHERE course_id = %s", (course_id,))
        cur.execute("DELETE FROM Notes WHERE course_id = %s", (course_id,))
        
        # 2. Modules (depend on Course)
        cur.execute("DELETE FROM Module WHERE course_id = %s", (course_id,))
        
        # 3. Relationships (Teaches, Takes, Provided_By, Course_Topics, Course_Reference)
        cur.execute("DELETE FROM Teaches WHERE course_id = %s", (course_id,))
        cur.execute("DELETE FROM Takes WHERE course_id = %s", (course_id,))
        cur.execute("DELETE FROM Provided_By WHERE course_id = %s", (course_id,))
        cur.execute("DELETE FROM Course_Topics WHERE course_id = %s", (course_id,))
        cur.execute("DELETE FROM Course_Reference WHERE course_id = %s", (course_id,))
        
        # 4. Finally, the Course itself
        cur.execute("DELETE FROM Course WHERE course_id = %s", (course_id,))
        
        conn.commit()
        flash('Course deleted successfully.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error deleting course: {str(e)}', 'danger')
    finally:
        cur.close(); conn.close()
        
    return redirect(url_for('admin_users'))

@app.route('/admin/add_course', methods=['POST'])
def add_course():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    name = request.form.get('name', '').strip()
    duration = request.form.get('duration')
    c_type = request.form.get('type')
    desc = request.form.get('description', '').strip()
    topic_input = request.form.get('topic', '').strip()

    if not name:
        flash('Course name is required.', 'danger')
        return redirect(url_for('admin_users'))

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT COALESCE(MAX(course_id), 100) + 1 FROM Course")
        new_course_id = cur.fetchone()[0]
        
        cur.execute("""
            INSERT INTO Course (course_id, course_name, duration_months, type, description)
            VALUES (%s, %s, %s, %s, %s)
        """, (new_course_id, name, duration, c_type, desc))
        
        if topic_input:
            topic_list = [t.strip() for t in topic_input.split(',') if t.strip()]
            for t_name in topic_list:
                cur.execute("SELECT topic_id FROM Topics WHERE LOWER(topic_name) = LOWER(%s)", (t_name,))
                row = cur.fetchone()
                if row: t_id = row[0]
                else:
                    cur.execute("SELECT COALESCE(MAX(topic_id), 0) + 1 FROM Topics")
                    t_id = cur.fetchone()[0]
                    cur.execute("INSERT INTO Topics (topic_id, topic_name) VALUES (%s, %s)", (t_id, t_name))
                cur.execute("INSERT INTO Course_Topics (course_id, topic_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", (new_course_id, t_id))
        
        conn.commit()
        flash(f'Created course: {name}', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error: {str(e)}', 'danger')
    finally:
        cur.close(); conn.close()
    return redirect(url_for('admin_users'))

@app.route('/admin/add_university', methods=['POST'])
def add_university():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    univ_name = request.form.get('name', '').strip()
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT COALESCE(MAX(univ_id), 0) + 1 FROM University")
        new_id = cur.fetchone()[0]
        cur.execute("INSERT INTO University (univ_id, name) VALUES (%s, %s)", (new_id, univ_name))
        conn.commit()
        flash(f'Added {univ_name}', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error: {str(e)}', 'danger')
    finally:
        cur.close(); conn.close()
    return redirect(url_for('admin_users'))

@app.route('/admin/delete/<user_type>/<user_id>', methods=['POST'])
def delete_user(user_type, user_id):
    if session.get('role') != 'admin': return redirect(url_for('login'))
    if user_type == 'instructor':
        flash('Instructors cannot be removed.', 'danger')
        return redirect(url_for('admin_users'))
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        if user_type == 'student':
            cur.execute("DELETE FROM Takes WHERE student_id = %s", (user_id,))
            cur.execute("DELETE FROM Phone_Numbers_Students WHERE student_id = %s", (user_id,))
            cur.execute("DELETE FROM Student WHERE student_id = %s", (user_id,))
            conn.commit()
            flash('Student deleted.', 'success')
    except Exception as e:
        conn.rollback(); flash(f'Error: {str(e)}', 'danger')
    finally:
        cur.close(); conn.close()
    return redirect(url_for('admin_users'))

@app.route('/admin/modify_relation', methods=['POST'])
def modify_relation():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    rtype = request.form.get('type')
    action = request.form.get('action')
    uid = request.form.get('user_id')
    cid = request.form.get('course_id')
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        if rtype == 'teaches':
            if action == 'add':
                cur.execute("INSERT INTO Teaches (instructor_id, course_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", (uid, cid))
                flash('Instructor assigned.', 'success')
            elif action == 'remove':
                cur.execute("DELETE FROM Teaches WHERE instructor_id = %s AND course_id = %s", (uid, cid))
                flash('Instructor unassigned.', 'info')
        elif rtype == 'takes':
            if action == 'add':
                cur.execute("INSERT INTO Takes (student_id, course_id, date_of_enrollment) VALUES (%s, %s, CURRENT_DATE) ON CONFLICT DO NOTHING", (uid, cid))
                flash('Student enrolled.', 'success')
            elif action == 'remove':
                cur.execute("DELETE FROM Takes WHERE student_id = %s AND course_id = %s", (uid, cid))
                flash('Student removed from course.', 'info')
        conn.commit()
    except Exception as e:
        conn.rollback(); flash(f'Error: {str(e)}', 'danger')
    finally:
        cur.close(); conn.close()
    return redirect(url_for('admin_users'))

@app.route('/admin/update_provided_by', methods=['POST'])
def update_provided_by():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    cid = request.form.get('course_id')
    uid = request.form.get('univ_id')
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT 1 FROM Provided_By WHERE course_id = %s", (cid,))
        if cur.fetchone():
            cur.execute("UPDATE Provided_By SET univ_id = %s WHERE course_id = %s", (uid, cid))
        else:
            cur.execute("INSERT INTO Provided_By (course_id, univ_id) VALUES (%s, %s)", (cid, uid))
        conn.commit()
        flash('Affiliation updated.', 'success')
    except Exception as e:
        conn.rollback(); flash(f'Error: {str(e)}', 'danger')
    finally:
        cur.close(); conn.close()
    return redirect(url_for('admin_users'))

# --- Instructor Routes ---
@app.route('/instructor/dashboard')
def instructor_dashboard():
    if session.get('role') != 'instructor': return redirect(url_for('login'))
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("""
        SELECT c.course_id as id, c.course_name as title,
               (SELECT COUNT(*) FROM Takes t WHERE t.course_id = c.course_id) as students_count
        FROM Course c JOIN Teaches t ON c.course_id = t.course_id
        WHERE t.instructor_id = %s ORDER BY c.course_name
    """, (session['user_id'],))
    courses = cur.fetchall()
    cur.close(); conn.close()
    return render_template('instructor/dashboard.html', courses=courses)

@app.route('/instructor/profile')
def instructor_profile():
    if session.get('role') != 'instructor': return redirect(url_for('login'))
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM Instructor WHERE instructor_id = %s", (session['user_id'],))
    instructor = cur.fetchone()
    cur.close(); conn.close()
    if not instructor: session.clear(); return redirect(url_for('login'))
    return render_template('instructor/profile.html', instructor=dict(instructor))

@app.route('/instructor/course/<int:course_id>', methods=['GET', 'POST'])
def instructor_course_manage(course_id):
    if session.get('role') != 'instructor': return redirect(url_for('login'))
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT 1 FROM Teaches WHERE instructor_id = %s AND course_id = %s", (session['user_id'], course_id))
    if not cur.fetchone():
        cur.close(); conn.close(); flash('Access Denied', 'danger'); return redirect(url_for('instructor_dashboard'))

    if request.method == 'POST':
        action = request.form.get('action')
        try:
            if action == 'add_module':
                cur.execute("INSERT INTO Module (course_id, module_seq_no, title) VALUES (%s, %s, %s)",
                            (course_id, int(request.form.get('module_seq_no')), request.form.get('title')))
            elif action == 'add_video':
                cur.execute("INSERT INTO Videos (course_id, module_seq_no, video_seq_no, url) VALUES (%s, %s, %s, %s)",
                            (course_id, int(request.form.get('module_seq_no')), int(request.form.get('video_seq_no')), request.form.get('url')))
            elif action == 'add_note':
                cur.execute("INSERT INTO Notes (course_id, module_seq_no, note_seq_no, url) VALUES (%s, %s, %s, %s)",
                            (course_id, int(request.form.get('module_seq_no')), int(request.form.get('note_seq_no')), request.form.get('url')))
            elif action == 'update_textbook':
                book_name = request.form.get('book_name')
                if book_name:
                    cur.execute("SELECT COALESCE(MAX(book_id), 0) + 1 as next_id FROM Books")
                    bid = cur.fetchone()['next_id']
                    cur.execute("INSERT INTO Books (book_id, name) VALUES (%s, %s)", (bid, book_name))
                    cur.execute("INSERT INTO Course_Reference (course_id, book_id) VALUES (%s, %s) ON CONFLICT (course_id) DO UPDATE SET book_id = %s", (course_id, bid, bid))
            conn.commit(); flash('Success', 'success')
        except Exception as e:
            conn.rollback(); flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('instructor_course_manage', course_id=course_id))

    cur.execute("SELECT * FROM Course WHERE course_id = %s", (course_id,))
    course = cur.fetchone()
    cur.execute("SELECT * FROM Module WHERE course_id = %s ORDER BY module_seq_no", (course_id,))
    modules = []
    for m in cur.fetchall():
        m_dict = dict(m)
        cur.execute("SELECT * FROM Videos WHERE course_id=%s AND module_seq_no=%s ORDER BY video_seq_no", (course_id, m['module_seq_no']))
        m_dict['videos'] = [dict(v) for v in cur.fetchall()]
        cur.execute("SELECT * FROM Notes WHERE course_id=%s AND module_seq_no=%s ORDER BY note_seq_no", (course_id, m['module_seq_no']))
        m_dict['notes'] = [dict(n) for n in cur.fetchall()]
        modules.append(m_dict)
    cur.execute("SELECT b.name FROM Course_Reference cr JOIN Books b ON cr.book_id = b.book_id WHERE cr.course_id = %s", (course_id,))
    book = cur.fetchone()
    textbook = {'name': book['name']} if book else None
    cur.execute("SELECT s.student_id, s.name FROM Takes t JOIN Student s ON t.student_id = s.student_id WHERE t.course_id = %s", (course_id,))
    students = [dict(s) for s in cur.fetchall()]
    cur.close(); conn.close()
    return render_template('instructor/course_manage.html', course=dict(course), modules=modules, textbook=textbook, students=students)

# --- Analyst Routes ---
@app.route('/analyst/dashboard')
def analyst_dashboard():
    if session.get('role') != 'analyst': return redirect(url_for('login'))
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT COUNT(*) as count FROM Student"); stats = {'total_students': cur.fetchone()['count']}
    cur.execute("SELECT COUNT(*) as count FROM Course"); stats['total_courses'] = cur.fetchone()['count']
    cur.execute("SELECT AVG(evaluation_score) as avg FROM Takes"); res = cur.fetchone()
    stats['avg_score'] = round(res['avg'], 2) if res['avg'] else 0
    cur.execute("SELECT c.course_name, COUNT(t.student_id) as c FROM Course c LEFT JOIN Takes t ON c.course_id = t.course_id GROUP BY c.course_id, c.course_name")
    data = cur.fetchall()
    chart_data = {'course_names': [r['course_name'] for r in data], 'enrollment_counts': [r['c'] for r in data]}
    cur.execute("SELECT SUM(CASE WHEN evaluation_score >= 85 THEN 1 ELSE 0 END) as h, SUM(CASE WHEN evaluation_score >= 60 AND evaluation_score < 85 THEN 1 ELSE 0 END) as m, SUM(CASE WHEN evaluation_score < 60 THEN 1 ELSE 0 END) as l FROM Takes")
    p = cur.fetchone()
    chart_data['performance_dist'] = [p['h'] or 0, p['m'] or 0, p['l'] or 0]
    cur.close(); conn.close()
    return render_template('analyst/dashboard.html', stats=stats, chart_data=chart_data)

# --- Student Routes ---
@app.route('/student/dashboard')
def student_dashboard():
    if session.get('role') != 'student': return redirect(url_for('login'))
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT name FROM University LIMIT 1")
    uni_row = cur.fetchone()
    uname = uni_row['name'] if uni_row else "Tech University"
    cur.execute("SELECT t.course_id as id, c.course_name as title, t.evaluation_score FROM Takes t JOIN Course c ON t.course_id = c.course_id WHERE t.student_id = %s", (session['user_id'],))
    enrollments = []
    for row in cur.fetchall():
        enrollments.append({'id': row['id'], 'title': row['title'], 'org': uname, 'image': "https://placehold.co/600x400?text="+row['title'].replace(" ", "+"), 'progress': int(row['evaluation_score']) if row['evaluation_score'] else 0})
    cur.close(); conn.close()
    return render_template('student/dashboard.html', enrollments=enrollments)

@app.route('/student/home')
def student_home():
    if session.get('role') != 'student': return redirect(url_for('login'))
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM Course"); courses = []
    for c in cur.fetchall():
        courses.append({'id': c['course_id'], 'title': c['course_name'], 'org': 'Tech University', 'image': 'https://placehold.co/600x400', 'type': c['type']})
    cur.close(); conn.close()
    return render_template('student/home.html', popular=courses, recommended=courses)

@app.route('/student/course/<int:course_id>')
def student_course_view(course_id):
    if session.get('role') != 'student': return redirect(url_for('login'))
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM Course WHERE course_id=%s", (course_id,))
    c = cur.fetchone()
    if not c: return "Not Found", 404
    course_data = {'title': c['course_name'], 'desc': c['description'], 'duration': f"{c['duration_months']} Months", 'university': 'Tech Univ', 'topic': c['type'], 'modules': [], 'instructor': {'name': 'TBA', 'specialization': 'N/A', 'image': 'https://placehold.co/100x100'}, 'textbook': {'title': 'TBA', 'authors': ''}}
    cur.close(); conn.close()
    return render_template('student/course_details.html', course=course_data)

@app.route('/student/profile')
def student_profile():
    if session.get('role') != 'student': return redirect(url_for('login'))
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM Student WHERE student_id=%s", (session['user_id'],))
    s = cur.fetchone(); cur.close(); conn.close()
    if not s: session.clear(); return redirect(url_for('login'))
    student = dict(s); student['phones'] = ['+91 99999 88888']; student['age'] = '20'
    return render_template('student/profile.html', student=student)

if __name__ == '__main__':
    app.run(debug=True)