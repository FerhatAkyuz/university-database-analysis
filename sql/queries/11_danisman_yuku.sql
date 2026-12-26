-- Soru: Danışman başına aktif öğrenci sayısı fakültelere göre nasıl? En yüklü 10 danışman kim?
-- Kavramlar: self-join yerine iki aşamalı toplama, NTILE ile çeyreklik
WITH yuk AS (
    SELECT i.instructor_id, i.title || ' ' || i.first_name || ' ' || i.last_name AS danisman,
           d.name AS bolum, COUNT(*) AS aktif_ogrenci
    FROM students s
    JOIN instructors i ON i.instructor_id = s.advisor_id
    JOIN departments d ON d.department_id = i.department_id
    WHERE s.status = 'aktif'
    GROUP BY i.instructor_id
)
SELECT danisman, bolum, aktif_ogrenci,
       NTILE(4) OVER (ORDER BY aktif_ogrenci DESC) AS yuk_ceyregi
FROM yuk
ORDER BY aktif_ogrenci DESC
LIMIT 10;
