# Інженерія знань та семантичного пошуку в інтелектуальних системах

Наскрізний семестровий проєкт з дисципліни **«Інженерія знань та семантичного пошуку в інтелектуальних системах»** (ХНТУ, кафедра програмних засобів і технологій).

**Виконав:** Горбик Станіслав Олегович

## Предметна область
**Тема № 4 — Рекомендаційна система контенту (стрімінг фільмів)** (`cinema`).

## Структура репозиторію
- `lab1/` — Лабораторна робота № 1: класичні моделі представлення знань (продукційна, фреймова, семантична мережа), звіт `.docx`, шпаргалка до захисту.
- `lab2/` — Лабораторна робота № 2: проєктування таксономії та онтології в Protégé (`build_ontology_v2.py`, звіт `.docx`, шпаргалка до захисту).
- `lab3/` — Лабораторна робота № 3: формалізація онтології мовою OWL 2 DL (`build_ontology_v3.py`, перевірка HermiT, звіт `.docx`, шпаргалка до захисту).
- `lab4/` — Лабораторна робота № 4: гібридна база знань (OWL + SWRL без/з `swrlb:` + продукційний рушій `kb_engine.py`, `kb_cinema.py`, тести `test_kb_cinema.py`, звіт `.docx`, шпаргалка).
- `lab5/` — Лабораторна робота № 5: перевірка й налагодження онтології reasoner-ами (`build_ontology_v5.py`, `defects_experiments.py`, `reason_check.py`, `scale_benchmark.py`, `test_onto_cinema.py`, звіт `.docx`, шпаргалка).
- `lab6/` — Лабораторна робота № 6: граф знань у Neo4j (`onto_to_neo4j.py`, `check_graph.py`, `queries_cinema.cypher`, `run_queries.py`, `scale_graph.py`, звіт `.docx`, шпаргалка).
- `lab7/` — Лабораторна робота № 7: семантичний пошук у GraphDB + SPARQL + TF-IDF/BM25/n-грами + векторний (Sentence-BERT) і гібридний пошук RRF (`store.py`, `run_sparql.py`, `add_texts.py`, `search.py`, `queries_cinema.rq`, `gold_cinema.csv`, звіт `.docx`, шпаргалка).
- `lab8/` — Лабораторна робота № 8: прототип інтелектуальної пошукової та рекомендаційної системи, інтеграція з Wikidata (`skos:exactMatch`, `linked_data.py`), ознаки схожості, персональні рекомендації, консольний прототип `app.py`, оцінювання й ablation study (`add_triples.py`, `recommend.py`, звіт `.docx`, шпаргалка).
- `course_project/` — Курсовий проєкт (Напрям Б — Knowledge Graph Embeddings): дослідження та промислове розширення рекомендатора на базі `Node2Vec` (PyTorch) і `PyKEEN` (`TransE`, `DistMult`, `RotatE`) в умовах розрідженого графа знань (`kg_dataset.py`, `kge_recommender.py`, `run_experiments.py`, `build_report.py`, `Пояснювальна_записка_КП.docx`, шпаргалка).
- `docker-compose.yml` — контейнери Neo4j 5 Community та Ontotext GraphDB 10.8.14 Free для Лаб. 6–8.
- `ontology/` — послідовні версії онтології OWL (`cinema_v2.owl` → `cinema_v8.owl`).

## Прогрес виконання
- [x] Лабораторна робота № 1 — Класичні моделі представлення знань (`lab1/`)
- [x] Лабораторна робота № 2 — Проєктування таксономії та онтології в Protégé (`lab2/`, `ontology/cinema_v2.owl`)
- [x] Лабораторна робота № 3 — Формалізація онтології мовою OWL (`lab3/`, `ontology/cinema_v3.owl`)
- [x] Лабораторна робота № 4 — Гібридна база знань і механізм виведення (SWRL + Python) (`lab4/`, `ontology/cinema_v4.owl`, `ontology/cinema_rules.swrl`)
- [x] Лабораторна робота № 5 — Перевірка й налагодження онтології reasoner-ами (`lab5/`, `ontology/cinema_v5.owl`)
- [x] Лабораторна робота № 6 — Граф знань у Neo4j (`lab6/`, `docker-compose.yml`)
- [x] Лабораторна робота № 7 — Семантичний пошук (GraphDB + SPARQL + векторний/гібридний пошук) (`lab7/`, `ontology/cinema_v7.owl`)
- [x] Лабораторна робота № 8 — Прототип пошукової/рекомендаційної системи + Wikidata (`lab8/`, `ontology/cinema_v8.owl`)
- [x] Курсовий проєкт — Напрям Б: Knowledge Graph Embeddings (`course_project/`)

