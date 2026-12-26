-- =============================================================================
-- Üniversite veritabanı şeması (SQLite)
-- 15 tablo · yabancı anahtarlar · CHECK kısıtları · indeksler
-- Çalıştırma: sqlite3 university.db < sql/schema.sql   (PRAGMA foreign_keys = ON)
-- =============================================================================
PRAGMA foreign_keys = ON;

-- ----------------------------------------------------------------- Örgüt yapısı
CREATE TABLE faculties (
    faculty_id      INTEGER PRIMARY KEY,
    code            TEXT    NOT NULL UNIQUE,
    name            TEXT    NOT NULL UNIQUE,
    is_academic     INTEGER NOT NULL DEFAULT 1 CHECK (is_academic IN (0, 1))   -- 0: rektörlüğe bağlı ortak ders birimleri
);

CREATE TABLE departments (
    department_id   INTEGER PRIMARY KEY,
    faculty_id      INTEGER NOT NULL REFERENCES faculties(faculty_id),
    code            TEXT    NOT NULL UNIQUE,                 -- ders kodu öneki: BIL, MAK, ...
    name            TEXT    NOT NULL UNIQUE,
    annual_quota    INTEGER NOT NULL CHECK (annual_quota >= 0),
    founded_year    INTEGER NOT NULL CHECK (founded_year BETWEEN 1950 AND 2025)
);

CREATE TABLE instructors (
    instructor_id   INTEGER PRIMARY KEY,
    department_id   INTEGER NOT NULL REFERENCES departments(department_id),
    title           TEXT    NOT NULL CHECK (title IN ('Prof. Dr.', 'Doç. Dr.', 'Dr. Öğr. Üyesi', 'Öğr. Gör.')),
    first_name      TEXT    NOT NULL,
    last_name       TEXT    NOT NULL,
    hire_year       INTEGER NOT NULL CHECK (hire_year BETWEEN 1980 AND 2025)
);

-- ----------------------------------------------------------------- Öğrenciler
CREATE TABLE terms (
    term_id         INTEGER PRIMARY KEY,                     -- 1, 2, ... kronolojik sıra
    academic_year   TEXT    NOT NULL,                        -- '2016-2017'
    season          TEXT    NOT NULL CHECK (season IN ('Güz', 'Bahar')),
    start_date      TEXT    NOT NULL,
    end_date        TEXT    NOT NULL,
    UNIQUE (academic_year, season),
    CHECK (end_date > start_date)
);

CREATE TABLE students (
    student_id      INTEGER PRIMARY KEY,
    student_no      TEXT    NOT NULL UNIQUE,                 -- yıl + bölüm + sıra: 2019104037
    first_name      TEXT    NOT NULL,
    last_name       TEXT    NOT NULL,
    gender          TEXT    NOT NULL CHECK (gender IN ('K', 'E')),
    birth_year      INTEGER NOT NULL,
    hometown        TEXT    NOT NULL,
    department_id   INTEGER NOT NULL REFERENCES departments(department_id),
    cohort_year     INTEGER NOT NULL CHECK (cohort_year BETWEEN 2010 AND 2025),
    entrance_score  REAL    NOT NULL CHECK (entrance_score BETWEEN 150 AND 560),   -- YKS yerleştirme puanı
    income_group    TEXT    NOT NULL CHECK (income_group IN ('düşük', 'orta', 'yüksek')),
    advisor_id      INTEGER NOT NULL REFERENCES instructors(instructor_id),
    status          TEXT    NOT NULL CHECK (status IN ('aktif', 'mezun', 'ayrıldı', 'ilişiği kesildi')),
    exit_term_id    INTEGER REFERENCES terms(term_id),
    CHECK ((status = 'aktif') = (exit_term_id IS NULL))
);

-- ----------------------------------------------------------------- Müfredat
CREATE TABLE courses (
    course_id       INTEGER PRIMARY KEY,
    department_id   INTEGER NOT NULL REFERENCES departments(department_id),   -- dersi veren birim
    code            TEXT    NOT NULL UNIQUE,
    name            TEXT    NOT NULL,
    category        TEXT    NOT NULL CHECK (category IN ('ortak', 'zorunlu', 'seçmeli', 'bitirme')),
    ects            INTEGER NOT NULL CHECK (ects BETWEEN 1 AND 15),
    season          TEXT    NOT NULL CHECK (season IN ('Güz', 'Bahar'))        -- dersin açıldığı dönem
);

CREATE TABLE curriculum (                                   -- bölüm × ders (ortak dersler birden çok bölümde)
    department_id   INTEGER NOT NULL REFERENCES departments(department_id),
    course_id       INTEGER NOT NULL REFERENCES courses(course_id),
    semester        INTEGER NOT NULL CHECK (semester BETWEEN 1 AND 8),
    PRIMARY KEY (department_id, course_id)
);

CREATE TABLE prerequisites (
    course_id        INTEGER NOT NULL REFERENCES courses(course_id),
    prereq_course_id INTEGER NOT NULL REFERENCES courses(course_id),
    PRIMARY KEY (course_id, prereq_course_id),
    CHECK (course_id <> prereq_course_id)
);

