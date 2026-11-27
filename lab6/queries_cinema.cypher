// Запити до графа знань предметної області «cinema» (Лабораторна робота № 6).
// Кожен запит закінчується крапкою з комою. Під запитом – очікуваний результат за даними cinema_v5.owl.

// Q1. Пошук вузла за ключем id
MATCH (u:User {id: "User_Olena"})
RETURN u.id AS id, labels(u) AS labels, u.watchedCount AS watchedCount, u.inferredLabels AS inferred;
// очікувано: User_Olena | [Resource, LoyalUser, MatchedPreferenceUser, Person, PremiumContentRequester, PremiumUser, User] | 65 | [LoyalUser, MatchedPreferenceUser, PremiumContentRequester]

// Q2. Перехід через подію: користувач <- сеанс -> відеоконтент
MATCH (u:User)<-[:SESSION_USER]-(s:WatchSession)-[:SESSION_CONTENT]->(f:VideoContent)
RETURN u.id AS user, s.id AS session, f.id AS film
ORDER BY session;
// очікувано: User_Olena|Session_1|Inception; User_Taras|Session_2|Blade_Runner_2049; User_Taras|Session_3|The_Matrix; User_Maria|Session_4|The_Godfather; User_Ivan|Session_5|Parasite

// Q3. Порівняння двох властивостей різних вузлів у межах сеансу (порушення вікового цензу)
MATCH (u:User)<-[:SESSION_USER]-(s:WatchSession)-[:SESSION_CONTENT]->(f:VideoContent)
WHERE u.userAge < f.ageLimit
RETURN u.id AS user, s.id AS session, f.id AS film, u.userAge AS userAge, f.ageLimit AS ageLimit;
// очікувано: User_Taras | Session_2 | Blade_Runner_2049 | 16 | 18

// Q4. Той самий результат за міткою reasoner-а AgeViolationSession (перевірка узгодженості з Q3)
MATCH (s:AgeViolationSession)-[:SESSION_USER]->(u:User),
      (s)-[:SESSION_CONTENT]->(f:VideoContent)
RETURN s.id AS session, u.id AS user, f.id AS film;
// очікувано: Session_2 | User_Taras | Blade_Runner_2049 (збігається з Q3)

// Q5. Агрегація: кількість фільмів у кожному жанрі
MATCH (f:VideoContent)-[:HAS_GENRE]->(g:Genre)
RETURN g.id AS genre, count(f) AS filmsCount, collect(f.id) AS films
ORDER BY filmsCount DESC, genre;
// очікувано: Genre_Drama (10), Genre_SciFi (6), Genre_Crime (4), Genre_Action (3), Genre_Thriller (2), Genre_Animation (1)

// Q6. OPTIONAL MATCH: усі користувачі та кількість сеансів із віковим порушенням
MATCH (u:User)
OPTIONAL MATCH (u)<-[:SESSION_USER]-(s:AgeViolationSession)
RETURN u.id AS user, count(s) AS violations
ORDER BY user;
// очікувано: User_Ivan 0; User_Maria 0; User_Olena 0; User_Taras 1

// Q7. Походження фактів: вузли з виведеними мітками та виведені зв'язки
MATCH (n:Resource)
WHERE size(n.inferredLabels) > 0
RETURN n.id AS id, n.inferredLabels AS inferredLabels
ORDER BY id;
// очікувано: 18 вузлів (10 фільмів, 4 сеанси, 4 користувачі)

// Q8. Найкоротший шлях між двома користувачами (до 6 кроків у будь-якому напрямку)
MATCH p = shortestPath((a:User {id: "User_Olena"})-[*..6]-(b:User {id: "User_Taras"}))
RETURN length(p) AS hops, [n IN nodes(p) | n.id] AS path;
// очікувано: 2 кроки через спільний жанр Genre_SciFi

// Q9. КП (CQ3, Лаб. 2): «Які фільми зняв режисер Christopher_Nolan?»
MATCH (f:VideoContent)-[:DIRECTED_BY]->(d:Director {id: "Christopher_Nolan"})
RETURN f.id AS film, f.releaseYear AS year, f.imdbRating AS rating
ORDER BY year;
// очікувано: The_Dark_Knight (2008), Inception (2010), Interstellar (2014)

// Q10. КП (CQ4, Лаб. 2): «Які фільми належать одночасно до жанру Genre_SciFi і мають настрій Mood_Philosophical?»
MATCH (f:VideoContent)-[:HAS_GENRE]->(:Genre {id: "Genre_SciFi"}),
      (f)-[:HAS_MOOD]->(:Mood {id: "Mood_Philosophical"})
RETURN f.id AS film
ORDER BY film;
// очікувано: Arrival, Blade_Runner_2049, Inception, Interstellar, The_Matrix, The_Truman_Show

// Q11. КП (CQ7, Лаб. 2): «Які фільми поділяють тему Theme_SimulatedReality з фільмом The_Matrix?»
MATCH (m:VideoContent {id: "The_Matrix"})-[:HAS_THEME]->(t:Theme {id: "Theme_SimulatedReality"})<-[:HAS_THEME]-(other:VideoContent)
WHERE other <> m
RETURN other.id AS film
ORDER BY film;
// очікувано: Blade_Runner_2049, The_Truman_Show

// Q12. Заперечення в закритому світі (NOT EXISTS): користувачі, які не переглядали ClassicFilm через ACCESSED_CONTENT
MATCH (u:User)
WHERE NOT EXISTS { (u)-[:ACCESSED_CONTENT]->(:ClassicFilm) }
RETURN u.id AS user
ORDER BY user;
// очікувано: User_Ivan, User_Olena
