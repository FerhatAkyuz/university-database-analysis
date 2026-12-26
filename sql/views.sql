-- =============================================================================
-- Analiz view'ları
-- =============================================================================

-- Her kaydın dönem ve ders bilgisiyle birlikte düz hâli (en sık kullanılan JOIN)
CREATE VIEW v_enrollment_detail AS
SELECT e.enrollment_id, e.student_id, e.attempt_no, e.attendance_pct, e.score, e.letter_grade,
       g.grade_point, g.is_passing,
       s.section_id, s.term_id, s.instructor_id, s.classroom_id, s.start_time, s.weekday,
       c.course_id, c.code AS course_code, c.name AS course_name, c.category, c.ects,
       c.department_id AS course_department_id
FROM enrollments e
JOIN grade_scale g ON g.letter = e.letter_grade
JOIN sections    s ON s.section_id = e.section_id
JOIN courses     c ON c.course_id = s.course_id;

-- Bir dersin en son denemesi geçerlidir (tekrarda eski not ortalamadan düşer)
CREATE VIEW v_latest_attempt AS
SELECT *
FROM (
    SELECT d.*,
           ROW_NUMBER() OVER (PARTITION BY d.student_id, d.course_id ORDER BY d.term_id DESC) AS rn
    FROM v_enrollment_detail d
)
WHERE rn = 1;

-- Genel not ortalaması (GANO): AKTS ağırlıklı, son denemelere göre
CREATE VIEW v_student_gpa AS
SELECT st.student_id, st.student_no, st.department_id, st.cohort_year, st.status,
       COUNT(la.course_id)                                         AS courses_taken,
       SUM(CASE WHEN la.is_passing = 1 THEN la.ects ELSE 0 END)     AS ects_earned,
       ROUND(SUM(la.grade_point * la.ects) * 1.0 / SUM(la.ects), 2) AS gpa
FROM students st
JOIN v_latest_attempt la ON la.student_id = st.student_id
GROUP BY st.student_id;

-- Şube özetleri
CREATE VIEW v_section_stats AS
SELECT s.section_id, s.course_id, s.term_id, s.instructor_id, s.classroom_id, s.start_time,
       COUNT(e.enrollment_id)            AS students,
       ROUND(AVG(e.score), 2)            AS mean_score,
       ROUND(AVG(g.is_passing), 4)       AS pass_rate,
       ROUND(AVG(e.attendance_pct), 2)   AS mean_attendance
FROM sections s
JOIN enrollments e ON e.section_id = s.section_id
JOIN grade_scale g ON g.letter = e.letter_grade
GROUP BY s.section_id;
