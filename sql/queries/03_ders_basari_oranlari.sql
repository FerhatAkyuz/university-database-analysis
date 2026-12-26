-- Soru: En düşük geçme oranına sahip 15 ders hangileri? (en az 300 kayıt)
-- Kavramlar: çoklu JOIN, HAVING, ortalamayla oran hesabı
SELECT c.code                                   AS ders_kodu,
       c.name                                   AS ders,
       d.name                                   AS bolum,
       COUNT(*)                                 AS kayit,
       ROUND(AVG(g.is_passing) * 100, 1)        AS gecme_orani,
       ROUND(AVG(e.score), 1)                   AS ort_puan,
       ROUND(AVG(CASE WHEN e.letter_grade = 'DZ' THEN 1.0 ELSE 0 END) * 100, 1) AS devamsiz_orani
FROM enrollments e
JOIN sections s     ON s.section_id = e.section_id
JOIN courses c      ON c.course_id = s.course_id
JOIN departments d  ON d.department_id = c.department_id
JOIN grade_scale g  ON g.letter = e.letter_grade
GROUP BY c.course_id
HAVING COUNT(*) >= 300
ORDER BY gecme_orani
LIMIT 15;
