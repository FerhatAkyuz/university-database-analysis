-- Soru: Ön koşulunu geçmeden bir derse kaydolmuş öğrenci var mı? (iş kuralı denetimi; 0 olmalı)
-- Kavramlar: NOT EXISTS ile ilişkili alt sorgu, kural ihlali avı
SELECT COUNT(*) AS ihlal
FROM enrollments e
JOIN sections s       ON s.section_id = e.section_id
JOIN prerequisites p  ON p.course_id = s.course_id
WHERE NOT EXISTS (
    SELECT 1
    FROM enrollments e2
    JOIN sections s2    ON s2.section_id = e2.section_id
    JOIN grade_scale g2 ON g2.letter = e2.letter_grade
    WHERE e2.student_id = e.student_id
      AND s2.course_id = p.prereq_course_id
      AND g2.is_passing = 1
      AND s2.term_id < s.term_id
);
