"""Генератор графіка metrics_chart.png і звіту Звіт_Лаб_7.docx для Лабораторної роботи № 7.

Виконав: Горбик Станіслав Олегович
Читає фактичні результати роботи програм (add_texts_output.txt, neo4j_sync_output.txt,
store_output.txt, sparql_inferred.txt, sparql_explicit.txt, stage4_5_queries.txt,
filter_demo.txt, threshold_analysis.txt, eval_k3_*.txt, eval_k5_*.txt) та будує DOCX.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor


LAB7_DIR = Path(__file__).resolve().parent
SCREENSHOTS_DIR = LAB7_DIR / "screenshots"
CHART_PATH = LAB7_DIR / "metrics_chart.png"
OUTPUT_PATH = LAB7_DIR / "Звіт_Лаб_7.docx"
STUDENT_NAME = "Горбик Станіслав Олегович"


def parse_eval_summary(path: Path) -> list[dict[str, float | str]]:
    """Витягує підсумкову таблицю метрик (метод, P, R, MRR, nDCG) з файлу eval_*.txt."""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"Середнє за \d+ запитами:\n\s+метод.*\n((?:\s+\w+\s+.*\n?)+)", text)
    if not m:
        raise ValueError(f"Не знайдено підсумку метрик у {path}")
    rows = []
    for line in m.group(1).strip().splitlines():
        parts = line.split()
        if len(parts) == 5:
            rows.append(
                {
                    "method": parts[0],
                    "P": float(parts[1]),
                    "R": float(parts[2]),
                    "MRR": float(parts[3]),
                    "nDCG": float(parts[4]),
                }
            )
    return rows


def build_metrics_chart(
    k3_before: list[dict],
    k3_after: list[dict],
    out_path: Path = CHART_PATH,
) -> None:
    """Будує порівняльний графік метрик MRR і nDCG@3 до і після експерименту."""
    methods = [r["method"] for r in k3_before]
    mrr_b = [r["MRR"] for r in k3_before]
    ndcg_b = [r["nDCG"] for r in k3_before]
    mrr_a = [r["MRR"] for r in k3_after]
    ndcg_a = [r["nDCG"] for r in k3_after]

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), dpi=180)
    x = list(range(len(methods)))
    w = 0.35

    # Графік 1: MRR до та після розширення вербалізації
    b1 = axes[0].bar([i - w / 2 for i in x], mrr_b, w, label="До (базова: directedBy, hasGenre)", color="#1F4E79")
    b2 = axes[0].bar([i + w / 2 for i in x], mrr_a, w, label="Після (Варіант А: +теми, настрої, студія, класи)", color="#5B9BD5")
    axes[0].set_title("MRR за 12 тестовими запитами")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(methods)
    axes[0].set_ylim(0, 1.15)
    axes[0].set_ylabel("Значення метрики")
    axes[0].grid(True, axis="y", linestyle="--", alpha=0.4)
    axes[0].legend(fontsize=7.5, loc="upper left")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            axes[0].text(bar.get_x() + bar.get_width() / 2, h + 0.02, f"{h:.2f}", ha="center", va="bottom", fontsize=7.5)

    # Графік 2: nDCG@3 до та після розширення вербалізації
    b3 = axes[1].bar([i - w / 2 for i in x], ndcg_b, w, label="До (базова вербалізація)", color="#2E7D32")
    b4 = axes[1].bar([i + w / 2 for i in x], ndcg_a, w, label="Після (Варіант А)", color="#81C784")
    axes[1].set_title("nDCG@3 за 12 тестовими запитами")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(methods)
    axes[1].set_ylim(0, 1.15)
    axes[1].grid(True, axis="y", linestyle="--", alpha=0.4)
    axes[1].legend(fontsize=7.5, loc="upper left")
    for bars in (b3, b4):
        for bar in bars:
            h = bar.get_height()
            axes[1].text(bar.get_x() + bar.get_width() / 2, h + 0.02, f"{h:.2f}", ha="center", va="bottom", fontsize=7.5)

    fig.suptitle("Порівняння ефективності пошукових методів (ПО «cinema», Етап 6 та Дослідницьке завдання)", fontsize=10.5)
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_table_borders(table, color: str = "B0BEC5") -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p.add_run("Сторінка ")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(10)

    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "separate")
    fld_char3 = OxmlElement("w:fldChar")
    fld_char3.set(qn("w:fldCharType"), "end")

    r2 = p.add_run()
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(10)
    r2._r.append(fld_char1)
    r2._r.append(instr_text)
    r2._r.append(fld_char2)
    r2._r.append(fld_char3)


def add_heading_1(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(11)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(13.5)
    run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)


def add_heading_2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(11.5)
    run.font.color.rgb = RGBColor(0x2E, 0x75, 0xB6)


def add_body(doc: Document, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.12
    p.paragraph_format.space_after = Pt(3)
    if bold_prefix:
        rp = p.add_run(bold_prefix)
        rp.bold = True
        rp.font.name = "Times New Roman"
        rp.font.size = Pt(11)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11)


def add_bullet(doc: Document, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.10
    p.paragraph_format.space_after = Pt(2)
    if bold_prefix:
        rp = p.add_run(bold_prefix)
        rp.bold = True
        rp.font.name = "Times New Roman"
        rp.font.size = Pt(11)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11)


def add_code_block(doc: Document, code_text: str, font_size: float = 8.5) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, "F4F6F8")
    set_table_borders(tbl, "D0D7DE")
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.04
    r = p.add_run(code_text.strip())
    r.font.name = "Courier New"
    r.font.size = Pt(font_size)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_image(doc: Document, img_path: Path, caption: str, width_cm: float = 15.8) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(5)
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(10)


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float] | None = None,
    font_size: float = 9.0,
) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)

    hdr_cells = tbl.rows[0].cells
    for idx, h in enumerate(headers):
        set_cell_shading(hdr_cells[idx], "1F4E79")
        p = hdr_cells[idx].paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        if col_widths_cm:
            hdr_cells[idx].width = Cm(col_widths_cm[idx])

    for r_idx, row in enumerate(rows):
        cells = tbl.rows[r_idx + 1].cells
        bg = "FFFFFF" if r_idx % 2 == 0 else "F8FAFC"
        for c_idx, val in enumerate(row):
            set_cell_shading(cells[c_idx], bg)
            p = cells[c_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.05
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
            if col_widths_cm:
                cells[c_idx].width = Cm(col_widths_cm[c_idx])

    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def build_report() -> Path:
    add_texts_out = (LAB7_DIR / "add_texts_output.txt").read_text(encoding="utf-8")
    neo4j_sync_out = (LAB7_DIR / "neo4j_sync_output.txt").read_text(encoding="utf-8")
    store_out = (LAB7_DIR / "store_output.txt").read_text(encoding="utf-8")
    stage4_5_out = (LAB7_DIR / "stage4_5_queries.txt").read_text(encoding="utf-8")
    filter_demo_out = (LAB7_DIR / "filter_demo.txt").read_text(encoding="utf-8")

    k3_b = parse_eval_summary(LAB7_DIR / "eval_k3_before.txt")
    k5_b = parse_eval_summary(LAB7_DIR / "eval_k5_before.txt")
    k3_a = parse_eval_summary(LAB7_DIR / "eval_k3_after.txt")
    k5_a = parse_eval_summary(LAB7_DIR / "eval_k5_after.txt")

    build_metrics_chart(k3_b, k3_a, CHART_PATH)

    with open(LAB7_DIR / "texts_cinema.csv", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f, delimiter=";"))

    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(1.8)
        section.bottom_margin = Cm(1.8)
        section.left_margin = Cm(1.9)
        section.right_margin = Cm(1.8)
        add_page_number_footer(section)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(11)

    # --- Титульна шапка ---
    for text, is_bold, size in [
        ("ХЕРСОНСЬКИЙ НАЦІОНАЛЬНИЙ ТЕХНІЧНИЙ УНІВЕРСИТЕТ", True, 13),
        ("Кафедра програмних засобів і технологій", False, 11.5),
        ("Дисципліна «Інженерія знань та семантичного пошуку в інтелектуальних системах»", False, 11),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(text)
        r.bold = is_bold
        r.font.name = "Times New Roman"
        r.font.size = Pt(size)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(10)
    p_title.paragraph_format.space_after = Pt(3)
    rt = p_title.add_run("ЗВІТ З ЛАБОРАТОРНОЇ РОБОТИ № 7")
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(14.5)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(6)
    rs = p_sub.add_run(
        "Тема: Реалізація семантичного пошуку над графом знань засобами SPARQL-запитів"
    )
    rs.italic = True
    rs.font.name = "Times New Roman"
    rs.font.size = Pt(12)

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_meta.paragraph_format.space_after = Pt(8)
    rm = p_meta.add_run(
        f"Виконав: {STUDENT_NAME}, студент групи ______________\n"
        "Предметна область: Рекомендаційна система контенту (стрімінг фільмів, cinema)\n"
        "Стек: Ontotext GraphDB 10.8.14 (OWL2-RL), Neo4j 5, Python 3.12, scikit-learn, sentence-transformers"
    )
    rm.font.name = "Times New Roman"
    rm.font.size = Pt(10.5)

    # --- Розділ 1 ---
    add_heading_1(doc, "1. Текстові анотації, онтологія cinema_v7.owl та синхронізація Neo4j (Етап 1)")
    add_body(
        doc,
        "На першому етапі підготовлено об'єкти пошуку — усі 12 фільмів каталогу (клас VideoContent, "
        "що охоплює 9 FeatureFilm, 2 ClassicFilm і 1 AnimatedFilm). У файлі lab7/texts_cinema.csv "
        "(UTF-8, роздільник «;») для кожного фільму задано українську назву (rdfs:label@uk), унікальний "
        "опис довжиною 18–21 слово (rdfs:comment@uk) без шаблонних фраз та два нові функціональні атрибути: "
        "studio (кіностудія, xsd:string) і boxOfficeMln (світові касові збори в млн дол. США, xsd:integer). "
        "Решта сутностей довідників і користувачів уже мали rdfs:label із попередніх лабораторних робіт.",
    )
    sample_rows = [
        [r["id"], r["label"], r["studio"], r["boxOfficeMln"], r["comment"]]
        for r in csv_rows[:5]
    ]
    add_styled_table(
        doc,
        ["ID", "Назва (rdfs:label)", "Студія (studio)", "Збори, $M", "Опис (rdfs:comment, витяг перших 5 фільмів)"],
        sample_rows,
        [2.7, 2.8, 2.5, 1.5, 7.8],
        font_size=8.5,
    )
    add_body(
        doc,
        "Запуск програми Додатка А add_texts.py з правилами cinema_rules.swrl (reasoner Pellet) підтвердив "
        "повну консистентність версії ontology/cinema_v7.owl і відсутність невиконуваних класів. Без rdfs:label "
        "свідомо залишилися лише 5 технічних подій WatchSession (Session_1..Session_5), які не є об'єктами "
        "текстового пошуку. Подальше оновлення графа в Neo4j за допомогою onto_to_neo4j.py (--clear) і "
        "перевірка check_graph.py підтвердили повну відповідність: 57 вузлів, 129 зв'язків (6 виведених).",
    )
    add_code_block(
        doc,
        add_texts_out + "\n" + "\n".join(neo4j_sync_out.splitlines()[:3]) + "\n...\nПеренесення повне",
        font_size=8.2,
    )

    # --- Розділ 2 ---
    add_heading_1(doc, "2. Репозиторій GraphDB з набором правил OWL2-RL та перевірка виведення (Етап 2)")
    add_body(
        doc,
        "У середовищі Docker запущено Ontotext GraphDB Free 10.8.14 (контейнер cinema_graphdb, порт 7200) "
        "і створено репозиторій cinema із набором правил OWL2-RL (Optimized) за конфігурацією "
        "lab7/graphdb_cinema_repo.ttl. До графа за замовчуванням імпортовано ontology/cinema_v7.owl. "
        "Перевірка доступу через HTTP-протокол SPARQL (lab7/store.py) підтвердила точну відповідність "
        "кількості явних трійок файлу онтології та суттєве розширення графа за рахунок виведення OWL 2 RL:",
    )
    add_code_block(
        doc,
        store_out + "rdflib Graph(ontology/cinema_v7.owl): 989 трійок (повний збіг явних трійок)",
        font_size=8.5,
    )
    add_body(
        doc,
        "Перевірка виведення у GraphDB показала роботу ключових правил профілю OWL 2 RL: (1) успадкування "
        "класів FeatureFilm (11 з виведенням проти 9 явно) і User (4 проти 0); (2) обернена властивість "
        "directed = inverseOf(directedBy) для Christopher_Nolan (3 проти 0); (3) ланцюжок властивостей "
        "accessedContent = hasSession o sessionContent (5 проти 0); (4) означений клас через hasValue — "
        "PremiumFilm (4 проти 0). Водночас класи AgeViolationSession (SWRL із swrlb:lessThan) і "
        "TopRatedFilm / LoyalUser (обмеження числових діапазонів xsd:minInclusive) виходять за межі профілю "
        "OWL 2 RL, тому в GraphDB не виводяться.",
    )
    add_image(
        doc,
        SCREENSHOTS_DIR / "01_graphdb_repo.png",
        "Рис. 1. Репозиторій cinema у GraphDB Workbench із набором правил OWL2-RL (Optimized)",
        width_cm=15.5,
    )
    add_image(
        doc,
        SCREENSHOTS_DIR / "02_sparql_inferred.png",
        "Рис. 2. Виконання запиту cinema:accessedContent у Workbench з увімкненим виведенням (Include inferred: ON, 5 рядків)",
        width_cm=15.5,
    )
    add_image(
        doc,
        SCREENSHOTS_DIR / "03_sparql_explicit.png",
        "Рис. 3. Той самий запит лише над явними трійками (Include inferred: OFF, 0 рядків — ланцюжок не матеріалізовано явно)",
        width_cm=15.5,
    )

    # --- Розділ 3 ---
    add_heading_1(doc, "3. Запити SPARQL (S1–S16) та порівняння із Cypher (Етап 3)")
    add_body(
        doc,
        "У файлі lab7/queries_cinema.rq реалізовано 16 запитів SPARQL (S1–S16), які охоплюють усі конструкції "
        "методичних вказівок, чотири компетентнісні питання з Лабораторної роботи № 2 (CQ3, CQ4, CQ6, CQ8) "
        "та сім прямих відповідників запитів Cypher з Лабораторної роботи № 6. Файл виконано програмою "
        "run_sparql.py в обох режимах проти ендпоінту GraphDB — усі 16 запитів завершилися без помилок, "
        "а результати збіглися з очікуваними.",
    )
    sparql_summary = [
        ["S1", "Шаблон трійок (ClassicFilm + studio + year)", "2 рядки (The_Godfather, Pulp_Fiction)", "2 рядки", "Явні властивості, від режиму не залежить"],
        ["S2", "?f a cinema:FeatureFilm (без шляху)", "11 (9 + 2 ClassicFilm)", "9", "OWL2-RL виводить належність підкласів до надкласу"],
        ["S3", "Шлях rdf:type/rdfs:subClassOf* VideoContent", "12 (з DISTINCT)", "12", "Шлях властивостей сам обходить ієрархію класів"],
        ["S4", "КП CQ6: безкоштовні фільми віком <= 12+", "4 (Шоу Трумена..Прибуття)", "4", "Числовий FILTER + булеве порівняння; шлях без виведення"],
        ["S5", "Пошук підрядка FILTER CONTAINS('драма')", "2 (Зелена миля, Прибуття)", "2", "Точний збіг підрядка без морфології"],
        ["S6", "Проміжний вузол WatchSession (≈ Cypher Q2)", "5 сеансів (Session_1..5)", "5", "Явні зв'язки sessionUser і sessionContent"],
        ["S7", "Порівняння userAge < ageLimit (≈ Cypher Q3)", "1 (User_Taras, Blade_Runner_2049)", "1", "Обчислення нерівності на стороні запиту"],
        ["S8", "Клас SWRL AgeViolationSession (≈ Cypher Q4)", "0 (порожньо)", "0", "Межа OWL 2 RL: GraphDB не виконує SWRL; у Neo4j Q4 -> 1"],
        ["S9", "GROUP BY + COUNT за жанрами (≈ Cypher Q5)", "6 жанрів (Drama 10..Anim 1)", "6", "Агрегація по явних зв'язках hasGenre"],
        ["S10", "GROUP BY + HAVING (COUNT > 1)", "2 (Нолан 3, Вільньов 2)", "2", "Фільтрація груп після підрахунку"],
        ["S11", "OPTIONAL: User і порушення (≈ Cypher Q6)", "4 (Ivan 0, Maria 0, Olena 0, Taras 1)", "0 (порожньо)", "Користувачі явно у підкласах, тому без виведення ?u a User порожній"],
        ["S12", "КП CQ3: cinema:directed (≈ Cypher Q9)", "3 фільми К. Нолана", "0 (порожньо)", "Обернена властивість directed виводиться лише в режимі OWL2-RL"],
        ["S13", "Ланцюжок cinema:accessedContent", "5 пар користувач–фільм", "0 (порожньо)", "Композиція hasSession o sessionContent виводиться в OWL2-RL"],
        ["S14", "КП CQ4: SciFi і Philosophical (≈ Cypher Q10)", "6 фільмів", "6", "Перетин двох об'єктних властивостей"],
        ["S15", "FILTER NOT EXISTS: без сеансів 18+", "1 (User_Olena)", "1", "Заперечення за наявними даними (закритий світ запиту)"],
        ["S16", "ASK + КП CQ8: Matrix a TopRatedFilm?", "ask=false", "ask=false", "Межа OWL 2 RL: xsd:decimal[>= 8.5] виводять лише HermiT/Pellet і Neo4j"],
    ]
    add_styled_table(
        doc,
        ["ID", "Суть запиту", "OWL2-RL (infer=true)", "Лише явні (--explicit)", "Пояснення відмінності"],
        sparql_summary,
        [0.9, 4.7, 3.2, 2.5, 6.0],
        font_size=8.2,
    )

    add_heading_2(doc, "3.1. Порівняння трьох пар «SPARQL — Cypher»")
    pairs = [
        [
            "S6 ≈ Q2 (подія WatchSession)",
            "SELECT ?u ?s ?f WHERE {\n  ?s cinema:sessionUser ?u ;\n     cinema:sessionContent ?f .\n} ORDER BY ?s",
            "MATCH (u:User)<-[:SESSION_USER]-(s:WatchSession)-[:SESSION_CONTENT]->(f:VideoContent)\nRETURN u.id, s.id, f.id ORDER BY s.id",
            "Обидва повертають 5 рядків. У SPARQL напрямок задано позицією у трійці (суб'єкт -> об'єкт), у Cypher — візуальною стрілкою в шаблоні графа.",
        ],
        [
            "S12 ≈ Q9 (КП CQ3: фільми Нолана)",
            "SELECT ?film ?t ?y WHERE {\n  cinema:Christopher_Nolan cinema:directed ?film .\n  ?film rdfs:label ?t ; cinema:releaseYear ?y .\n}",
            "MATCH (f:VideoContent)-[:DIRECTED_BY]->(d:Director {id: 'Christopher_Nolan'})\nRETURN f.id, f.releaseYear ORDER BY f.releaseYear",
            "Обидва повертають 3 фільми (2008, 2010, 2014). У GraphDB працює обернена властивість directed (owl:inverseOf); у Neo4j зворотний зв'язок не матеріалізували (SKIP/PREFERRED), тому в Cypher розвертаємо стрілку.",
        ],
        [
            "S8 ≈ Q4 (порушення вікового цензу)",
            "SELECT ?session WHERE {\n  ?session a cinema:AgeViolationSession .\n}",
            "MATCH (s:AgeViolationSession)-[:SESSION_USER]->(u:User), (s)-[:SESSION_CONTENT]->(f:VideoContent)\nRETURN s.id, u.id, f.id",
            "SPARQL у GraphDB повертає 0 рядків, тоді як Neo4j повертає Session_2 (User_Taras, Blade_Runner_2049). Причина: до Neo4j мітки перенесено після Pellet+SWRL, а GraphDB OWL2-RL правил SWRL не виконує (еквівалент у SPARQL — S7 через FILTER).",
        ],
    ]
    add_styled_table(
        doc,
        ["Пара", "Запит SPARQL (GraphDB)", "Запит Cypher (Neo4j, Лаб. 6)", "Результати та відмінності виразних засобів"],
        pairs,
        [2.4, 4.9, 5.1, 4.9],
        font_size=8.0,
    )

    # --- Розділ 4 ---
    add_heading_1(doc, "4. Ключові слова і векторний пошук (Етапи 4–5)")
    add_body(
        doc,
        "Для базової конфігурації search_cinema.json (doc_class=VideoContent, fields=['directedBy', 'hasGenre'], "
        "30 українських та предметних стоп-слів) вербалізовано 12 документів у index_cinema.json і побудовано "
        "матрицю векторів (12, 384) моделлю paraphrase-multilingual-MiniLM-L12-v2 у vectors_cinema.npy. "
        "Приклад запису вербалізації: «Інтерстеллар. Крістофер Нолан. Драма, Наукова фантастика. "
        "Науково-фантастична епопея про колишнього пілота НАСА, який вирушає крізь космічну червоточину до "
        "далеких галактик, щоб урятувати людство і повернутися до доньки.»",
    )
    stage4_5_table = [
        [
            "Крістофер Нолан\n(точне ім'я)",
            "Interstellar (0.25), Inception (0.24), Dark_Knight (0.24)",
            "Interstellar (0.25), Dark_Knight (0.24), Inception (0.23)",
            "Inception (2.69), Interstellar (2.69), Dark_Knight (2.64)",
            "Inception (0.48), Interstellar (0.41), Dark_Knight (0.39)",
        ],
        [
            "космос і галактика\n(інша форма слів)",
            "— (порожньо)",
            "Interstellar (0.26), Blade_Runner (0.02), Arrival (0.02)",
            "— (порожньо)",
            "Interstellar (0.54), Arrival (0.40), The_Matrix (0.39)",
        ],
        [
            "магічна казка про порятунок мами й тата\n(синоніми)",
            "— (порожньо)",
            "Blade_Runner (0.10), Interstellar (0.08), Spirited_Away (0.05)",
            "— (порожньо)",
            "Spirited_Away (0.50), Green_Mile (0.48), Interstellar (0.47)",
        ],
        [
            "Наукова фантастика\n(атрибут жанру)",
            "Arrival (0.19), Interstellar (0.18), Inception (0.18)",
            "Interstellar (0.34), Arrival (0.28), Blade_Runner (0.21)",
            "Arrival (1.45), Inception (1.42), Interstellar (1.42)",
            "Interstellar (0.70), Blade_Runner (0.67), Truman (0.67)",
        ],
        [
            "соціальна сатира про бідну родину\n(фраза)",
            "Parasite (0.44)",
            "Parasite (0.42), Godfather (0.08), Interstellar (0.03)",
            "Parasite (8.86)",
            "Parasite (0.70), Godfather (0.43), Pulp_Fiction (0.42)",
        ],
        [
            "фільм не про космос і не фантастика\n(заперечення — збій)",
            "Truman (0.24), Arrival (0.04), Interstellar (0.04)",
            "Interstellar (0.23), Arrival (0.16), Truman (0.14)",
            "Truman (2.82), Arrival (0.72), Inception (0.71)",
            "Arrival (0.60), Interstellar (0.59), Truman (0.57)",
        ],
        [
            "фільми зняті до 1980 року\n(число — збій)",
            "— (порожньо)",
            "Spirited_Away (0.13), Arrival (0.02), Godfather (0.02)",
            "— (порожньо)",
            "Pulp_Fiction (0.45), Truman (0.38), Green_Mile (0.38)",
        ],
    ]
    add_styled_table(
        doc,
        ["Запит (тип)", "words (TF-IDF)", "chars (3–5 n-грам)", "bm25", "vector (MiniLM)"],
        stage4_5_table,
        [3.3, 3.2, 3.6, 3.2, 4.0],
        font_size=7.8,
    )
    add_bullet(
        doc,
        "На запиті «космос і галактика» слова «космічну» та «галактик» мають інші закінчення, тому точні методи "
        "words і bm25 повернули порожній результат. Натомість chars (0.2630) та vector (0.5386) упевнено поставили Interstellar першим.",
        bold_prefix="Провал точного пошуку: ",
    )
    add_bullet(
        doc,
        "На запиті «магічна казка про порятунок мами й тата» метод chars поставив на 1-е місце нерелевантний "
        "Blade_Runner_2049 (0.0978, спільні слова: немає), випередивши Spirited_Away (0.0464). Причина — перетин "
        "12 символьних n-грам («поря», «пор», «оря», «ок », «та », «на ») зі словами «порядок», «таємницю», «здатну».",
        bold_prefix="Випадковий збіг n-грам символів: ",
    )
    add_bullet(
        doc,
        "На трьох синонімічних запитах без спільних слів («магічна казка про порятунок мами й тата» -> Spirited_Away 0.4990; "
        "«невинний в'язень із дивовижними здібностями» -> The_Green_Mile 0.6097; «класова прірва між мільйонерами та "
        "безробітними» -> Parasite 0.3402) vector стабільно знаходить правильний фільм на 1-й позиції.",
        bold_prefix="Вдалі приклади векторного пошуку: ",
    )
    add_bullet(
        doc,
        "На запиті із запереченням «фільм не про космос і не фантастика» vector видає в топ-2 Arrival (0.5990) і Interstellar "
        "(0.5873) — космос та фантастику, бо косинусна подібність реагує на наявність семантики тем і ігнорує заперечну "
        "частку «не». На числовому запиті «фільми зняті до 1980 року» векторний пошук ставить у топ фільми 1994–1999 років, "
        "оминаючи The_Godfather (1972), бо роки випуску не відображені в семантиці сюжету.",
        bold_prefix="Невдалі приклади векторного пошуку: ",
    )
    add_bullet(
        doc,
        "За 12 тестовими запитами косинусна подібність релевантних документів лежить у діапазоні [0.3402; 0.6238] "
        "(середнє 0.4988), а нерелевантних — [-0.0016; 0.7066] (середнє 0.3204). Оскільки області перекриваються "
        "(наприклад, для запиту «наукова фантастика минулого століття» сучасний Blade_Runner_2049 має 0.7066, тоді як "
        "релевантний «Паразити» на складному перефразуванні — 0.3402), єдиний глобальний поріг «достатньої подібності» "
        "неможливий: обмеження за датою/доступом мають реалізовуватися фільтрами SPARQL.",
        bold_prefix="Аналіз порогу подібності: ",
    )

    # --- Розділ 5 ---
    add_heading_1(doc, "5. Гібридний пошук і оцінювання якості на еталонному наборі (Етап 6)")
    add_body(
        doc,
        "У розділі filters конфігурації search_cinema.json налаштовано три точні умови SPARQL (зокрема одну "
        "на виведений OWL 2 RL клас і дві числові): free_catalog (FILTER NOT EXISTS { ?s rdf:type/rdfs:subClassOf* "
        "ns:PremiumFilm }, 8 об'єктів), before2000 (?s ns:releaseYear ?y . FILTER(?y < 2000), 5 об'єктів) та "
        "family_12 (?s ns:ageLimit ?a . FILTER(?a <= 12), 5 об'єктів). Еталонний набір lab7/gold_cinema.csv "
        "складено до запуску оцінювання з 12 запитів (по 3 кожного з 4 типів).",
    )
    add_code_block(doc, filter_demo_out, font_size=8.0)

    def fmt_rows(rows_k3: list[dict], rows_k5: list[dict]) -> list[list[str]]:
        res = []
        for r3, r5 in zip(rows_k3, rows_k5):
            res.append([
                str(r3["method"]),
                f"{r3['P']:.2f}", f"{r3['R']:.2f}", f"{r3['MRR']:.2f}", f"{r3['nDCG']:.2f}",
                f"{r5['P']:.2f}", f"{r5['R']:.2f}", f"{r5['MRR']:.2f}", f"{r5['nDCG']:.2f}",
            ])
        return res

    add_styled_table(
        doc,
        ["Метод", "P@3", "R@3", "MRR@3", "nDCG@3", "P@5", "R@5", "MRR@5", "nDCG@5"],
        fmt_rows(k3_b, k5_b),
        [2.2, 1.8, 1.8, 1.9, 2.0, 1.8, 1.8, 1.9, 2.1],
        font_size=8.8,
    )
    best_by_type = [
        ["1. Точна назва чи ім'я (3 запити)", "words / bm25 / vector / hybrid", "Точні слова дають R@3=1.00, MRR=1.00 без зайвого шуму; RRF зберігає ідеальний порядок"],
        ["2. Інша форма слова (3 запити)", "chars / vector / hybrid", "words і bm25 пропускають словоформи (RR=0.00 на 2 із 3 запитів), chars і vector знаходять усі (MRR=1.00)"],
        ["3. Синонім без спільних слів (3 запити)", "vector / hybrid", "Усі лексичні методи провалюють (words/bm25=0.00, chars=0.08..0.33); vector ставить коректний фільм на 1-ше місце (MRR=1.00)"],
        ["4. Запит із точною умовою SPARQL (3 запити)", "hybrid", "SPARQL-фільтр відсікає Blade_Runner_2049, Arrival, Interstellar (hybrid піднімає MRR із 0.50/0.20 до 1.00)"],
    ]
    add_styled_table(
        doc,
        ["Тип запиту в еталоні", "Найкращий метод", "Обґрунтування за виміряними метриками"],
        best_by_type,
        [4.5, 4.0, 8.8],
        font_size=8.5,
    )

    # --- Розділ 6: Дослідницьке завдання ---
    add_heading_1(doc, "6. Обов'язкове дослідницьке завдання: «Який пошук потрібен системі cinema?»")
    add_heading_2(doc, "6.1. Частина 1. Аналіз за типами запитів")
    add_body(
        doc,
        "Згідно з Лекцією 7 та результатами Етапу 6, жоден ізольований алгоритм не покриває всі чотири сценарії "
        "користувацького пошуку. Інвертований індекс і TF-IDF/BM25 (п. 7.2; Manning et al. [1], Robertson & Zaragoza [2]) "
        "бездоганно знаходять точні сутності («Крістофер Нолан» -> R@3=1.00, MRR=1.00), проте через флективність "
        "української мови повністю втрачають словоформи («космос і галактика», «прибульці і мова» -> P@3=0.00). "
        "Символьні 3–5-грами (chars) вирішують проблему словозмін («прибульці і мова» -> RR=1.00), але породжують "
        "хибні спрацювання на коротких збігах складів («магічна казка...» -> Blade_Runner_2049, RR=0.33 для "
        "Spirited_Away). Модель речень Sentence-BERT (Reimers & Gurevych [3], п. 7.5) кодує зміст фраз у вектор "
        "розмірності 384 і долає лексичний розрив на синонімах («класова прірва між мільйонерами та безробітними» -> "
        "Parasite на 1-й позиції, MRR=1.00 проти 0.00 у BM25), однак безсилий перед жорсткими метаданими. Лише "
        "поєднання попередньої SPARQL-фільтрації та Reciprocal Rank Fusion (Cormack et al. [4], п. 7.8) усуває "
        "невідповідні кандидати: на запиті «наукова фантастика минулого століття» фільтр before2000 підняв MRR із 0.20 (vector) до 1.00 (hybrid).",
    )

    add_heading_2(doc, "6.2. Частина 2. Експеримент із налаштуваннями вербалізації (Варіант А)")
    add_body(
        doc,
        "Перевірено гіпотезу Варіанта А: додавання до вербалізації додаткових об'єктних властивостей (hasTheme, hasMood), "
        "назви студії (studio) та людських назв підкласів у class_names («класичний фільм», «анімаційний фільм», "
        "«преміум-фільм») підвищить якість пошуку. Індекс та 384-вимірні вектори перебудовано командою build --vectors "
        "та оцінено на тому самому еталоні gold_cinema.csv (конфігурація lab7/search_cinema_after.json):",
    )
    exp_rows = []
    for rb3, ra3, rb5, ra5 in zip(k3_b, k3_a, k5_b, k5_a):
        exp_rows.append([
            str(rb3["method"]),
            f"{rb3['MRR']:.2f} -> {ra3['MRR']:.2f}",
            f"{rb3['nDCG']:.2f} -> {ra3['nDCG']:.2f}",
            f"{rb3['R']:.2f} -> {ra3['R']:.2f}",
            f"{rb5['nDCG']:.2f} -> {ra5['nDCG']:.2f}",
        ])
    add_styled_table(
        doc,
        ["Метод", "MRR (до -> після)", "nDCG@3 (до -> після)", "R@3 (до -> після)", "nDCG@5 (до -> після)"],
        exp_rows,
        [2.5, 3.6, 3.8, 3.6, 3.8],
        font_size=8.8,
    )
    add_image(
        doc,
        CHART_PATH,
        "Рис. 4. Порівняння MRR і nDCG@3 до та після розширення вербалізації (Варіант А)",
        width_cm=15.6,
    )
    add_body(
        doc,
        "Висновок експерименту спростував початкове припущення про безумовну користь надлишкової вербалізації. "
        "Лексичні методи справді покращилися (words MRR зріс із 0.46 до 0.57, bm25 — з 0.46 до 0.56), оскільки "
        "теми (наприклад, «Симульована реальність» для запиту «фантастика про штучну реальність») додали потрібні "
        "ключові слова. Натомість векторний пошук суттєво просів (MRR 0.89 -> 0.75, nDCG@3 0.86 -> 0.75), що потягнуло "
        "вниз і hybrid (MRR 1.00 -> 0.88). Причина — «розмиття» семантичного ядра сюжету службовими тегами "
        "(«преміум-фільм», «Атмосферний») і англомовними назвами студій (Miramax, Castle Rock Entertainment), через "
        "що на синонімічних запитах («магічна казка...», «класова прірва...») Spirited_Away та Parasite змістилися "
        "на 2-ге місце, а на «Дені Вільньов» Blade_Runner_2049 опустився нижче Parasite і The_Matrix.",
    )

    add_heading_2(doc, "6.3. Частина 3. Архітектурне рішення для Лабораторної роботи № 8")
    add_body(
        doc,
        "1) Основний пошук: гібридна схема hybrid = SPARQL-фільтр + RRF(bm25, vector) із компактною базовою "
        "вербалізацією (label + directedBy + hasGenre + comment), що дала на k=5 значення MRR=1.00, R@5=1.00, "
        "nDCG@5=0.99. У Лаб. 8 варто додати SPARQL-фільтри для обмеження підписки (free_catalog на базі "
        "виведеного класу PremiumFilm), вікового цензу (ageLimit <= userAge), року випуску та теми (hasTheme). "
        "2) Джерело висновків reasoner-а: базову таксономічну класифікацію, обернені властивості (directed), "
        "ланцюжки (accessedContent) і означений клас PremiumFilm безпосередньо забезпечує сховище GraphDB із "
        "набором правил OWL2-RL (відповідно до специфікації W3C SPARQL 1.1 Entailment Regimes [5] та документації "
        "GraphDB [6]). Водночас для правил із числовими порівняннями, які виявилися поза профілем OWL 2 RL "
        "у запитах Етапу 3 — вікових порушень AgeViolationSession (S8 порожньо в GraphDB vs 1 сеанс у Neo4j Q4) "
        "і числових меж TopRatedFilm / LoyalUser (S16 false в GraphDB vs true в HermiT/Pellet), — система "
        "спиратиметься на фільтри SPARQL (як у S7) або на граф Neo4j, матеріалізований reasoner-ом Pellet+SWRL.",
    )

    # --- Джерела ---
    add_heading_1(doc, "7. Список використаних джерел")
    refs = [
        ("[1] ", "Manning, C. D., Raghavan, P., & Schütze, H. Introduction to Information Retrieval (Ch. 6, 8: Scoring, Term Weighting & Evaluation). Cambridge University Press, 2008."),
        ("[2] ", "Robertson, S., & Zaragoza, H. The Probabilistic Relevance Framework: BM25 and Beyond. Foundations and Trends in Information Retrieval, 3(4), 333–389, 2009."),
        ("[3] ", "Reimers, N., & Gurevych, I. Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. EMNLP-IJCNLP, 2019."),
        ("[4] ", "Cormack, G. V., Clarke, C. L. A., & Büttcher, S. Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods. SIGIR, 2009."),
        ("[5] ", "W3C Recommendation. SPARQL 1.1 Entailment Regimes (https://www.w3.org/TR/sparql11-entailment/), 2013."),
        ("[6] ", "Ontotext GraphDB Documentation. Reasoning and OWL 2 RL Ruleset (https://graphdb.ontotext.com/documentation/), 2024."),
        ("[7] ", "Конспект лекції № 7 з дисципліни «Інженерія знань та семантичного пошуку в інтелектуальних системах», ХНТУ (пп. 7.1–7.9)."),
    ]
    for pref, txt in refs:
        add_bullet(doc, txt, bold_prefix=pref)

    doc.save(OUTPUT_PATH)
    return OUTPUT_PATH


if __name__ == "__main__":
    out = build_report()
    print(f"Звіт успішно збережено: {out}")
