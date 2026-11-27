"""Генератор оформленого звіту Звіт_Лаб_1.docx для Лабораторної роботи № 1.

Використовує фактичні результати виконання cinema_models.py без жодних вигаданих даних.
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

from cinema_models import (
    PRODUCTION_RULES,
    collect_report_data,
    find_by_relation,
    find_path,
    get_ancestors,
    get_inherited_properties,
    main as run_models_main,
)


STUDENT_NAME = "Горбик Станіслав Олегович"
BASE_DIR = Path(__file__).resolve().parent
SCREENSHOTS_DIR = BASE_DIR / "screenshots"
OUTPUT_PATH = BASE_DIR / "Звіт_Лаб_1.docx"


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
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(code_text.strip())
    r.font.name = "Courier New"
    r.font.size = Pt(9)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_screenshot(
    doc: Document,
    img_path: Path,
    caption: str,
    width_cm: float = 15.5,
) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(6)
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(10.5)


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
        r.font.size = Pt(10.5)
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
            p.paragraph_format.line_spacing = 1.1
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(10.5)
            if col_widths_cm:
                cells[c_idx].width = Cm(col_widths_cm[c_idx])

    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def build_report() -> Path:
    data = collect_report_data()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run_models_main()
    full_stdout = buf.getvalue()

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
    p_title.paragraph_format.space_before = Pt(14)
    p_title.paragraph_format.space_after = Pt(4)
    rt = p_title.add_run("ЗВІТ З ЛАБОРАТОРНОЇ РОБОТИ № 1")
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(15)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(8)
    rs = p_sub.add_run(
        "Тема: Формалізація знань предметної області засобами класичних моделей представлення знань"
    )
    rs.italic = True
    rs.font.name = "Times New Roman"
    rs.font.size = Pt(12.5)

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_meta.paragraph_format.space_after = Pt(10)
    rm = p_meta.add_run(
        f"Виконав: {STUDENT_NAME}, студент групи ______________\n"
        "Предметна область: Рекомендаційна система контенту (стрімінг фільмів)\n"
        "Файл реалізації: lab1/cinema_models.py"
    )
    rm.font.name = "Times New Roman"
    rm.font.size = Pt(11.5)

    # --- 1. Мета роботи та опис предметної області ---
    add_heading_1(doc, "1. Мета роботи та вибір предметної області")
    add_body(
        doc,
        "Набути практичних навичок виявлення, аналізу й формалізації знань обраної предметної "
        "області засобами трьох класичних моделей представлення знань — продукційної, фреймової "
        "та семантичної мережі — реалізувати спрощену версію кожної моделі мовою Python і виконати "
        "порівняльний аналіз їхньої виразної здатності та обчислювальних обмежень.",
        bold_prefix="Мета роботи: ",
    )
    add_body(
        doc,
        "Для наскрізного семестрового проєкту обрано варіант № 4 із переліку методичних вказівок — "
        "«Рекомендаційна система контенту (стрімінг фільмів)» (кодове ім'я проєкту — cinema). "
        "Область охоплює фільми, їхні жанрові, числові й вікові характеристики, профілі підписки "
        "користувачів, правила рекомендацій і доступу, а також зв'язки між фільмами, режисерами "
        "та компонентами платформи. Ця предметна область природно масштабується для всіх восьми "
        "робіт курсу: у роботах № 2–5 поняття перейдуть у формальну OWL-онтологію зі SWRL-правилами, "
        "у роботі № 6 — у граф знань Neo4j, у роботі № 7 — у гібридний SPARQL/векторний пошук у "
        "GraphDB, а в роботі № 8 — у рекомендаційний прототип зі зв'язками на відкриті сутності Wikidata.",
        bold_prefix="Опис предметної області: ",
    )

    # --- 2. Виявлення знань та обґрунтування моделей (Етап 2) ---
    add_heading_1(doc, "2. Виявлення знань та обґрунтування моделей представлення")
    add_body(
        doc,
        "На етапі аналізу предметної області виявлено: 13 вихідних декларативних фактів "
        "(8 фільмів, 3 користувачі, 2 факти перегляду), 9 продукційних правил вигляду ЯКЩО–ТО "
        "(включно з багато-кроковими ланцюжками виведення), 7 фреймів у двох ієрархіях "
        "наслідування (Content → VideoContent → FeatureFilm / AnimatedFilm; User → PremiumUser / MinorUser), "
        "23 поняття семантичної мережі з 5 типами відношень (is-a, part-of, has-property, directed-by, "
        "has-genre) і 5 компетентнісних питань (CQ1–CQ5).",
    )

    add_heading_2(doc, "2.1. Перелік виявлених фактів і правил")
    add_bullet(
        doc,
        "8 об'єктів типу film («Інтерстеллар», «Початок», «Матриця», «Той, хто біжить по лезу 2049», "
        "«Хрещений батько», «Паразити», «Віднесені привидами», «Темний лицар») з атрибутами genre, "
        "release_year, imdb_rating, age_limit, premium_only; 3 користувачі (u_olena, u_taras, u_maria) "
        "з атрибутами age, subscription, favorite_genres, watched_count; 2 факти watched.",
        bold_prefix="Декларативні факти (13 шт.): ",
    )
    rules_summary = [
        ("R1 (rule_classic_film)", "ЯКЩО release_year < 2000 І imdb_rating >= 8.0", "classification = classic_hit"),
        ("R2 (rule_top_rated)", "ЯКЩО imdb_rating >= 8.5", "classification = top_rated"),
        ("R3 (rule_age_restricted)", "ЯКЩО user.age < 18 І film.age_limit >= 18", "access_restriction = age_limit_18_plus"),
        ("R4 (rule_premium_required)", "ЯКЩО subscription == free І premium_only", "access_restriction = requires_premium"),
        ("R5 (rule_genre_candidate)", "ЯКЩО genre у favorite_genres І не переглянуто", "candidate_recommendation"),
        ("R6 (rule_priority_recommendation)", "ЯКЩО є candidate І classification І немає restriction", "priority_recommendation (крок 2)"),
        ("R7 (rule_blocked_recommendation)", "ЯКЩО є candidate І access_restriction", "blocked_recommendation (крок 2)"),
        ("R8 (rule_loyal_vip)", "ЯКЩО subscription == premium І watched_count >= 50", "loyalty_status = vip_cinephile"),
        ("R9 (rule_early_access)", "ЯКЩО loyalty_status == vip_cinephile", "perk = early_access_premieres (крок 2)"),
    ]
    add_styled_table(
        doc,
        ["Правило", "Умова (ЯКЩО)", "Висновок (ТО)"],
        [[a, b, c] for a, b, c in rules_summary],
        [4.5, 6.8, 5.7],
    )

    add_heading_2(
        doc,
        "2.2. Обґрунтування вибору моделей через шість вимог лекції 1 (п. 1.4)",
    )
    add_body(
        doc,
        "Вибір моделі представлення для кожного фрагмента знань ґрунтується на шести критеріях якості "
        "моделей представлення знань (лекція 1, п. 1.4): однозначність, несуперечливість, повнота, "
        "поповнюваність, наочність і наявність механізму виведення [2].",
    )
    add_styled_table(
        doc,
        ["Фрагмент знання", "Обрана модель", "Обґрунтування через 6 вимог (лекція 1, п. 1.4)"],
        [
            [
                "Конкретні фільми, користувачі та історія переглядів",
                "Декларативні факти (робоча пам'ять)",
                "Забезпечують максимальну однозначність (фіксовані пари ключ–значення) і легку "
                "поповнюваність (додавання нового словника не змінює правил). Водночас самі факти не "
                "мають вбудованого механізму виведення і дають лише локальну повноту опису об'єктів.",
            ],
            [
                "Бізнес-логіка підбору рекомендацій, вікового цензу, доступу й бонусів",
                "Продукційна модель (ЯКЩО–ТО)",
                "Має вбудований механізм виведення (forward chaining) для багатокрокової дедукції "
                "та високу поповнюваність (нове правило додається незалежно). Наочність висока для "
                "окремого правила, але несуперечливість і повнота потребують зовнішнього контролю "
                "за конфліктами правил [2, 3].",
            ],
            [
                "Типізовані сутності платформи: Content, VideoContent, FeatureFilm, User, PremiumUser",
                "Фреймова модель (класи Python)",
                "Забезпечує високу наочність структури слотів і однозначність типів за умовчанням. "
                "Повнота опису типового екземпляра досягається через механізм наслідування й "
                "перевизначення слотів; несуперечливість у межах однієї ієрархії підтримується "
                "структурою класів, а поповнюваність — створенням нових підкласів.",
            ],
            [
                "Таксономія, композиція платформи, зв'язки з режисерами та жанрами",
                "Семантична мережа",
                "Дає найвищу наочність асоціативних зв'язків (графічне дерево понять і дуг), "
                "високу поповнюваність (додавання нової дуги не ламає наявний граф) і простий "
                "механізм виведення через транзитивний обхід відношень is-a і part-of. Водночас "
                "однозначність і несуперечливість без формальних аксіом є обмеженими [2].",
            ],
        ],
        [3.6, 3.2, 10.2],
    )

    # --- 3. Продукційна модель + Дослідницьке завдання (Етап 3) ---
    add_heading_1(doc, "3. Продукційна модель та дослідження ефективності виведення")
    add_body(
        doc,
        "Робоча пам'ять реалізована як список словників facts (13 вихідних фактів), база правил — "
        f"як список із {len(PRODUCTION_RULES)} функцій-перевірок. Функція forward_chaining() ітеративно "
        "застосовує всі правила до досягнення фіксованої точки. На ітерації 1 виводяться первинні "
        "класифікації (classic_hit, top_rated), обмеження доступу, кандидати та VIP-статус; на "
        "ітерації 2 отримані факти активують похідні правила (priority_recommendation, "
        "blocked_recommendation, perk). Фактичний протокол запуску:",
    )

    prod_lines = []
    for line in full_stdout.splitlines():
        if line.startswith("=== 2. ФРЕЙМОВА МОДЕЛЬ ==="):
            break
        prod_lines.append(line)
    add_code_block(doc, "\n".join(prod_lines))
    add_screenshot(
        doc,
        SCREENSHOTS_DIR / "01_production_iter1.jpg",
        "Рис. 1. Виконання скрипту lab1/cinema_models.py: продукційна модель (ітерація 1)",
    )

    add_heading_2(
        doc,
        "3.1. Дослідницьке завдання: асимптотична складність і порівняння з алгоритмом RETE",
    )
    add_body(
        doc,
        "Нехай R — кількість правил, F — кількість фактів у робочій пам'яті, I — кількість ітерацій "
        "до фіксованої точки, а k — максимальна арність з'єднань у правилах (у нашому коді правила "
        "R3, R4, R5, R6, R7 попарно з'єднують списки сутностей, тобто k = 2). На кожній ітерації "
        "кожне правило з R повторно переглядає всі F фактів: унарні правила (R1, R2, R8, R9) "
        "виконуються за O(F), а бінарні (R3–R7) — за O(F^2) у гіршому випадку. Перевірка "
        "унікальності candidate not in facts (де facts має розмір O(F)) для O(F^2) кандидатів "
        "у найгіршому випадку дає O(F^3), або O(F^2) за використання хеш-множини. Отже, загальна "
        "часова складність наївної реалізації forward_chaining() становить O(I · R · F^2) (з лінійним "
        "пошуком дублікатів — до O(I · R · F^3)), адже на кожній ітерації вся база фактів "
        "зіставляється з усіма правилами заново без збереження стану.",
        bold_prefix="Оцінка складності нашої реалізації: ",
    )
    add_body(
        doc,
        "Промисловий алгоритм RETE (Ch. Forgy, 1979; 1982) [1] усуває повторний перебір за рахунок "
        "трьох механізмів: (1) побудови спрямованого ациклічного графа умов (альфа-мережа для "
        "окремих умов, бета-мережа для з'єднань між фактами); (2) інкрементальної обробки — при "
        "появі або зміні факту мережею проходять лише дельти (нові/видалені факти), а не вся робоча "
        "пам'ять; (3) спільного використання (node sharing) однакових умов між різними правилами. "
        "Компроміс RETE полягає в обміні пам'яті на час: у альфа- і бета-пам'яті постійно зберігаються "
        "часткові збіги (partial matches), що різко підвищує витрати оперативної пам'яті, але "
        "зменшує час зіставлення на ітерації до пропорційного кількості змінених фактів ΔF замість "
        "R · F^k [1, 3].",
        bold_prefix="Механізм RETE та компроміс пам'ять/час: ",
    )
    add_body(
        doc,
        "На навчальній базі з 9 правил і 13–50 фактів наївний алгоритм працює за частки мілісекунди. "
        "Різниця стає практично відчутною приблизно починаючи з 50–100+ правил і сотень або тисяч "
        "фактів (особливо за наявності правил з 2–3 умовами з'єднання та частими оновленнями робочої "
        "пам'яті в реальному часі), коли квадратичне повторне сканування O(I · R · F^2) призводить "
        "до затримок у сотні мілісекунд і секунди, а інкрементальний RETE або його сучасний нащадок "
        "PHREAK (у Drools) залишається лінійним щодо потоку змін [1, 3].",
        bold_prefix="Поріг практичної переваги RETE: ",
    )

    # --- 4. Фреймова модель (Етап 4) ---
    add_heading_1(doc, "4. Фреймова модель та онтологічні зобов'язання")
    add_body(
        doc,
        "Фрейми реалізовані як ієрархії класів Python із базовим класом Frame. Наслідування та "
        "перевизначення слотів за умовчанням продемонстровані у двох гілках: Content → VideoContent → "
        "FeatureFilm / AnimatedFilm та User → PremiumUser / MinorUser. У табл. нижче наведено "
        "перевизначені слоти за умовчанням, а далі — фактичний вивід програми.",
    )
    add_styled_table(
        doc,
        ["Фрейм (клас)", "Батьківський фрейм", "Перевизначені або додані слоти за умовчанням"],
        [
            ["Content", "Frame", "content_type='general', age_limit=0, max_quality='HD', premium_only=False"],
            ["VideoContent", "Content", "перевизначено content_type='video'; додано language='en'"],
            ["FeatureFilm", "VideoContent", "перевизначено content_type='feature_film', max_quality='4K'; duration_min=120"],
            ["AnimatedFilm", "VideoContent", "перевизначено content_type='animated_film', age_limit=6"],
            ["User", "Frame", "subscription='free', max_streams=1, max_quality='720p', can_download=False"],
            ["PremiumUser", "User", "перевизначено subscription='premium', max_streams=4, max_quality='4K', can_download=True"],
            ["MinorUser", "User", "перевизначено subscription='family_child'; додано max_allowed_age=12"],
        ],
        [3.3, 3.3, 10.4],
    )

    frame_lines = []
    capture = False
    for line in full_stdout.splitlines():
        if line.startswith("=== 2. ФРЕЙМОВА МОДЕЛЬ ==="):
            capture = True
        elif line.startswith("=== 3. СЕМАНТИЧНА МЕРЕЖА ==="):
            break
        if capture:
            frame_lines.append(line)
    add_code_block(doc, "\n".join(frame_lines))
    add_screenshot(
        doc,
        SCREENSHOTS_DIR / "02_production_iter2_frames.jpg",
        "Рис. 2. Виведення ітерації 2 продукційної моделі та результатів фреймової моделі",
    )

    add_body(
        doc,
        "Реалізація на класах Python неявно приймає припущення закритого світу (Closed-World Assumption, "
        "CWA) і підтримує немонотонне перевизначення значень за умовчанням: наприклад, клас User "
        "задає max_quality='720p' і max_streams=1, а дочірній клас PremiumUser перезаписує ці "
        "значення на '4K' і 4; так само FeatureFilm перевизначає max_quality із 'HD' на '4K'. "
        "Під час перенесення цієї структури в OWL (тема 2–3 курсу) ситуація змінюється принципово: "
        "дескрипційні логіки та OWL 2 базуються на припущенні відкритого світу (Open-World Assumption, "
        "OWA) і монотонності виведення — дочірній клас не може скасувати або перезаписати аксіому "
        "батьківського класу, інакше онтологія стане неконсистентною [2]. Тому в OWL замість "
        "дефолту в базовому класі User доведеться або не фіксувати жорстке значення max_quality на "
        "рівні загального User, або розділити його на взаємно несумісні (disjoint) підкласи FreeUser "
        "і PremiumUser і задати обмеження окремо на кожному з них.",
        bold_prefix="Онтологічні зобов'язання (CWA vs OWA): ",
    )

    # --- 5. Семантична мережа (Етап 5) ---
    add_heading_1(doc, "5. Семантична мережа та обхід графа")
    add_body(
        doc,
        "Семантична мережа реалізована без зовнішніх бібліотек через словник суміжності graph. "
        "Мережа містить 23 поняття та 5 типів відношень: is-a (таксономія контенту й осіб), part-of "
        "(каталог та рекомендаційний модуль як частини платформи), has-property (атрибути сутностей), "
        "directed-by та has-genre. Алгоритми обходу: find_by_relation(), транзитивний пошук предків "
        "get_ancestors() (BFS із захистом від циклів), успадкування властивостей get_inherited_properties() "
        "і пошук найкоротшого шляху find_path(). Фактичний результат роботи:",
    )
    sem_lines = []
    capture = False
    for line in full_stdout.splitlines():
        if line.startswith("=== 3. СЕМАНТИЧНА МЕРЕЖА ==="):
            capture = True
        elif line.startswith("=== 4. ВІДПОВІДІ НА COMPETENCY QUESTIONS ==="):
            break
        if capture:
            sem_lines.append(line)
    add_code_block(doc, "\n".join(sem_lines))
    add_screenshot(
        doc,
        SCREENSHOTS_DIR / "03_semantic_net_cqs.jpg",
        "Рис. 3. Результати обходу семантичної мережі та відповідей на компетентнісні питання CQ1–CQ5",
    )

    # --- 6. Порівняльний аналіз, CQ та Обмеження (Етап 6) ---
    add_heading_1(doc, "6. Порівняльний аналіз моделей, відповіді на CQ та обмеження")
    add_heading_2(doc, "6.1. Порівняльна таблиця трьох класичних моделей (домен cinema)")
    add_styled_table(
        doc,
        ["Критерій", "Продукційна модель", "Фреймова модель", "Семантична мережа"],
        [
            [
                "Що найпростіше виразити",
                "Умовні правила рекомендацій, фільтрацію за віком і підпискою, багатокрокові бонуси",
                "Ієрархії контенту й користувачів із типовими слотами та параметрами за умовчанням",
                "Асоціативні зв'язки (режисери, жанри, склад платформи) і таксономію понять",
            ],
            [
                "Що найскладніше виразити",
                "Структурну ієрархію класів і успадкування атрибутів (потрібні додаткові правила)",
                "Складну логіку взаємодії кількох незалежних об'єктів (user × film) і виведення фактів",
                "Чисельні пороги (imdb_rating >= 8.5, age < 18) та логічні заборони доступу",
            ],
            [
                "Механізм виведення",
                "Ітеративний forward chaining до фіксованої точки",
                "Наслідування слотів ООП і перевизначення дефолтів у підкласах",
                "Прямий пошук дуг і транзитивний BFS-обхід відношень is-a / part-of",
            ],
            [
                "Розширюваність",
                "Висока для нових правил, але зростає ризик конфліктів без мета-правил",
                "Добра через підкласи, але жорстка схема класів у Python",
                "Найвища: довільні вузли й ребра додаються без зміни структури коду",
            ],
        ],
        [3.2, 4.6, 4.6, 4.6],
    )

    add_heading_2(doc, "6.2. Відповіді на компетентнісні питання (Competency Questions)")
    cq_rows = [[c["id"], c["question"], c["model"], c["answer"]] for c in data["cqs"]]
    add_styled_table(
        doc,
        ["ID", "Компетентнісне питання", "Модель / механізм", "Отримана відповідь програми"],
        cq_rows,
        [1.2, 5.2, 3.8, 6.8],
    )

    add_heading_2(doc, "6.3. Обмеження реалізації та шляхи їх вирішення у промисловості")
    add_bullet(
        doc,
        "Наївне пряме виведення має складність O(I · R · F^2) і на кожній ітерації повторно "
        "переглядає всю робочу пам'ять без індексації. У промислових системах це вирішується "
        "алгоритмами RETE / PHREAK (наприклад, Apache Drools або CLIPS), які будують мережу "
        "часткових збігів і реагують лише на змінені факти [1, 3].",
        bold_prefix="1. Продуктивність і масштабованість: ",
    )
    add_bullet(
        doc,
        "Наш цикл forward_chaining() лише додає нові факти і не вміє автоматично відкликати "
        "раніше виведені висновки, якщо вихідний факт змінився (наприклад, Тарас поновив підписку "
        "з free на premium — старе блокування requires_premium саме не зникне). До того ж правило "
        "R6 покладається на те, що R3/R4 спрацювали на першій ітерації. У промислових рушіях "
        "(Drools, CLIPS) це вирішується системами підтримки істинності (Truth Maintenance System, "
        "TMS) і явними пріоритетами активації правил (salience / conflict resolution) [2, 3].",
        bold_prefix="2. Відсутність немонотонного виведення (TMS) і розв'язання конфліктів: ",
    )
    add_bullet(
        doc,
        "Фрейми Python і граф у словнику не перевіряють логічну несуперечливість знань (наприклад, "
        "одночасну належність об'єкта до двох несумісних класів) і не підтримують відкритий світ. "
        "Ці обмеження усуваються в формальних онтологічних стеках OWL 2 + reasoner'ах HermiT / Pellet "
        "(теми 2–5 курсу) та у спеціалізованих графових СУБД на кшталт Neo4j і GraphDB (теми 6–7).",
        bold_prefix="3. Контроль суперечностей і зберігання великих графів: ",
    )

    # --- 7. Висновки та джерела ---
    add_heading_1(doc, "7. Висновки")
    add_body(
        doc,
        "У ході виконання лабораторної роботи № 1 обрано наскрізну предметну область — "
        "рекомендаційну систему стрімінгу фільмів (cinema) — та формалізовано її знання за допомогою "
        "трьох класичних моделей у скрипті lab1/cinema_models.py. Реалізовано продукційну модель із "
        "9 правил і двокроковим прямим виведенням (13 вихідних і 37 виведених фактів за 2 ітерації), "
        "фреймову ієрархію з наслідуванням і перевизначенням слотів за умовчанням, а також "
        "семантичну мережу з 23 понять і 5 типів відношень. Програмно отримано відповіді на всі "
        "5 компетентнісних питань, оцінено асимптотичну складність виведення та обґрунтовано "
        "необхідність переходу до формальної OWL-онтології у наступних роботах курсу.",
    )

    add_heading_1(doc, "8. Список використаних джерел")
    add_bullet(
        doc,
        "Forgy, C. L. Rete: A fast algorithm for the many pattern/many object pattern match problem. "
        "Artificial Intelligence, 1982, Vol. 19(1), pp. 17–37 (та PhD-дисертація C. L. Forgy, CMU, 1979).",
        bold_prefix="[1] ",
    )
    add_bullet(
        doc,
        "Russell, S., Norvig, P. Artificial Intelligence: A Modern Approach (4th ed.). Pearson, 2020 "
        "(розділи щодо представлення знань, онтологій, продукційних і фреймових систем).",
        bold_prefix="[2] ",
    )
    add_bullet(
        doc,
        "Apache KIE / Drools Documentation — Rule Engine, PHREAK/Rete Algorithm and Truth Maintenance "
        "System (https://docs.drools.org/).",
        bold_prefix="[3] ",
    )

    doc.save(OUTPUT_PATH)
    return OUTPUT_PATH


if __name__ == "__main__":
    path = build_report()
    print(f"Звіт успішно збережено: {path}")
