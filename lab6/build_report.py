"""Генератор графіка profile_chart.png і звіту Звіт_Лаб_6.docx для Лабораторної роботи № 6.

Виконав: Горбик Станіслав Олегович
Використовує фактичні результати dry_run_output.txt, check_graph_output.txt, schema_output.txt,
queries_output.txt, profile_results.json та profile_plan.txt.
"""

from __future__ import annotations

import json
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


LAB6_DIR = Path(__file__).resolve().parent
STUDENT_NAME = "Горбик Станіслав Олегович"
CHART_PATH = LAB6_DIR / "profile_chart.png"
OUTPUT_PATH = LAB6_DIR / "Звіт_Лаб_6.docx"


def build_profile_chart(volumes: list[dict], out_path: Path = CHART_PATH) -> None:
    labels = [f"{v['n_events']} подій\n({v['n_nodes']} вузлів)" for v in volumes]
    m1 = [v["model1_avg"] for v in volumes]
    m2 = [v["model2_avg"] for v in volumes]

    x = list(range(len(labels)))
    width = 0.34

    plt.figure(figsize=(7.2, 4.2), dpi=180)
    b1 = plt.bar([i - width / 2 for i in x], m1, width, label="Модель 1 (подія WatchSession – вузол)")
    b2 = plt.bar([i + width / 2 for i in x], m2, width, label="Модель 2 (ярлик ACCESSED_CONTENT)")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            plt.text(
                bar.get_x() + bar.get_width() / 2,
                h,
                f"{int(round(h)):,}".replace(",", " "),
                ha="center",
                va="bottom",
                fontsize=8.5,
            )
    plt.xticks(x, labels)
    plt.ylabel("Середня кількість db hits")
    plt.title("Порівняння вартості запиту-рекомендації (db hits) у двох моделях")
    plt.grid(True, axis="y", linestyle="--", alpha=0.4)
    plt.legend()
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
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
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
        rp.font.size = Pt(11.5)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11.5)


