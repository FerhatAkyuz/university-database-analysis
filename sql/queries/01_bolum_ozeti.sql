-- Soru: Her bölümün öğrenci, mezun, ayrılan sayıları ve ortalama giriş puanı nedir?
-- Kavramlar: INNER JOIN, GROUP BY, koşullu toplama (SUM + CASE), LEFT JOIN ile ortalama GANO
SELECT f.name                                                     AS fakulte,
       d.name                                                     AS bolum,
       COUNT(*)                                                   AS ogrenci,
       SUM(CASE WHEN s.status = 'aktif' THEN 1 ELSE 0 END)        AS aktif,
       SUM(CASE WHEN s.status = 'mezun' THEN 1 ELSE 0 END)        AS mezun,
       SUM(CASE WHEN s.status IN ('ayrıldı', 'ilişiği kesildi') THEN 1 ELSE 0 END) AS ayrilan,
       ROUND(AVG(s.entrance_score), 1)                            AS ort_giris_puani,
       ROUND(AVG(g.gpa), 2)                                       AS ort_gano
FROM students s
JOIN departments d    ON d.department_id = s.department_id
JOIN faculties f      ON f.faculty_id = d.faculty_id
LEFT JOIN v_student_gpa g ON g.student_id = s.student_id
GROUP BY f.name, d.name
ORDER BY ort_giris_puani DESC;
