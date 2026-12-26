-- Soru: Öğrenciler dersleri kaçıncı denemede geçiyor? Tekrar sayısı bölümlere göre nasıl değişiyor?
-- Kavramlar: CTE ile ders-öğrenci düzeyine indirgeme, MAX, iç içe toplama
WITH deneme AS (
    SELECT e.student_id, s.course_id, MAX(e.attempt_no) AS deneme_sayisi,
           MAX(g.is_passing) AS gecti
    FROM enrollments e
    JOIN sections s    ON s.section_id = e.section_id
    JOIN grade_scale g ON g.letter = e.letter_grade
    GROUP BY e.student_id, s.course_id
)
SELECT d.name                                                         AS bolum,
       ROUND(AVG(CASE WHEN x.deneme_sayisi = 1 AND x.gecti = 1 THEN 1.0 ELSE 0 END) * 100, 1) AS ilk_denemede_gecme,
       ROUND(AVG(x.deneme_sayisi), 3)                                AS ort_deneme,
       MAX(x.deneme_sayisi)                                          AS en_cok_deneme
FROM deneme x
JOIN students st   ON st.student_id = x.student_id
JOIN departments d ON d.department_id = st.department_id
GROUP BY d.name
ORDER BY ilk_denemede_gecme;