## Швидкий запуск
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Лаб. 1
.venv/bin/python lab1/cinema_models.py
.venv/bin/python lab1/build_report.py

# Лаб. 2
.venv/bin/python lab2/build_ontology_v2.py
.venv/bin/python lab2/build_report.py

# Лаб. 3
.venv/bin/python lab3/build_ontology_v3.py
.venv/bin/python lab3/build_report.py

# Лаб. 4
.venv/bin/python lab4/build_ontology_v4.py
.venv/bin/python lab4/kb_cinema.py
.venv/bin/python lab4/test_kb_cinema.py
.venv/bin/python lab4/build_report.py

# Лаб. 5
.venv/bin/python lab5/build_ontology_v5.py
.venv/bin/python lab5/defects_experiments.py
.venv/bin/python lab5/test_onto_cinema.py
.venv/bin/python lab5/reason_check.py ontology/cinema_v5.owl ontology/cinema_rules.swrl 5
.venv/bin/python lab5/build_report.py

# Лаб. 6 (Neo4j у Docker)
NEO4J_PASSWORD=cinema_lab_2026 docker compose up -d neo4j
export NEO4J_URI="neo4j://localhost:7687" NEO4J_USER="neo4j" NEO4J_PASSWORD="cinema_lab_2026"
.venv/bin/python lab6/onto_to_neo4j.py ontology/cinema_v5.owl ontology/cinema_rules.swrl --clear
.venv/bin/python lab6/check_graph.py ontology/cinema_v5.owl ontology/cinema_rules.swrl
.venv/bin/python lab6/run_queries.py lab6/queries_cinema.cypher
.venv/bin/python lab6/run_profile_experiment.py
.venv/bin/python lab6/build_report.py

# Лаб. 7 (GraphDB Free у Docker + SPARQL + семантичний/векторний/гібридний пошук)
docker compose up -d neo4j graphdb
.venv/bin/python lab7/add_texts.py ontology/cinema_v5.owl lab7/texts_cinema.csv ontology/cinema_v7.owl ontology/cinema_rules.swrl
export SPARQL_ENDPOINT="http://localhost:7200/repositories/cinema"
.venv/bin/python lab7/store.py
.venv/bin/python lab7/run_sparql.py lab7/queries_cinema.rq
.venv/bin/python lab7/run_sparql.py lab7/queries_cinema.rq --explicit
cd lab7 && ../.venv/bin/python search.py search_cinema.json build --vectors
cd lab7 && ../.venv/bin/python search.py search_cinema.json eval gold_cinema.csv --k 3
.venv/bin/python lab7/build_report.py

# Лаб. 8 (Wikidata + рекомендації + консольний прототип app.py)
.venv/bin/python lab8/add_triples.py ontology/cinema_v7.owl lab8/triples_cinema.csv ontology/cinema_v8.owl ontology/cinema_rules.swrl
cd lab8 && ../.venv/bin/python linked_data.py search_cinema.json links
cd lab8 && ../.venv/bin/python recommend.py search_cinema.json eval gold_rec_cinema.csv --k 3
cd lab8 && ../.venv/bin/python app.py search_cinema.json < commands_cinema.txt
.venv/bin/python lab8/build_report.py

# Курсовий проєкт (Напрям Б — Knowledge Graph Embeddings)
.venv/bin/python course_project/run_experiments.py
.venv/bin/python course_project/build_report.py
```
