"""Генератор звіту Звіт_Лаб_2.docx для Лабораторної роботи № 2.

Виконав: Горбик Станіслав Олегович
Читає структуру безпосередньо з lab2/build_ontology_v2.py та ontology/cinema_v2.owl.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

from build_ontology_v2 import (
    ACTORS,
    BASE_IRI,
    CLASSES,
    COUNTRIES,
    DATA_PROPERTIES,
    DIRECTORS,
    FILMS,
    GENRES,
    MOODS,
    OBJECT_PROPERTIES,
    OWL_PATH,
    THEMES,
    USERS,
    build_ontology,
    verify_ontology,
)

STUDENT_NAME = "Горбик Станіслав Олегович"
OUTPUT_PATH = Path(__file__).resolve().parent / "Звіт_Лаб_2.docx"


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
    r.font.size = Pt(9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_screenshot_placeholder(doc: Document, title: str, hint: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, "FFF8E1")
    set_table_borders(tbl, "FFB300")
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(8)
    r1 = p.add_run(f"[Місце для скриншота: {title}]\n")
    r1.bold = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(11)
    r2 = p.add_run(hint)
    r2.italic = True
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(10)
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


def render_class_tree() -> str:
    children: dict[str | None, list[str]] = {}
    for cls_name, parent, _, _ in CLASSES:
        children.setdefault(parent, []).append(cls_name)

    lines = ["owl:Thing"]

    def walk(node: str | None, prefix: str) -> None:
        kids = children.get(node, [])
        for i, kid in enumerate(kids):
            is_last = i == len(kids) - 1
            branch = "└── " if is_last else "├── "
            lines.append(f"{prefix}{branch}{kid}")
            ext = "    " if is_last else "│   "
            walk(kid, prefix + ext)

    walk(None, "    ")
    return "\n".join(lines)


def build_report() -> Path:
    if not OWL_PATH.exists():
        build_ontology(OWL_PATH)
    stats = verify_ontology(OWL_PATH)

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
    rt = p_title.add_run("ЗВІТ З ЛАБОРАТОРНОЇ РОБОТИ № 2")
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(15)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(8)
    rs = p_sub.add_run("Тема: Проєктування таксономії та онтології предметної області в редакторі Protégé")
    rs.italic = True
    rs.font.name = "Times New Roman"
    rs.font.size = Pt(12.5)

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_meta.paragraph_format.space_after = Pt(10)
    rm = p_meta.add_run(
        f"Виконав: {STUDENT_NAME}, студент групи ______________\n"
        "Предметна область: Рекомендаційна система контенту (стрімінг фільмів)\n"
        f"Файл онтології: ontology/cinema_v2.owl | Базовий IRI: {BASE_IRI}"
    )
    rm.font.name = "Times New Roman"
    rm.font.size = Pt(11)

    # --- 1. Специфікація (METHONTOLOGY) ---
    add_heading_1(doc, "1. Специфікація онтології (методологія METHONTOLOGY)")
    add_body(
        doc,
        "Набути практичних навичок специфікації та концептуалізації онтології предметної області "
        "за методологією METHONTOLOGY [1]: сформулювати компетентнісні питання, укласти глосарій "
        "термінів, спроєктувати таксономію класів, визначити об'єктні властивості й властивості даних "
        "та заповнити індивіди в середовищі Protégé Desktop 5.6.9.",
        bold_prefix="Мета роботи: ",
    )
    add_body(
        doc,
        "Формалізація знань про каталог відеоконтенту стрімінгової платформи, його творців, "
        "жанрово-тематичні та емоційні характеристики, профілі користувачів і їхні вподобання для "
        "подальшої побудови семантичного пошуку й рекомендаційної системи на основі графа знань.",
        bold_prefix="Мета онтології: ",
    )
    add_body(
        doc,
        "До сфери охоплення (scope) включено: типи медіаконтенту (повнометражні, класичні, "
        "високорейтингові, анімаційні фільми, серіали, документальні фільми), персони (режисери, "
        "актори, категорії користувачів за підпискою та віком), довідникові поняття (жанри, теми, "
        "настрої, країни), ключові метадані (рік, тривалість, рейтинг IMDb, віковий ценз, ознака "
        "преміум-доступу) та зв'язки перегляду/вподобань. Свідомо залишено поза межами першої версії "
        "білінг, платіжні транзакції, покадрові таймкоди відеопотоку, відгуки користувачів та складні "
        "логічні аксіоми OWL (які будуть додані у лабораторних роботах № 3–4).",
        bold_prefix="Сфера застосування (Scope): ",
    )

    add_heading_2(doc, "1.1. Компетентнісні питання (CQ1–CQ10) зростаючої складності")
    cqs = [
        ("CQ1", "Просте (клас)", "Які об'єкти належать до класу AnimatedFilm або ClassicFilm?"),
        ("CQ2", "Просте (атрибут)", "Який рейтинг IMDb, рік випуску та віковий ценз має фільм «Інтерстеллар»?"),
        ("CQ3", "Прямий зв'язок", "Які фільми зняв режисер Christopher_Nolan?"),
        ("CQ4", "Багатокритеріальне", "Які фільми належать одночасно до жанру Genre_SciFi і мають настрій Mood_Philosophical?"),
        ("CQ5", "Зв'язок користувача", "Які жанри вподобала користувачка User_Olena і який контент вона вже переглянула?"),
        ("CQ6", "Фільтр доступу", "Які фільми є безкоштовними (isPremiumOnly = false) і мають віковий ценз не вище 12+?"),
        ("CQ7", "Спільні ознаки", "Які фільми поділяють тему Theme_SimulatedReality з фільмом The_Matrix?"),
        ("CQ8", "Виведення класу (reasoner)", "Чи є фільм The_Matrix (1999, IMDb 8.7) автоматично ClassicFilm та TopRatedFilm за правилами?"),
        ("CQ9", "Логічна заборона (reasoner)", "Чи виникне суперечність, якщо індивід одночасно оголосити FreeUser і PremiumUser?"),
        ("CQ10", "Багатокрокове виведення", "Чому фільм Blade_Runner_2049 недоступний для User_Taras (вік 16, безкоштовний тариф)?"),
    ]
    add_styled_table(
        doc,
        ["ID", "Рівень складності", "Формулювання компетентнісного питання"],
        [[a, b, c] for a, b, c in cqs],
        [1.4, 4.0, 11.6],
    )

    # --- 2. Глосарій термінів (Етап 2) ---
    add_heading_1(doc, "2. Глосарій термінів (стадія концептуалізації)")
    add_body(
        doc,
        f"Нижче наведено повний глосарій термінів предметної області cinema ({len(CLASSES)} класів, "
        f"{len(OBJECT_PROPERTIES)} об'єктних властивостей, {len(DATA_PROPERTIES)} властивостей даних "
        f"та {stats['individuals']} індивідів), узгоджений із файлом ontology/cinema_v2.owl.",
    )
    glossary_rows = []
    for cls_name, parent, label_uk, comment_uk in CLASSES:
        parent_note = f"підклас {parent}" if parent else "кореневий клас (owl:Thing)"
        glossary_rows.append([cls_name, f"Клас ({parent_note})", f"{label_uk}: {comment_uk}"])
    for prop_name, dom, rng, is_func, label_uk, comment_uk in OBJECT_PROPERTIES:
        func_note = ", Functional" if is_func else ""
        glossary_rows.append([prop_name, f"Об'єктна властивість ({dom} → {rng}{func_note})", f"{label_uk}: {comment_uk}"])
    for prop_name, dom, xsd_t, label_uk, comment_uk in DATA_PROPERTIES:
        glossary_rows.append([prop_name, f"Властивість даних ({dom} → xsd:{xsd_t})", f"{label_uk}: {comment_uk}"])

    add_styled_table(
        doc,
        ["Термін в онтології", "Тип елемента", "Опис природною мовою"],
        glossary_rows,
        [4.2, 5.2, 7.6],
    )

    # --- 3. Структура онтології в Protégé та обґрунтування рішень ---
    add_heading_1(doc, "3. Архітектура онтології та обґрунтування структурних рішень")
    add_body(
        doc,
        f"Онтологію збережено у форматі OWL/XML (RDF/XML) у файлі ontology/cinema_v2.owl з базовим "
        f"IRI {BASE_IRI}. Програмна перевірка через rdflib і owlready2 підтвердила повну "
        f"відповідність вимогам роботи: {stats['triples']} RDF-трійок, {stats['classes']} класів "
        f"(глибина таксономії — {stats['max_depth']} рівні), {stats['object_properties']} об'єктних "
        f"властивостей, {stats['data_properties']} властивостей даних і {stats['individuals']} "
        f"індивідів (серед них {stats['films']} фільмів і {stats['users']} користувачі).",
    )

    add_heading_2(doc, "3.1. Таксономія класів (4 рівні вкладеності)")
    add_code_block(doc, render_class_tree())
    add_screenshot_placeholder(
        doc,
        "Вкладка Entities → Classes у Protégé 5.6.9",
        "Відкрийте ontology/cinema_v2.owl у Protégé, розгорніть дерево Class hierarchy (Content → VideoContent → FeatureFilm → ClassicFilm) і замініть цю рамку на скриншот.",
    )

    add_heading_2(doc, "3.2. Об'єктні властивості та властивості даних")
    obj_rows = [
        [p, d, r, "Functional" if fn else "—", lbl]
        for p, d, r, fn, lbl, _ in OBJECT_PROPERTIES
    ]
    add_styled_table(
        doc,
        ["Об'єктна властивість", "Domain", "Range", "Характеристика", "Значення"],
        obj_rows,
        [3.4, 3.0, 2.8, 2.4, 5.4],
    )

    data_rows = [[p, d, f"xsd:{t}", lbl] for p, d, t, lbl, _ in DATA_PROPERTIES]
    add_styled_table(
        doc,
        ["Властивість даних", "Domain", "Range (XSD)", "Значення"],
        data_rows,
        [3.8, 3.2, 3.0, 7.0],
    )

    add_heading_2(doc, "3.3. Індивіди онтології (витяг із каталогу фільмів і користувачів)")
    ind_rows = [
        [
            f["id"],
            f["class"],
            f"{f['title']} ({f['year']}, IMDb {f['rating']}, {f['age']}+, prem={f['premium']})",
            f"dir={f['director']}; genres={', '.join(f['genres'])}",
        ]
        for f in FILMS
    ]
    for u in USERS:
        ind_rows.append(
            [
                u["id"],
                u["class"],
                f"{u['name']} (вік {u['age']}, переглядів {u['watched_count']})",
                f"prefers={', '.join(u['prefers'])}; watched={', '.join(u['watched'])}",
            ]
        )
    add_styled_table(
        doc,
        ["Індивід", "Клас", "Заповнені властивості даних", "Ключові об'єктні властивості"],
        ind_rows,
        [3.4, 2.8, 5.6, 5.2],
    )
    add_screenshot_placeholder(
        doc,
        "Вкладка Entities → Individuals (фільм Interstellar) у Protégé 5.6.9",
        "Оберіть індивід Interstellar, покажіть заповнені Object property assertions і Data property assertions та вставте скриншот сюди.",
    )

    add_heading_2(doc, "3.4. Дослідницьке обґрунтування ключових структурних рішень")
    add_body(
        doc,
        "Згідно з критеріями концептуалізації METHONTOLOGY та рекомендаціями Noy & McGuinness [1, 2], "
        "поняття виділяється в окремий клас, якщо воно має власні екземпляри, потенційні атрибути або "
        "повторно використовується як спільна точка зв'язку між багатьма об'єктами:",
    )
    add_bullet(
        doc,
        "Genre, Theme, Mood, Country та Director реалізовано як класи з іменованими індивідами "
        "(Genre_SciFi, Theme_SpaceTime, Mood_Philosophical, Country_USA, Christopher_Nolan), а не "
        "як рядкові поля (xsd:string). Це усуває помилки орфографії («Sci-Fi» vs «scifi»), дає змогу "
        "в майбутньому додати локалізовані описи чи посилання на Wikidata (Лаб. 8) і створює спільні "
        "вузли графа для рекомендацій та пошуку (Лаб. 6–8). Аналогічно на прикладі directedBy бачимо, "
        "що режисер має власні властивості (fullName) і знімає кілька фільмів, тому є індивідом класу Director.",
        bold_prefix="1. Клас проти властивості даних: ",
    )
    add_bullet(
        doc,
        "Відношення directedBy, hasGenre, hasTheme, hasMood, producedIn, prefersGenre і watchedContent "
        "визначено як об'єктні властивості, адже вони зв'язують два незалежні поняття предметної "
        "області (наприклад, VideoContent ↔ Director або User ↔ Genre). Натомість releaseYear, "
        "durationMin, imdbRating, ageLimit, isPremiumOnly, userAge і watchedCount не мають власної "
        "сутнісної ідентичності й потрібні для числових/булевих порівнянь — отже, вони коректно "
        "оформлені як властивості даних із точними типами XSD (xsd:integer, xsd:decimal, xsd:boolean).",
        bold_prefix="2. Об'єктна властивість проти властивості даних: ",
    )
    add_bullet(
        doc,
        "Класи ClassicFilm і TopRatedFilm розміщено як підкласи FeatureFilm (глибина 4 рівні), але "
        "на даному етапі (без аксіом Лаб. 3) належність до ClassicFilm задається явно на індивідах "
        "(The_Godfather, Pulp_Fiction). Характеристика Functional для directedBy зафіксована вже зараз, "
        "оскільки в нашій спрощеній моделі кожен фільм має одного основного постановника.",
        bold_prefix="3. Глибина таксономії та межі поточної версії: ",
    )

    # --- 4. Перевірка CQ (Етап 8) ---
    add_heading_1(doc, "4. Перевірка компетентнісних питань (Етап 8)")
    add_body(
        doc,
        "Нижче зафіксовано результати аналізу покриття сформульованих компетентнісних питань CQ1–CQ10 "
        "структурою онтології cinema_v2.owl без застосування логічного reasoner-а.",
    )
    cq_eval = [
        ("CQ1", "Так", "Пряма належність індивідів до класів AnimatedFilm (Spirited_Away) та ClassicFilm (The_Godfather, Pulp_Fiction)."),
        ("CQ2", "Так", "Властивості даних imdbRating (8.7), releaseYear (2014), ageLimit (12) заповнені для Interstellar."),
        ("CQ3", "Так", "Зв'язок directedBy веде від Interstellar, Inception і The_Dark_Knight до Christopher_Nolan (інверсія inverseOf буде додана в Лаб. 3)."),
        ("CQ4", "Так", "У фільмах заповнено об'єктні властивості hasGenre та hasMood; збіг мають Interstellar, The_Matrix, Arrival."),
        ("CQ5", "Так", "Для User_Olena задано prefersGenre (Genre_SciFi, Genre_Drama) і watchedContent (Interstellar)."),
        ("CQ6", "Так", "Фільтрація за isPremiumOnly=false та ageLimit<=12: Interstellar, Arrival, Spirited_Away, The_Truman_Show."),
        ("CQ7", "Так", "Через спільний вузол Theme_SimulatedReality зв'язані The_Matrix, Blade_Runner_2049 та The_Truman_Show."),
        ("CQ8", "Ні (частково)", "Є поля releaseYear=1999 та imdbRating=8.7, але бракує аксіом EquivalentTo (defined classes, Лаб. 3) і правил виведення (Лаб. 4), щоб reasoner вивів класифікацію автоматично."),
        ("CQ9", "Ні", "Класи FreeUser і PremiumUser створено, але бракує аксіом несумісності DisjointWith (Лаб. 3) та перевірки reasoner-ом (Лаб. 5)."),
        ("CQ10", "Ні", "Дані userAge=16, ageLimit=18, isPremiumOnly=true присутні, але бракує правил SWRL із числовим порівнянням swrlb:lessThan (Лаб. 4) для автоматичного виведення блокування."),
    ]
    add_styled_table(
        doc,
        ["ID", "Покриття без reasoner-а", "Обґрунтування / яких елементів онтології бракує"],
        [[a, b, c] for a, b, c in cq_eval],
        [1.3, 3.5, 12.2],
    )

    # --- 5. Висновки та джерела ---
    add_heading_1(doc, "5. Висновки")
    add_body(
        doc,
        f"За методологією METHONTOLOGY виконано специфікацію та концептуалізацію онтології "
        f"стрімінгової платформи фільмів (cinema). У файлі ontology/cinema_v2.owl побудовано "
        f"таксономію з {stats['classes']} класів глибиною {stats['max_depth']} рівні, "
        f"{stats['object_properties']} об'єктних властивостей і {stats['data_properties']} властивостей "
        f"даних із явно заданими доменами й діапазонами, а також {stats['individuals']} індивідів. "
        "Структурна перевірка компетентнісних питань показала, що фактологічні запити CQ1–CQ7 "
        "повністю покриті вже на поточному рівні, тоді як автоматична класифікація (CQ8), виявлення "
        "суперечностей (CQ9) та числові правила доступу (CQ10) потребують формалізації аксіомами OWL 2 "
        "та правилами SWRL у наступних лабораторних роботах № 3–4.",
    )

    add_heading_1(doc, "6. Список використаних джерел")
    add_bullet(
        doc,
        "Fernández-López, M., Gómez-Pérez, A., Juristo, N. METHONTOLOGY: From Ontological Art "
        "Towards Ontological Engineering. AAAI Spring Symposium on Ontological Engineering, 1997.",
        bold_prefix="[1] ",
    )
    add_bullet(
        doc,
        "Noy, N. F., McGuinness, D. L. Ontology Development 101: A Guide to Creating Your First "
        "Ontology. Stanford Knowledge Systems Laboratory Technical Report KSL-01-05, 2001.",
        bold_prefix="[2] ",
    )
    add_bullet(
        doc,
        "Suárez-Figueroa, M. C., Gómez-Pérez, A., Motta, E., Gangemi, A. (Eds.). Ontology "
        "Engineering in a Networked World (NeOn Methodology). Springer, 2012.",
        bold_prefix="[3] ",
    )
    add_bullet(
        doc,
        "Stanford Center for Biomedical Informatics Research. Protégé Desktop 5 Documentation "
        "(https://protegeproject.github.io/protege/).",
        bold_prefix="[4] ",
    )

    doc.save(OUTPUT_PATH)
    return OUTPUT_PATH


if __name__ == "__main__":
    out = build_report()
    print(f"Звіт успішно збережено: {out}")
