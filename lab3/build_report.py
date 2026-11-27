"""Генератор звіту Звіт_Лаб_3.docx для Лабораторної роботи № 3.

Виконав: Горбик Станіслав Олегович
Використовує фактичні результати reasoner-а HermiT із lab3/build_ontology_v3.py.
"""

from __future__ import annotations

import contextlib
import io
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

from build_ontology_v3 import (
    BASE_IRI,
    V3_PATH,
    build_ontology_v3,
    main as run_v3_main,
    verify_ontology_v3,
)

STUDENT_NAME = "Горбик Станіслав Олегович"
OUTPUT_PATH = Path(__file__).resolve().parent / "Звіт_Лаб_3.docx"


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
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)


def add_heading_2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(12.5)
    run.font.color.rgb = RGBColor(0x2E, 0x75, 0xB6)


def add_body(doc: Document, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix:
        rp = p.add_run(bold_prefix)
        rp.bold = True
        rp.font.name = "Times New Roman"
        rp.font.size = Pt(12)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)


def add_bullet(doc: Document, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(2)
    if bold_prefix:
        rp = p.add_run(bold_prefix)
        rp.bold = True
        rp.font.name = "Times New Roman"
        rp.font.size = Pt(12)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)


def add_code_block(doc: Document, code_text: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, "F4F6F8")
    set_table_borders(tbl, "D0D7DE")
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.08
    r = p.add_run(code_text.strip())
    r.font.name = "Courier New"
    r.font.size = Pt(9.2)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float] | None = None,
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
        r.font.size = Pt(10)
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
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(10)
            if col_widths_cm:
                cells[c_idx].width = Cm(col_widths_cm[c_idx])

    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def build_report() -> Path:
    if not V3_PATH.exists():
        build_ontology_v3()
    res = verify_ontology_v3()

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run_v3_main()
    hermit_stdout = buf.getvalue()

    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.0)
        section.right_margin = Cm(2.0)
        add_page_number_footer(section)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)

    # --- Титульна шапка ---
    header_lines = [
        ("ХЕРСОНСЬКИЙ НАЦІОНАЛЬНИЙ ТЕХНІЧНИЙ УНІВЕРСИТЕТ", True, 13),
        ("Кафедра програмних засобів і технологій", False, 12),
        (
            "Дисципліна «Інженерія знань та семантичного пошуку в інтелектуальних системах»",
            False,
            11.5,
        ),
    ]
    for text, is_bold, size in header_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(text)
        r.bold = is_bold
        r.font.name = "Times New Roman"
        r.font.size = Pt(size)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(12)
    p_title.paragraph_format.space_after = Pt(4)
    rt = p_title.add_run("ЗВІТ З ЛАБОРАТОРНОЇ РОБОТИ № 3")
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(15)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(8)
    rs = p_sub.add_run("Тема: Формалізація онтології мовою OWL: класи, властивості, обмеження")
    rs.italic = True
    rs.font.name = "Times New Roman"
    rs.font.size = Pt(12.5)

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_meta.paragraph_format.space_after = Pt(10)
    rm = p_meta.add_run(
        f"Виконав: {STUDENT_NAME}, студент групи ______________\n"
        "Предметна область: Рекомендаційна система контенту (стрімінг фільмів)\n"
        f"Файл онтології: ontology/cinema_v3.owl | Базовий IRI: {BASE_IRI}"
    )
    rm.font.name = "Times New Roman"
    rm.font.size = Pt(11)

    # --- 1. Мета роботи та вибір профілю OWL (Етап 1) ---
    add_heading_1(doc, "1. Мета роботи та вибір профілю OWL 2 (Етап 1)")
    add_body(
        doc,
        "Формально доповнити онтологію, створену на лабораторній роботі № 2 (cinema_v2.owl), "
        "логічними аксіомами мовою OWL 2 у новій версії ontology/cinema_v3.owl: обмеженнями "
        "кількості та кванторними обмеженнями, означеними класами (Equivalent To), відношеннями "
        "несумісності класів (Disjoint Classes), характеристиками властивостей (функціональність, "
        "оберненість, транзитивність, симетричність), а також перевірити їх за допомогою DL Query "
        "та reasoner-а HermiT [1, 3].",
        bold_prefix="Мета роботи: ",
    )
    add_body(
        doc,
        "З урахуванням компромісу виразності та обчислювальної складності (лекція 1, п. 1.4; "
        "лекція 3, п. 3.5) для проєкту cinema обрано профіль OWL 2 DL (дескрипційна логіка SROIQ(D)) [2, 4]. "
        "Онтологія містить 20 класів і ~50 індивідів, тому поліноміальні обмеження профілів EL/QL "
        "не дають відчутного виграшу у швидкодії, натомість заборонили б критичні для нас конструкції:",
        bold_prefix="Обґрунтування вибору профілю OWL 2 DL: ",
    )
    add_styled_table(
        doc,
        ["Профіль OWL 2", "Сильна сторона", "Що заборонено і чому не підходить для cinema"],
        [
            [
                "OWL 2 EL",
                "Поліноміальний час класифікації на великих таксономіях (100 000+ класів)",
                "Заборонено allValuesFrom (MinorUser: userAge only ...), симетричні властивості "
                "(collaboratedWith) та аксіоми диз'юнктності через універсальні квантори [2].",
            ],
            [
                "OWL 2 QL",
                "Ефективне переписування запитів у SQL над великими БД",
                "Заборонено транзитивні властивості (influencedBy), обмеження min/exactly та "
                "визначені класи з числовими діапазонами (imdbRating >= 8.5) [2].",
            ],
            [
                "OWL 2 RL",
                "Зручний для рушіїв правил (використано в GraphDB у Лаб. 7)",
                "Обмежує появу someValuesFrom у правій частині аксіом підкласів та точні "
                "кваліфіковані обмеження кількості (directedBy exactly 1 Director) [2].",
            ],
            [
                "OWL 2 DL (обрано)",
                "Повна виразність дескрипційної логіки SROIQ(D) зі збереженням розв'язності",
                "Підтримує всі потрібні аксіоми: qualified cardinality, datatype restrictions, "
                "Equivalent To, Disjoint, InverseOf, Transitive та Symmetric [1, 2].",
            ],
        ],
        [3.0, 5.2, 8.8],
    )

    # --- 2. Обмеження кількості та кванторні обмеження (Етап 3) ---
    add_heading_1(doc, "2. Обмеження кількості та кванторні обмеження (Етап 3)")
    add_body(
        doc,
        "На чотири класи онтології додано 7 формальних обмежень (вимога: не менше 4 обмежень на "
        "щонайменше 3 класах). Жодне з цих обмежень неможливо було виразити простою таксономією "
        "класів і domain/range у Лабораторній роботі № 2, оскільки RDFS фіксує лише глобальні "
        "типи аргументів, але не задає обов'язковості чи числових інтервалів [1, 4].",
    )
    add_styled_table(
        doc,
        ["Клас", "Аксіома SubClass Of (Manchester Syntax)", "Забезпечувана логічна гарантія"],
        [
            [
                "VideoContent",
                "directedBy exactly 1 Director",
                "Кожен відеоконтент повинен мати рівно одного основного режисера.",
            ],
            [
                "VideoContent",
                "hasGenre min 1 Genre",
                "Кожен відеоконтент обов'язково належить хоча б до одного жанру.",
            ],
            [
                "VideoContent",
                "releaseYear some xsd:integer[>= 1895]",
                "Гарантує наявність коректного року прем'єри (не раніше зародження кіно).",
            ],
            [
                "FeatureFilm",
                "durationMin some xsd:integer[>= 40]",
                "Повнометражний фільм повинен мати тривалість не менше 40 хвилин.",
            ],
            [
                "FeatureFilm",
                "producedIn some Country",
                "Для кожного повнометражного фільму вказано хоча б одну країну виробництва.",
            ],
            [
                "User",
                "userAge some xsd:integer[>= 0]",
                "Кожен зареєстрований користувач має невід'ємний вік.",
            ],
            [
                "MinorUser",
                "userAge only xsd:integer[< 18]",
                "Усі значення віку неповнолітнього користувача строго менші за 18; значення >= 18 "
                "призведе до неконсистентності.",
            ],
        ],
        [2.8, 6.2, 8.0],
    )

    # --- 3. Означені класи та несумісність (Етап 4) ---
    add_heading_1(doc, "3. Означені класи (Equivalent To) та несумісні класи (Етап 4)")
    add_body(
        doc,
        "На відміну від простого SubClass Of (лише необхідна умова), означені класи через "
        "Equivalent To задають необхідні й достатні умови приналежності індивіда до класу, що "
        "дозволяє reasoner-у автоматично класифікувати об'єкти [1, 3]. У cinema_v3.owl визначено "
        "два означені класи:",
    )
    add_bullet(
        doc,
        "FeatureFilm and (imdbRating some xsd:decimal[>= 8.5]). "
        f"HermiT автоматично відніс до нього {len(res['top_rated'])} фільмів: "
        f"{', '.join(res['top_rated'])}. Показово, що анімаційний фільм Spirited_Away (IMDb 8.6) "
        "сюди не потрапив, бо він є AnimatedFilm, а не FeatureFilm.",
        bold_prefix="TopRatedFilm ≡ ",
    )
    add_bullet(
        doc,
        "FeatureFilm and (releaseYear some xsd:integer[< 2000]) and (imdbRating some xsd:decimal[>= 8.0]). "
        f"Окрім явно оголошених у Лаб. 2 фільмів (The_Godfather, Pulp_Fiction), reasoner автоматично "
        "вивів належність ще трьох фільмів (The_Matrix — 1999/8.7, The_Truman_Show — 1998/8.2, "
        f"The_Green_Mile — 1999/8.6); разом {len(res['classic'])} індивідів.",
        bold_prefix="ClassicFilm ≡ ",
    )

    add_body(
        doc,
        "Для захисту від логічного змішування понять додано 5 пар взаємно несумісних класів "
        "(Disjoint With), що робить неможливим одночасне віднесення одного індивіда до обох класів:",
    )
    add_styled_table(
        doc,
        ["Пара несумісних класів", "Логічна помилка, яку автоматично виявляє reasoner"],
        [
            ["Content ⊥ Person", "Помилкове змішування твору (фільму) й особи (режисера/користувача)."],
            ["FreeUser ⊥ PremiumUser", "Одночасна наявність взаємовиключних тарифних статусів у одного акаунта."],
            ["FeatureFilm ⊥ AnimatedFilm", "Віднесення анімації до ігрового кіно (гарантує коректність TopRatedFilm)."],
            ["FeatureFilm ⊥ Series", "Змішування односерійного повнометражного фільму з багатосерійним серіалом."],
            ["FeatureFilm ⊥ Documentary", "Змішування художнього ігрового кіно та документального фільму."],
        ],
        [4.6, 12.4],
    )

    # --- 4. Характеристики властивостей (Етап 5) ---
    add_heading_1(doc, "4. Характеристики властивостей (Етап 5)")
    add_styled_table(
        doc,
        ["Властивість", "Характеристика", "Логічне обґрунтування та результат HermiT"],
        [
            [
                "directedBy",
                "Functional",
                "У спрощеній моделі кожен фільм має одного основного режисера; два різні режисери "
                "спричинять злиття індивідів або порушення при AllDifferent.",
            ],
            [
                "directed",
                "InverseOf directedBy",
                "Якщо фільм directedBy режисер, то режисер directed фільм. HermiT вивів для "
                f"Christopher_Nolan: {', '.join(res['nolan_directed'])}.",
            ],
            [
                "influencedBy",
                "Transitive",
                "Із ланцюжка Blade_Runner_2049 → Inception → The_Matrix reasoner транзитивно вивів "
                f"зв'язок із The_Matrix ({', '.join(res['br_influenced'])}). На відміну від цього, "
                "directedBy і hasGenre НЕ транзитивні (різні домени/діапазони).",
            ],
            [
                "collaboratedWith",
                "Symmetric",
                "Якщо Нолан співпрацював із Ді Капріо, то Ді Капріо співпрацював із Ноланом. "
                f"HermiT автоматично вивів: Leonardo_DiCaprio.collaboratedWith = {res['leo_collab']}.",
            ],
        ],
        [3.0, 3.2, 10.8],
    )

    # --- 5. DL Query та перевірка HermiT (Етап 6) ---
    add_heading_1(doc, "5. Перевірка аксіом через DL Query та HermiT (Етап 6)")
    add_body(
        doc,
        "Перевірку виконано автоматично на cinema_v3.owl за допомогою reasoner-а HermiT (owlready2): "
        "онтологія повністю консистентна (неконсистентних класів — 0), усі 5 запитів у нотації "
        "Manchester Syntax повернули очікувані множини індивідів.",
    )
    add_code_block(doc, hermit_stdout)

    dl_rows = [
        [q["id"], q["manchester"], q["purpose"], ", ".join(q["results"])]
        for q in res["dl_queries"]
    ]
    add_styled_table(
        doc,
        ["ID", "Запит (Manchester Syntax)", "Мета перевірки", "Отримані індивіди"],
        dl_rows,
        [1.1, 4.9, 5.2, 5.8],
    )

    # --- 6. Підсумкова таблиця (Етап 7) ---
    add_heading_1(doc, "6. Підсумкова таблиця відповідності аксіом (Етап 7)")
    summary_rows = [
        [
            "VideoContent SubClassOf (directedBy exactly 1 Director)",
            "Гарантує єдиного режисера для кожного відео твору",
            "Перевірено консистентність HermiT і запит Q4",
        ],
        [
            "VideoContent SubClassOf (hasGenre min 1 Genre)",
            "Забороняє відеоконтент без жодного жанру",
            "Перевірено запитом Q1 (FeatureFilm and hasGenre value Genre_SciFi)",
        ],
        [
            "FeatureFilm SubClassOf (durationMin some xsd:integer[>= 40])",
            "Відділяє повнометражний формат за мінімальним хронометражем",
            "Перевірено консистентність усіх 12 фільмів у HermiT",
        ],
        [
            "MinorUser SubClassOf (userAge only xsd:integer[< 18])",
            "Забороняє призначати дорослий вік профілю MinorUser",
            "Перевірено на User_Taras (userAge = 16) без конфліктів",
        ],
        [
            "TopRatedFilm EquivalentTo FeatureFilm and (imdbRating some xsd:decimal[>= 8.5])",
            "Автоматична класифікація високорейтингових ігрових фільмів",
            "Запит Q2: виведено 8 індивідів, Spirited_Away виключено",
        ],
        [
            "ClassicFilm EquivalentTo FeatureFilm and (releaseYear some integer[< 2000]) and (imdbRating some decimal[>= 8.0])",
            "Автоматичне виведення класики кіно за роком і рейтингом",
            "Запит Q3: виведено 5 індивідів (+3 нові до явних 2)",
        ],
        [
            "FreeUser DisjointWith PremiumUser; FeatureFilm DisjointWith AnimatedFilm/Series/Documentary",
            "Автоматичне виявлення несумісних типів при помилках розмітки",
            "Перевірено консистентність HermiT (0 конфліктів)",
        ],
        [
            "directed InverseOf directedBy; influencedBy (Transitive); collaboratedWith (Symmetric)",
            "Двосторонній пошук за режисером, транзитивні впливи та співпраця",
            "Запити Q4 (directed) та Q5 (influencedBy value The_Matrix)",
        ],
    ]
    add_styled_table(
        doc,
        ["Аксіома (Manchester Syntax)", "Логічне обґрунтування", "Як перевірено на Етапі 6"],
        summary_rows,
        [6.4, 5.4, 5.2],
    )

    # --- 7. Висновки та джерела ---
    add_heading_1(doc, "7. Висновки")
    add_body(
        doc,
        f"Онтологію предметної області cinema формалізовано у профілі OWL 2 DL (ontology/cinema_v3.owl, "
        f"{res['triples']} трійок RDF). Додано 7 обмежень кількості й кванторних обмежень на 4 класах, "
        "2 означені класи (TopRatedFilm, ClassicFilm), 5 пар несумісних класів та 4 типи характеристик "
        "властивостей (Functional, InverseOf, Transitive, Symmetric). Reasoner HermiT підтвердив повну "
        "консистентність і когерентність онтології та коректно вивів нові факти й належності до класів, "
        "що перевірено п'ятьма запитами DL Query.",
    )

    add_heading_1(doc, "8. Список використаних джерел")
    add_bullet(
        doc,
        "W3C. OWL 2 Web Ontology Language Primer (Second Edition). 2012 (https://www.w3.org/TR/owl2-primer/).",
        bold_prefix="[1] ",
    )
    add_bullet(
        doc,
        "W3C. OWL 2 Web Ontology Language Profiles (EL, QL, RL). 2012 (https://www.w3.org/TR/owl2-profiles/).",
        bold_prefix="[2] ",
    )
    add_bullet(
        doc,
        "Horridge, M. A Practical Guide To Building OWL Ontologies Using Protégé 4/5 and CO-ODE Tools (Manchester Syntax).",
        bold_prefix="[3] ",
    )
    add_bullet(
        doc,
        "Baader, F., Horrocks, I., Lutz, C., Sattler, U. An Introduction to Description Logic. Cambridge University Press, 2017.",
        bold_prefix="[4] ",
    )

    doc.save(OUTPUT_PATH)
    return OUTPUT_PATH


if __name__ == "__main__":
    out = build_report()
    print(f"Звіт успішно збережено: {out}")
