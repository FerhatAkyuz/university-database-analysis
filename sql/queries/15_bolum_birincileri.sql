-- Soru: 2020 kohortunda her bölümün en yüksek GANO'lu 3 mezunu kim?
-- Kavramlar: ROW_NUMBER() OVER (PARTITION BY … ORDER BY …), ilk N kayıt problemi
SELECT bolum, sira, ogrenci_no, ad_soyad, gano
FROM (
    SELECT d.name AS bolum, s.student_no AS ogrenci_no, s.first_name || ' ' || s.last_name AS ad_soyad, g.gpa AS gano,
           ROW_NUMBER() OVER (PARTITION BY d.department_id ORDER BY g.gpa DESC, s.student_no) AS sira
    FROM students s
    JOIN v_student_gpa g ON g.student_id = s.student_id
    JOIN departments d   ON d.department_id = s.department_id
    WHERE s.cohort_year = 2020 AND s.status = 'mezun'
)
WHERE sira <= 3
ORDER BY bolum, sira;
