-- Soru: 2024-2025 akademik yılında hocaların ders yükü nasıl dağılıyor?
-- Kavramlar: JOIN + GROUP BY, COUNT(DISTINCT), unvan bazında özet
SELECT i.title                                       AS unvan,
       COUNT(DISTINCT i.instructor_id)               AS hoca,
       ROUND(COUNT(DISTINCT s.section_id) * 1.0 / COUNT(DISTINCT i.instructor_id), 1) AS hoca_basina_sube,
       ROUND(COUNT(e.enrollment_id) * 1.0 / COUNT(DISTINCT i.instructor_id), 0)       AS hoca_basina_ogrenci
FROM instructors i
JOIN sections s    ON s.instructor_id = i.instructor_id
JOIN terms t       ON t.term_id = s.term_id AND t.academic_year = '2024-2025'
JOIN enrollments e ON e.section_id = s.section_id
GROUP BY i.title
ORDER BY hoca_basina_ogrenci DESC;
