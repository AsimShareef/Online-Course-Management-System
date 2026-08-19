-- 1. Users (Admin & Analyst)
CREATE TABLE Administrator (
    user_id VARCHAR(50) PRIMARY KEY,
    password_hash VARCHAR(255) NOT NULL
);

CREATE TABLE Data_Analyst (
    user_id VARCHAR(50) PRIMARY KEY,
    password_hash VARCHAR(255) NOT NULL
);

-- 2. Core Entities
CREATE TABLE University (
    univ_id INT PRIMARY KEY,
    name VARCHAR(255) NOT NULL
);

CREATE TABLE Instructor (
    instructor_id VARCHAR(50) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    origin VARCHAR(100),
    dob DATE,
    password_hash VARCHAR(255) NOT NULL,
    specialization VARCHAR(255)
);

CREATE TABLE Student (
    student_id VARCHAR(50) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    skill_level VARCHAR(50),
    name VARCHAR(255),
    origin VARCHAR(100),
    dob DATE,
    password_hash VARCHAR(255) NOT NULL
);

-- 3. Contact Info (Multi-valued attributes)
CREATE TABLE Phone_Numbers_Students (
    student_id VARCHAR(50),
    phone_number VARCHAR(20),
    PRIMARY KEY (student_id, phone_number),
    FOREIGN KEY (student_id) REFERENCES Student(student_id)
);

CREATE TABLE Phone_Numbers_Instructor (
    instructor_id VARCHAR(50),
    phone_number VARCHAR(20),
    PRIMARY KEY (instructor_id, phone_number),
    FOREIGN KEY (instructor_id) REFERENCES Instructor(instructor_id)
);

-- 4. Course Materials
CREATE TABLE Books (
    book_id INT PRIMARY KEY,
    name VARCHAR(255)
);

CREATE TABLE Book_Authors (
    book_id INT,
    author_name VARCHAR(255),
    PRIMARY KEY (book_id, author_name),
    FOREIGN KEY (book_id) REFERENCES Books(book_id)
);

CREATE TABLE Topics (
    topic_id INT PRIMARY KEY,
    topic_name VARCHAR(255),
    description TEXT
);

-- 5. Main Course Entity
CREATE TABLE Course (
    course_id INT PRIMARY KEY,
    course_name VARCHAR(255),
    duration_months INT,
    type VARCHAR(50),
    description TEXT
);

-- 6. Relationships (Course-related)
CREATE TABLE Provided_By (
    course_id INT PRIMARY KEY,
    univ_id INT,
    FOREIGN KEY (course_id) REFERENCES Course(course_id),
    FOREIGN KEY (univ_id) REFERENCES University(univ_id)
);

CREATE TABLE Course_Reference (
    course_id INT PRIMARY KEY,
    book_id INT,
    FOREIGN KEY (course_id) REFERENCES Course(course_id),
    FOREIGN KEY (book_id) REFERENCES Books(book_id)
);

CREATE TABLE Course_Topics (
    course_id INT,
    topic_id INT,
    PRIMARY KEY (course_id, topic_id),
    FOREIGN KEY (course_id) REFERENCES Course(course_id),
    FOREIGN KEY (topic_id) REFERENCES Topics(topic_id)
);

-- 7. Enrollment & Teaching (The "Actions")
CREATE TABLE Takes (
    student_id VARCHAR(50), 
    course_id INT,
    evaluation_score DECIMAL(5, 2),
    review TEXT,
    date_of_enrollment DATE,
    PRIMARY KEY (student_id, course_id),
    FOREIGN KEY (student_id) REFERENCES Student(student_id),
    FOREIGN KEY (course_id) REFERENCES Course(course_id)
);

CREATE TABLE Teaches (
    instructor_id VARCHAR(50),
    course_id INT,
    PRIMARY KEY (instructor_id, course_id),
    FOREIGN KEY (instructor_id) REFERENCES Instructor(instructor_id),
    FOREIGN KEY (course_id) REFERENCES Course(course_id)
);

-- 8. Course Content Structure (Weak Entities)
CREATE TABLE Module (
    course_id INT,
    module_seq_no INT,
    title VARCHAR(255),
    PRIMARY KEY (course_id, module_seq_no),
    FOREIGN KEY (course_id) REFERENCES Course(course_id)
);

CREATE TABLE Videos (
    course_id INT,
    module_seq_no INT,
    video_seq_no INT,
    url VARCHAR(500),
    PRIMARY KEY (course_id, module_seq_no, video_seq_no),
    FOREIGN KEY (course_id, module_seq_no) REFERENCES Module(course_id, module_seq_no)
);

CREATE TABLE Notes (
    course_id INT,
    module_seq_no INT,
    note_seq_no INT,
    url VARCHAR(500),
    PRIMARY KEY (course_id, module_seq_no, note_seq_no),
    FOREIGN KEY (course_id, module_seq_no) REFERENCES Module(course_id, module_seq_no)
);

-- 9. Password Reset (for Forgot Password flow)
CREATE TABLE Password_Reset_Token (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    user_id VARCHAR(50) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('student', 'instructor')),
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);