# Шпаргалка до захисту Лабораторної роботи № 3 (`cinema`)

**Виконав:** Горбик Станіслав Олегович
Відповіді на 5 контрольних питань із `Лабораторна_робота_3.pdf` для онтології `ontology/cinema_v3.owl`.

---

## Як перевірити в Protégé 5.6.9 перед захистом
1. Відкрийте `ontology/cinema_v3.owl` (`File → Open…`).
2. Запустіть reasoner: `Reasoner → HermiT` → `Reasoner → Start reasoner` (`Cmd+R`).
3. Подивіться на `TopRatedFilm` і `ClassicFilm` (жовті кружечки з трьома лініями = означені класи *Defined Classes*): у панелі `Individuals` (з увімкненим *Inferred*) видно 8 і 5 індивідів відповідно.
4. Відкрийте вкладку `DL Query` (відмітьте *Instances*) і перевірте вирази:
   - `FeatureFilm and (hasGenre value Genre_SciFi)`
   - `TopRatedFilm`
   - `ClassicFilm`
   - `Director and (directed some TopRatedFilm)`
   - `VideoContent and (influencedBy value The_Matrix)`

---

## 1. Чому обрано профіль OWL 2 DL і що б змінилося при виборі іншого профілю?
- **Чому OWL 2 DL:** наша онтологія має компактний розмір (20 класів, ~50 індивідів), але потребує поєднання кваліфікованих обмежень кількості (`directedBy exactly 1 Director`, `hasGenre min 1 Genre`), діапазонів числових даних (`xsd:decimal[>= 8.5]`, `xsd:integer[< 2000]`), аксіом `Equivalent To`, `Disjoint With`, обернених, транзитивних і симетричних властивостей. Тільки **OWL 2 DL** підтримує всі ці конструкції одночасно, зберігаючи розв'язність (decidability).
- **Що змінилося б в інших профілях:**
  - У **OWL 2 EL** (поліноміальний час для великих біомедичних таксономій) заборонені `allValuesFrom` (`MinorUser: userAge only ...`), симетричні властивості (`collaboratedWith`) та `disjoint` через універсальні обмеження.
  - У **OWL 2 QL** (переписування запитів у SQL) заборонені транзитивні властивості (`influencedBy`), обмеження `min/exactly` з класами та визначені класи зі складними числовими діапазонами.
  - У **OWL 2 RL** (орієнтований на правила) є обмеження на синтаксичне положення `someValuesFrom` у правій частині аксіом і підтримку точних обмежень кількості `exactly 1`.

## 2. Різниця між `SubClass Of` (необхідні умови) та `Equivalent To` (необхідні й достатні умови)
- **`SubClass Of` (примітивний клас):** задає лише *необхідну* умову. Наприклад, `FeatureFilm SubClassOf (durationMin some xsd:integer[>= 40])` означає: *якщо об'єкт уже оголошений `FeatureFilm`, то його тривалість ≥ 40 хв*. Проте фільм тривалістю 125 хв (`Spirited_Away`, `AnimatedFilm`) reasoner не переведе в `FeatureFilm`.
- **`Equivalent To` (означений клас):** задає *необхідну й достатню* умову (`≡`). Для `ClassicFilm ≡ FeatureFilm and (releaseYear some xsd:integer[< 2000]) and (imdbRating some xsd:decimal[>= 8.0])` достатньо, щоб індивід належав до `FeatureFilm` і мав `year < 2000`, `rating >= 8.0` — HermiT **автоматично** виводить, що `The_Matrix`, `The_Truman_Show` і `The_Green_Mile` належать до `ClassicFilm`, хоча в `cinema_v2.owl` вони туди явно не вписувалися.

## 3. Приклад несумісних класів (`Disjoint Classes`) і яку помилку це виявляє
- **Приклади в `cinema_v3.owl`:** `FreeUser DisjointWith PremiumUser`, `FeatureFilm DisjointWith AnimatedFilm`, `Content DisjointWith Person`.
- **Яку помилку відловлює:** без `DisjointWith` (через Open-World Assumption) якщо хтось помилково призначить індивіду `Spirited_Away` обидва типи — `AnimatedFilm` і `FeatureFilm` — або `User_Taras` зробить одночасно `FreeUser` і `PremiumUser`, проста таксономія мовчки прийме такий факт. Із `DisjointWith` reasoner HermiT миттєво сигналізує **неконсистентність** онтології (порушення логічної сумісності).

## 4. Обґрунтування транзитивної / симетричної властивості та контрприклад
- **Транзитивна (`influencedBy`):** якщо `Blade_Runner_2049` натхненний `Inception`, а `Inception` натхненний `The_Matrix`, то в ідейній спадкоємності `Blade_Runner_2049` опосередковано зазнав впливу `The_Matrix`. Це підтверджено виведенням HermiT.
- **Симетрична (`collaboratedWith`):** якщо Нолан співпрацював із Ді Капріо, то Ді Капріо співпрацював із Ноланом.
- **Контрприклад (НЕ транзитивна):** `directedBy` (з'єднує `VideoContent` і `Director` — різні домен і діапазон, композиція неможлива), `hasGenre` (інші типи сутностей) або `starsActor` / `watchedContent`.

## 5. Пояснення результату одного з запитів DL Query
- **Запит `Q2`: `TopRatedFilm`** (`FeatureFilm and (imdbRating some xsd:decimal[>= 8.5])`).
- У відповідь потрапили 8 індивідів: `Interstellar` (8.7), `Inception` (8.8), `The_Matrix` (8.7), `The_Dark_Knight` (9.0), `The_Godfather` (9.2), `Pulp_Fiction` (8.9), `Parasite` (8.5), `The_Green_Mile` (8.6).
- **Чому не потрапив `Spirited_Away` (IMDb 8.6)?** Тому що в означенні `TopRatedFilm` першим кон'юнктом стоїть `FeatureFilm`, а `Spirited_Away` належить до `AnimatedFilm`, який оголошено несумісним із `FeatureFilm` (`FeatureFilm DisjointWith AnimatedFilm`). Це точний, математично обґрунтований результат.