-- ----------------------------------------------------------------- Ders açma
CREATE TABLE classrooms (
    classroom_id    INTEGER PRIMARY KEY,
    building        TEXT    NOT NULL,
    code            TEXT    NOT NULL UNIQUE,
    capacity        INTEGER NOT NULL CHECK (capacity > 0),
    room_type       TEXT    NOT NULL CHECK (room_type IN ('derslik', 'amfi', 'laboratuvar', 'stüdyo'))
);

CREATE TABLE sections (
    section_id      INTEGER PRIMARY KEY,
    course_id       INTEGER NOT NULL REFERENCES courses(course_id),
    term_id         INTEGER NOT NULL REFERENCES terms(term_id),
    section_no      INTEGER NOT NULL CHECK (section_no >= 1),
    instructor_id   INTEGER NOT NULL REFERENCES instructors(instructor_id),
    classroom_id    INTEGER NOT NULL REFERENCES classrooms(classroom_id),
    weekday         TEXT    NOT NULL CHECK (weekday IN ('Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma')),
    start_time      TEXT    NOT NULL CHECK (start_time IN ('08:30', '10:30', '13:30', '15:30')),
    UNIQUE (course_id, term_id, section_no)
);

-- ----------------------------------------------------------------- Notlar
CREATE TABLE grade_scale (                                  -- 4'lük sistem, mutlak değerlendirme
    letter          TEXT    PRIMARY KEY,
    grade_point     REAL    NOT NULL CHECK (grade_point BETWEEN 0 AND 4),
    min_score       REAL    NOT NULL,
    is_passing      INTEGER NOT NULL CHECK (is_passing IN (0, 1)),
    description     TEXT    NOT NULL
);

CREATE TABLE enrollments (
    enrollment_id   INTEGER PRIMARY KEY,
    student_id      INTEGER NOT NULL REFERENCES students(student_id),
    section_id      INTEGER NOT NULL REFERENCES sections(section_id),
    attempt_no      INTEGER NOT NULL CHECK (attempt_no >= 1),
    attendance_pct  REAL    NOT NULL CHECK (attendance_pct BETWEEN 0 AND 100),
    midterm         REAL    CHECK (midterm BETWEEN 0 AND 100),
    final_exam      REAL    CHECK (final_exam BETWEEN 0 AND 100),
    score           REAL    NOT NULL CHECK (score BETWEEN 0 AND 100),
    letter_grade    TEXT    NOT NULL REFERENCES grade_scale(letter),
    UNIQUE (student_id, section_id)
);

CREATE TABLE term_records (                                 -- dönem sonu akademik durum (YANO/GANO)
    student_id      INTEGER NOT NULL REFERENCES students(student_id),
    term_id         INTEGER NOT NULL REFERENCES terms(term_id),
    semester_no     INTEGER NOT NULL CHECK (semester_no >= 1),
    ects_attempted  INTEGER NOT NULL CHECK (ects_attempted >= 0),
    ects_earned     INTEGER NOT NULL CHECK (ects_earned BETWEEN 0 AND ects_attempted),
    term_gpa        REAL    NOT NULL CHECK (term_gpa BETWEEN 0 AND 4),     -- YANO
    cumulative_gpa  REAL    NOT NULL CHECK (cumulative_gpa BETWEEN 0 AND 4),  -- GANO
    standing        TEXT    NOT NULL CHECK (standing IN ('normal', 'sınamalı', 'onur', 'yüksek onur')),
    PRIMARY KEY (student_id, term_id)
);

-- ----------------------------------------------------------------- Burslar
CREATE TABLE scholarships (
    scholarship_id  INTEGER PRIMARY KEY,
    name            TEXT    NOT NULL UNIQUE,
    kind            TEXT    NOT NULL CHECK (kind IN ('başarı', 'ihtiyaç')),
    monthly_amount  REAL    NOT NULL CHECK (monthly_amount > 0)
);

CREATE TABLE student_scholarships (
    student_id      INTEGER NOT NULL REFERENCES students(student_id),
    scholarship_id  INTEGER NOT NULL REFERENCES scholarships(scholarship_id),
    start_term_id   INTEGER NOT NULL REFERENCES terms(term_id),
    end_term_id     INTEGER REFERENCES terms(term_id),
    PRIMARY KEY (student_id, scholarship_id),
    CHECK (end_term_id IS NULL OR end_term_id >= start_term_id)
);

-- ----------------------------------------------------------------- İndeksler
CREATE INDEX ix_students_dept        ON students(department_id, cohort_year);
CREATE INDEX ix_sections_term        ON sections(term_id, course_id);
CREATE INDEX ix_sections_instructor  ON sections(instructor_id);
CREATE INDEX ix_enrollments_student  ON enrollments(student_id);
CREATE INDEX ix_enrollments_section  ON enrollments(section_id);
CREATE INDEX ix_curriculum_course    ON curriculum(course_id);
CREATE INDEX ix_term_records_term    ON term_records(term_id);