def add_bullet(doc: Document, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(2)
    if bold_prefix:
        rp = p.add_run(bold_prefix)
        rp.bold = True
        rp.font.name = "Times New Roman"
        rp.font.size = Pt(11.5)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11.5)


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
    r.font.size = Pt(8.3)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_screenshot(doc: Document, img_path: Path, caption: str, width_cm: float = 14.8) -> None:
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
    rc.font.size = Pt(10)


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
        r.font.size = Pt(9.5)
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
            r.font.size = Pt(9.5)
            if col_widths_cm:
                cells[c_idx].width = Cm(col_widths_cm[c_idx])

    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def build_report() -> Path:
    dry_run_txt = (LAB6_DIR / "dry_run_output.txt").read_text(encoding="utf-8")
    check_txt = (LAB6_DIR / "check_graph_output.txt").read_text(encoding="utf-8")
    schema_txt = (LAB6_DIR / "schema_output.txt").read_text(encoding="utf-8")
    queries_txt = (LAB6_DIR / "queries_output.txt").read_text(encoding="utf-8")
    plan_txt = (LAB6_DIR / "profile_plan.txt").read_text(encoding="utf-8")
    profile_data = json.loads((LAB6_DIR / "profile_results.json").read_text(encoding="utf-8"))
    volumes = profile_data["volumes"]

    build_profile_chart(volumes, CHART_PATH)

    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.0)
        section.right_margin = Cm(2.0)
        add_page_number_footer(section)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(11.5)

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
    rt = p_title.add_run("ЗВІТ З ЛАБОРАТОРНОЇ РОБОТИ № 6")
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(15)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(6)
    rs = p_sub.add_run(
        "Тема: Побудова графа знань предметної області «cinema» засобами графової СУБД Neo4j"
    )
    rs.italic = True
    rs.font.name = "Times New Roman"
    rs.font.size = Pt(12)

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_meta.paragraph_format.space_after = Pt(8)
    rm = p_meta.add_run(
        f"Виконав: {STUDENT_NAME}, студент групи ______________\n"
        "СУБД: Neo4j 5 Community (Docker) | Файли: lab6/onto_to_neo4j.py, lab6/queries_cinema.cypher, lab6/scale_graph.py"
    )
    rm.font.name = "Times New Roman"
    rm.font.size = Pt(10.5)

    # --- 1. Таблиця відображення та обґрунтування рішень (Етап 1) ---
    add_heading_1(doc, "1. Проєктування відображення онтології на property graph (Етап 1)")
    add_styled_table(
        doc,
        ["Елемент онтології cinema_v5.owl", "Елемент графа Neo4j", "Рішення та обґрунтування (лекція 6, пп. 6.5–6.6)"],
        [
            [
                "Усі 57 індивідів (фільми, особи, жанри, теми, настрої, країни, сеанси)",
                "Вузол (:Resource {id, iri})",
                "Спільна технічна мітка Resource і constraint UNIQUE на id гарантують ідемпотентний MERGE.",
            ],
            [
                "Класи Content, VideoContent, FeatureFilm, AnimatedFilm, Person, Director, Actor, User, FreeUser, PremiumUser, MinorUser, Genre, Theme, Mood, Country, WatchSession",
                "Мітки вузлів",
                "Усі прямі та успадковані класи матеріалізуються як мітки для швидкої фільтрації в MATCH.",
            ],
            [
                "Виведені класи ClassicFilm, TopRatedFilm, PremiumFilm, LoyalUser, ClassicViewer, PremiumContentRequester, MatchedPreferenceUser, AgePolicyViolator, AgeViolationSession, CompletedSession",
                "Мітки вузлів + список n.inferredLabels",
                "Дають змогу робити запити за виведеними класами і водночас відстежувати походження факту.",
            ],
            [
                "directedBy / directed (InverseOf)",
                "Тільки :DIRECTED_BY (VideoContent → Director)",
                "У налаштуванні PREFERRED задано directedBy; Neo4j проходить ребро в обидва напрямки.",
            ],
            [
                "sessionUser / hasSession (InverseOf)",
                "Тільки :SESSION_USER (WatchSession → User)",
                "У налаштуванні PREFERRED задано sessionUser; узгоджено з шаблоном події у scale_graph.py.",
            ],
            [
                "starsActor, hasGenre, hasTheme, hasMood, producedIn, prefersGenre, watchedContent, sessionContent",
                "Типи відношень (:STARS_ACTOR, :HAS_GENRE, ...)",
                "Дієслівні назви в UPPER_SNAKE_CASE у напрямку стрілки.",
            ],
            [
                "accessedContent (PropertyChain hasSession o sessionContent), транзитивний influencedBy, симетричний collaboratedWith",
                "Відношення з r.inferred = true / false",
                "Виведені reasoner-ом зв'язки (5 ACCESSED_CONTENT + 1 транзитивний INFLUENCED_BY) позначаються inferred=true.",
            ],
            [
                "WatchSession",
                "Вузол події + ярлик :ACCESSED_CONTENT",
                "Денормалізація: вузол зберігає час перегляду (watchedMinutes), а ярлик прискорює рекомендації.",
            ],
            [
                "hasTitle, releaseYear, durationMin, imdbRating, ageLimit, isPremiumOnly, userAge, watchedCount, activeStreams, watchedMinutes, fullName",
                "Властивості вузлів",
                "Атомарні рядкові, числові й булеві атрибути зберігаються всередині вузлів.",
            ],
        ],
        [4.8, 4.2, 8.0],
    )
    add_body(
        doc,
        "Обґрунтування ключових рішень: (1) жанри, теми, настрої та країни лишилися окремими вузлами "
        "(а не властивостями фільмів), тому що через них проходять спільні шляхи між фільмами й "
        "користувачами (Q8, Q10, Q11); (2) з кожної пари обернених властивостей перенесено лише "
        "пряму дієслівну форму (PREFERRED = {'directedBy', 'sessionUser'}), щоб уникнути подвійних "
        "ребер у графі; (3) подію WatchSession змодельовано вузлом (бо вона має власний атрибут "
        "watchedMinutes і може розширюватися пристроєм чи часом сеансу), а ярлик ACCESSED_CONTENT "
        "перенесено як матеріалізовану проєкцію.",
    )

    # --- 2. Перенесення та ідемпотентність (Етап 2) ---
    add_heading_1(doc, "2. Перенесення онтології, ідемпотентність і схема графа (Етап 2)")
    add_body(
        doc,
        "Пробний запуск (--dry-run) показав точний план запису: 57 вузлів і 129 зв'язків (із них "
        "6 виведених reasoner-ом Pellet: 5 ACCESSED_CONTENT і 1 транзитивний INFLUENCED_BY). "
        "Після запису з --clear виконано повторний запуск без --clear: кількість вузлів "
        "MATCH (n:Resource) RETURN count(n) залишилася незмінною (57 → 57), що підтверджує "
        "повну ідемпотентність. Витяг із виводу --dry-run та результату CALL db.schema.visualization():",
    )
    dry_preview = "\n".join(dry_run_txt.splitlines()[:19])
    add_code_block(doc, dry_preview + "\n...\n\n" + "\n".join(schema_txt.splitlines()[:3]))

    # --- 3. Перевірка повноти (Етап 3) ---
    add_heading_1(doc, "3. Перевірка повноти перенесення (check_graph.py, Етап 3)")
    add_body(
        doc,
        "Скрипт check_graph.py звірив усі 28 міток і 13 типів відношень між Pellet (із cinema_rules.swrl) "
        "та Neo4j і підтвердив повну відповідність («Перенесення повне», 0 розбіжностей). Також "
        "виконано 4 ручні перевірки (стверджений факт, виведений клас, виведений зв'язок і властивість даних):",
    )
    add_code_block(doc, "\n".join(check_txt.splitlines()[-16:]) + "\n\n" + "\n".join(schema_txt.splitlines()[3:]))

    # --- 4. Запити Cypher (Етап 4) ---
    add_heading_1(doc, "4. Запити Cypher та перевірка узгодженості з reasoner-ом (Етап 4)")
    add_body(
        doc,
        "Файл lab6/queries_cinema.cypher містить 12 запитів усіх потрібних видів (пошук за ключем, "
        "перехід через подію, порівняння двох властивостей, агрегація, OPTIONAL MATCH, походження "
        "фактів, shortestPath, три компетентнісні питання Q9–Q11 із Лаб. 2 та заперечення NOT EXISTS). "
        "Запити Q3 (умова u.userAge < f.ageLimit) і Q4 (мітка AgeViolationSession, виведена Pellet) "
        "повернули ідентичний результат (Session_2, User_Taras, Blade_Runner_2049), що підтверджує "
        "узгодженість графа з онтологією. Результати виконання run_queries.py:",
    )
    add_code_block(doc, queries_txt)

    # --- 5. Масштаб і PROFILE (Етап 5) ---
    add_heading_1(doc, "5. Масштабування та аналіз PROFILE (Етап 5)")
    add_body(
        doc,
        "Скрипт scale_graph.py (шаблон User – WatchSession – VideoContent / ACCESSED_CONTENT) "
        "протестовано на двох обсягах синтетичних даних (10 000 та 25 000 подій, по 3 прогони на кожному). "
        "Топ-3/топ-4 рекомендованих ідентифікаторів у обох моделях повністю збігаються (syn_i0, syn_i1, "
        "syn_i2, syn_i3); відмінність у числі score на syn_i1/syn_i2 (фільмах, які syn_a1 уже переглядав) "
        "зумовлена тим, що в моделі 1 повторні сеанси перегляду одного фільму створюють різні вузли "
        "WatchSession, тоді як MERGE (:ACCESSED_CONTENT) у моделі 2 схлопує дублікати в одне ребро.",
    )
    add_styled_table(
        doc,
        ["Обсяг подій (вузлів)", "Модель 1 (вузол WatchSession), db hits", "Модель 2 (ярлик ACCESSED_CONTENT), db hits", "Пошук за title: без індексу → з індексом"],
        [
            [
                f"{v['n_events']} ({v['n_nodes']} вузлів)",
                f"{v['model1_avg']:.1f}",
                f"{v['model2_avg']:.1f}",
                f"{v['title_no_index_avg']:.1f} → {v['title_with_index_avg']:.1f}",
            ]
            for v in volumes
        ],
        [4.2, 4.4, 4.4, 4.0],
    )
    add_screenshot(
        doc,
        CHART_PATH,
        "Рис. 1. Порівняння кількості звернень до сховища (db hits) для моделі 1 і моделі 2",
    )
    add_code_block(doc, plan_txt)

    # --- 6. Дослідницьке завдання ---
    add_heading_1(doc, "6. Дослідницьке завдання: «Подія – вузол чи відношення?»")
    v10, v25 = volumes[0], volumes[1]
    ratio_m1 = v25["model1_avg"] / v10["model1_avg"]
    ratio_m2 = v25["model2_avg"] / v10["model2_avg"]
    add_body(
        doc,
        f"1) У моделі 1 запит проходить 6 переходів по ребрах (через проміжні вузли WatchSession), "
        f"тому потребує {v10['model1_avg']:.0f} db hits на 10 тис. подій (і {v25['model1_avg']:.0f} на "
        f"25 тис.), тоді як модель 2 проходить лише 3 переходи й витрачає {v10['model2_avg']:.0f} та "
        f"{v25['model2_avg']:.0f} db hits відповідно (виграш ~{v10['model1_avg']/v10['model2_avg']:.1f}x). "
        f"2) При зростанні подій у 2.5 рази навантаження зростає швидше за 2.5x (~{ratio_m1:.2f}x у моделі 1 "
        f"та ~{ratio_m2:.2f}x у моделі 2), бо квадратично збільшується кількість пар спільних переглядів "
        f"на популярних фільмах. 3) Індекс на VideoContent(title) скоротив пошук за назвою з "
        f"{v10['title_no_index_avg']:.0f} (NodeByLabelScan по всіх 2000 вузлах) до "
        f"{v10['title_with_index_avg']:.0f} db hits (NodeIndexSeek), але не впливає на переходи по "
        "відношеннях, бо Neo4j використовує безіндексну суміжність (index-free adjacency) [1, 2].",
        bold_prefix="Частина 1 (аналіз вимірювань): ",
    )
    add_body(
        doc,
        "За критеріями лекції 6 (п. 6.5) сеанс перегляду WatchSession має власний атрибут watchedMinutes, "
        "може містити додатковий контекст (час, пристрій) і бере участь у запитах аудиту цензу (Q2–Q4). "
        "Тому для прототипу Лабораторної роботи № 8 обрано комбінований (денормалізований) підхід: "
        "WatchSession зберігається як вузол події, а ACCESSED_CONTENT — як прямий ярлик-відношення "
        "для швидких рекомендацій [1, 3]. Узгодженість підтримуватиметься транзакційним записом або "
        "регулярним повторним перенесенням через onto_to_neo4j.py --clear.",
        bold_prefix="Частина 2 (рішення для проєкту): ",
    )
    add_body(
        doc,
        "При перенесенні в Neo4j втрачаються аксіоми TBox: (1) DisjointClasses (наприклад, FreeUser ⊥ "
        "PremiumUser), (2) EquivalentTo для ClassicFilm/TopRatedFilm, (3) обмеження userAge only "
        "integer[< 18] для MinorUser. Для контролю втраченої аксіоми несумісності FreeUser ⊥ PremiumUser "
        "у графі впроваджується перевірочний запит, який повинен завжди повертати порожній результат: "
        "MATCH (u:FreeUser:PremiumUser) RETURN u.id (та для MinorUser: MATCH (u:MinorUser) WHERE "
        "u.userAge >= 18 RETURN u.id) [2, 3].",
        bold_prefix="Частина 3 (що втрачено і як замінити): ",
    )

    add_heading_1(doc, "7. Список використаних джерел")
    add_bullet(
        doc,
        "Robinson, I., Webber, J., Eifrem, E. Graph Databases (2nd ed.). O'Reilly Media, 2015 "
        "(розділи про моделювання property graph та безіндексну суміжність).",
        bold_prefix="[1] ",
    )
    add_bullet(
        doc,
        "Neo4j Documentation — Cypher Manual: Query Tuning, Execution Plans (PROFILE) and Indexes "
        "(https://neo4j.com/docs/cypher-manual/5/).",
        bold_prefix="[2] ",
    )
    add_bullet(
        doc,
        "Hogan, A. et al. Knowledge Graphs. ACM Computing Surveys, 2021, Vol. 54(4), Article 71.",
        bold_prefix="[3] ",
    )

    doc.save(OUTPUT_PATH)
    return OUTPUT_PATH


if __name__ == "__main__":
    out = build_report()
    print(f"Звіт успішно збережено: {out}")
