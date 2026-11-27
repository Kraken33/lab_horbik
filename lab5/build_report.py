"""Генератор графіка benchmark_chart.png і звіту Звіт_Лаб_5.docx для Лабораторної роботи № 5.

Виконав: Горбик Станіслав Олегович
Збирає фактичні результати reason_check.py, defects_experiments.py, test_onto_cinema.py,
тестів Лаб. 4 на cinema_v5.owl та scale_benchmark.py, будує графік і генерує звіт.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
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

LAB5_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = LAB5_DIR.parent
if str(LAB5_DIR) not in sys.path:
    sys.path.insert(0, str(LAB5_DIR))

from defects_experiments import run_all_experiments

STUDENT_NAME = "Горбик Станіслав Олегович"
CHART_PATH = LAB5_DIR / "benchmark_chart.png"
OUTPUT_PATH = LAB5_DIR / "Звіт_Лаб_5.docx"
BENCHMARK_RAW = LAB5_DIR / "benchmark_raw.txt"
SCALED10_CHECK = LAB5_DIR / "benchmark_scaled10_check.txt"


def parse_benchmark(raw_path: Path = BENCHMARK_RAW) -> list[dict[str, float | int]]:
    rows: list[dict[str, float | int]] = []
    text = raw_path.read_text(encoding="utf-8")
    for line in text.splitlines():
        m = re.match(r"^\s*(\d+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*$", line)
        if m:
            rows.append(
                {
                    "k": int(m.group(1)),
                    "individuals": int(m.group(2)),
                    "hermit": float(m.group(3)),
                    "pellet": float(m.group(4)),
                    "pellet_swrl": float(m.group(5)),
                }
            )
    assert rows, f"Не знайдено рядків вимірювань у {raw_path}"
    return rows


def build_benchmark_chart(rows: list[dict[str, float | int]], out_path: Path = CHART_PATH) -> None:
    xs = [r["individuals"] for r in rows]
    h = [r["hermit"] for r in rows]
    p = [r["pellet"] for r in rows]
    ps = [r["pellet_swrl"] for r in rows]

    plt.figure(figsize=(7.5, 4.3), dpi=180)
    plt.plot(xs, h, marker="o", linewidth=2.2, label="HermiT")
    plt.plot(xs, p, marker="s", linewidth=2.2, label="Pellet (без .swrl)")
    plt.plot(xs, ps, marker="^", linewidth=2.2, label="Pellet + SWRL (.swrl)")
    plt.title("Час виконання reasoner-ів залежно від розміру ABox (cinema_v5.owl)")
    plt.xlabel("Кількість індивідів в онтології")
    plt.ylabel("Середній час за 3 прогони, с")
    plt.grid(True, linestyle="--", alpha=0.45)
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
    r.font.size = Pt(8.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_screenshot(doc: Document, img_path: Path, caption: str, width_cm: float = 15.0) -> None:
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
    bench_rows = parse_benchmark(BENCHMARK_RAW)
    build_benchmark_chart(bench_rows, CHART_PATH)
    exp_res = run_all_experiments()

    reason_proc = subprocess.run(
        [
            sys.executable,
            str(LAB5_DIR / "reason_check.py"),
            str(PROJECT_ROOT / "ontology" / "cinema_v5.owl"),
            str(PROJECT_ROOT / "ontology" / "cinema_rules.swrl"),
            "5",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    test_onto_proc = subprocess.run(
        [sys.executable, str(LAB5_DIR / "test_onto_cinema.py")],
        capture_output=True,
        text=True,
        check=True,
    )
    env_v5 = os.environ.copy()
    env_v5["CINEMA_OWL"] = str(PROJECT_ROOT / "ontology" / "cinema_v5.owl")
    test_kb_proc = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "lab4" / "test_kb_cinema.py")],
        capture_output=True,
        text=True,
        env=env_v5,
        check=True,
    )
    scaled10_text = SCALED10_CHECK.read_text(encoding="utf-8").strip()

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
    rt = p_title.add_run("ЗВІТ З ЛАБОРАТОРНОЇ РОБОТИ № 5")
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(15)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(6)
    rs = p_sub.add_run(
        "Тема: Перевірка й налагодження онтології за допомогою reasoner-ів для ПО «cinema»"
    )
    rs.italic = True
    rs.font.name = "Times New Roman"
    rs.font.size = Pt(12)

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_meta.paragraph_format.space_after = Pt(8)
    rm = p_meta.add_run(
        f"Виконав: {STUDENT_NAME}, студент групи ______________\n"
        "Файли: ontology/cinema_v5.owl, ontology/cinema_sandbox.owl, lab5/test_onto_cinema.py"
    )
    rm.font.name = "Times New Roman"
    rm.font.size = Pt(10.5)

    # --- 1. Підготовка (Етап 0) ---
    add_heading_1(doc, "1. Підготовка онтології та перевірка reason_check.py (Етап 0)")
    add_body(
        doc,
        "На основі cinema_v4.owl створено перевірену онтологію ontology/cinema_v5.owl. У ній "
        "збережено пари несумісних класів із попередніх робіт (FreeUser ⊥ PremiumUser, "
        "FeatureFilm ⊥ AnimatedFilm/Series/Documentary) та додано повну несумісність верхніх "
        "класів AllDisjoint(Content, Person, WatchSession, Genre, Theme, Mood, Country) і "
        "три аксіоми AllDifferent (12 фільмів, 9 режисерів, 4 користувачі). Вивід reason_check.py "
        "за 5 прогонів:",
    )
    add_code_block(doc, reason_proc.stdout)

    # --- 2. Три виведені факти (Етап 1) ---
    add_heading_1(doc, "2. Три виведені факти, обґрунтування та перевірка мінімальності (Етап 1)")
    add_styled_table(
        doc,
        ["Виведений факт (походження)", "Мінімальне обґрунтування (аксіоми)", "Пояснення і оцінка"],
        [
            [
                "User_Olena Type LoyalUser\n(означений клас OWL)",
                "1) LoyalUser ≡ User and (watchedCount some integer[>= 50])\n"
                "2) User_Olena Type PremiumUser (⊑ User)\n"
                "3) User_Olena watchedCount 65",
                "65 >= 50, а PremiumUser є підкласом User, тому HermiT автоматично відносить "
                "Олену до LoyalUser. Висновок очікуваний.",
            ],
            [
                "User_Taras Type ClassicViewer\n(правило SWRL без swrlb:)",
                "1) WatchSession(?s) ^ sessionUser(?s,?u) ^ sessionContent(?s,?f) ^ ClassicFilm(?f) -> ClassicViewer(?u)\n"
                "2) Session_3 Type WatchSession; sessionUser User_Taras; sessionContent The_Matrix\n"
                "3) The_Matrix Type ClassicFilm (виведено з 1999 < 2000 і 8.7 >= 8.0)",
                "Тарас переглянув класичний фільм «Матриця» у сеансі Session_3, отже SWRL-правило "
                "виводить для нього тип ClassicViewer. Висновок очікуваний.",
            ],
            [
                "User_Olena accessedContent Inception\n(PropertyChain + InverseOf)",
                "1) accessedContent SuperPropertyOf (hasSession o sessionContent)\n"
                "2) hasSession InverseOf sessionUser\n"
                "3) Session_1 sessionUser User_Olena\n"
                "4) Session_1 sessionContent Inception",
                "Обернена властивість будує User_Olena hasSession Session_1, а ланцюжок "
                "замикає перехід до Inception. Висновок очікуваний.",
            ],
        ],
        [4.2, 7.2, 5.6],
    )
    add_body(
        doc,
        f"Для факту User_Olena Type LoyalUser у копії cinema_v5.owl видалено значення "
        f"User_Olena.watchedCount: до видалення isinstance(User_Olena, LoyalUser) == "
        f"{exp_res['minimality']['before']}, після видалення та перезапуску HermiT — "
        f"{exp_res['minimality']['after_removing_watchedCount']}. Обґрунтування є мінімальним.",
        bold_prefix="Перевірка мінімальності: ",
    )

    # --- 3. Дефект А (Етап 2) ---
    add_heading_1(doc, "3. Дефект А: неконсистентність через ланцюжок виведення (Етап 2)")
    add_body(
        doc,
        "Правдоподібний сценарій: розробник додає класи FamilyFriendlyFilm та AdultOnlyFilm "
        "(≡ VideoContent and ageLimit some integer[>= 18]), оголошує їх несумісними і помилково "
        "припускає, що всі топові фільми підходять для сімейного перегляду (TopRatedFilm ⊑ "
        "FamilyFriendlyFilm). На фільмі The_Godfather (ABox: FeatureFilm, imdbRating=9.2, "
        "ageLimit=18) HermiT об'єднує 4 аксіоми TBox у ланцюжок: The_Godfather → TopRatedFilm → "
        "FamilyFriendlyFilm і водночас The_Godfather → AdultOnlyFilm, що порушує Disjoint і дає "
        f"результат consistent={exp_res['defect_a']['broken']['consistent']}.",
    )
    add_styled_table(
        doc,
        ["Варіант виправлення", "Що змінюється в предметній області", "Наслідок"],
        [
            [
                "1. Прибрати TopRatedFilm SubClassOf FamilyFriendlyFilm (обрано)",
                "Високий рейтинг IMDb не гарантує відсутності дорослого цензу 18+.",
                "Онтологія стає консистентною (consistent=True); кримінальні драми 18+ лишаються TopRatedFilm.",
            ],
            [
                "2. Змінити AdultOnlyFilm (ageLimit >= 21) або прибрати Disjoint",
                "Контент 18+ формально дозволяється вважати сімейним.",
                "Порушує політику вікового контролю платформи; неприйнятно.",
            ],
            [
                "3. Замінити TopRatedFilm на HighRatedFamily ≡ TopRatedFilm and ageLimit some integer[<= 12]",
                "Відокремлює топові сімейні фільми окремим означеним класом.",
                "Коректне моделювання, якщо потрібен сімейний рейтинг без суперечності.",
            ],
        ],
        [4.8, 6.2, 6.0],
    )
    add_body(
        doc,
        f"Після застосування варіанта 1 повторний запуск HermiT підтвердив: {exp_res['defect_a']['fixed']}.",
    )

    # --- 4. Дефект Б (Етап 3) ---
    add_heading_1(doc, "4. Дефект Б: некогерентність — невиконуваний клас (Етап 3)")
    add_body(
        doc,
        "У пісочниці cinema_sandbox.owl створено клас AnimeBlockbuster із двома батьками: "
        "AnimatedFilm і TopRatedFilm. Оскільки TopRatedFilm ≡ FeatureFilm and (...), а в онтології "
        "є аксіома FeatureFilm DisjointWith AnimatedFilm, клас AnimeBlockbuster стає логічно "
        "порожнім (підкласом owl:Nothing). Результат HermiT без індивідів: "
        f"{exp_res['defect_b']['without_individual']} (онтологія консистентна, але клас червоний). "
        "Коли ми додали до нього перший індивід Test_Anime_Hit, HermiT негайно повернув: "
        f"{exp_res['defect_b']['with_individual']} — саме тому некогерентність називають "
        "«відкладеною неконсистентністю».",
    )
    add_body(
        doc,
        "Варіанти виправлення: (1, обрано) перевизначити TopRatedFilm над ширшим VideoContent "
        "замість FeatureFilm (тоді Spirited_Away з IMDb 8.6 і аніме-блокбастери стають легальними "
        "топовими творами) або (2) моделювати анімацію через властивість hasFormat замість "
        "несумісного з FeatureFilm класу. У робочій cinema_v5.owl невиконуваних класів немає.",
    )

    # --- 5. Дефект В (Етап 4) ---
    add_heading_1(doc, "5. Дефект В: «сюрпризи» відкритого світу і відсутності унікальних імен (Етап 4)")
    add_styled_table(
        doc,
        ["Сюрприз (помилка в даних)", "Версія v4 (до аксіом)", "Версія v5 (після аксіом)", "Що спрацювало"],
        [
            [
                "C1 (domain): User_Olena.sessionUser = User_Maria",
                f"Консистентна; User_Olena стає WatchSession={exp_res['defect_v']['C1']['v4']['olena_is_WatchSession']}",
                f"НЕКОНСИСТЕНТНА (consistent={exp_res['defect_v']['C1']['v5']['consistent']})",
                "AllDisjoint(Person, WatchSession, ...)",
            ],
            [
                "C2 (Functional + поширення): Session_5 має Parasite і The_Godfather",
                "Консистентна; Parasite стає ClassicFilm=True, а SWRL виводить User_Ivan як ClassicViewer=True!",
                f"НЕКОНСИСТЕНТНА (consistent={exp_res['defect_v']['C2']['v5']['consistent']})",
                "AllDifferent(фільми) заборонив злиття індивідів",
            ],
            [
                "C3 (min 1): новий FeatureFilm('Unfinished_Film') без hasGenre",
                "Консистентна",
                f"Консистентна (consistent={exp_res['defect_v']['C3']['consistent']})",
                "OWA не ловить пусті поля; перевірено у Тесті 8 (CWA)",
            ],
        ],
        [4.5, 4.7, 3.8, 4.0],
    )

    # --- 6. Журнал дефектів ---
    add_heading_1(doc, "6. Журнал дефектів та змін у cinema_v5.owl")
    add_styled_table(
        doc,
        ["№", "Дефект / зміна", "Обґрунтування (аксіоми)", "Рішення і чому"],
        [
            [
                "1",
                "User_Olena виводилася як WatchSession при помилці domain (C1)",
                "sessionUser Domain WatchSession; присвоєно User_Olena",
                "Додано AllDisjoint верхніх класів (Content, Person, WatchSession, Genre, Theme, Mood, Country)",
            ],
            [
                "2",
                "Злиття Parasite і The_Godfather у sessionContent (C2)",
                "sessionContent FunctionalProperty; no-UNA в OWL",
                "Додано AllDifferent для 12 фільмів, 9 режисерів і 4 користувачів у cinema_v5.owl",
            ],
            [
                "3",
                "Незаповнений hasGenre при min 1 не викликає помилку в OWL (C3)",
                "Open-World Assumption для VideoContent SubClassOf hasGenre min 1 Genre",
                "Додано перевірку у закритому світі в test_onto_cinema.py (Тест 8)",
            ],
        ],
        [1.0, 4.8, 5.2, 6.0],
    )

    # --- 7. Порівняння HermiT і Pellet (Етап 5) ---
    add_heading_1(doc, "7. Порівняння HermiT, Pellet та Pellet+SWRL (Етап 5)")
    add_body(
        doc,
        "За результатами 5 прогонів (розділ 1) HermiT і Pellet без зовнішнього файлу .swrl "
        "виводять ідентичну множину з 24 нових типів індивідів (повні для OWL 2 DL). Pellet+SWRL "
        "додає ще 5 типів за правилами з swrlb: (CompletedSession для Session_1, 3, 4; "
        "AgeViolationSession для Session_2 і похідний AgePolicyViolator для User_Taras — разом 29). "
        "Перший прогін зазвичай повільніший через холодний старт JVM та ініціалізацію бібліотек, "
        "тому для об'єктивності порівнюється середнє за кількома прогонами. "
        "Перевірка сумісності тестів Лабораторної роботи № 4 (test_kb_cinema.py) на cinema_v5.owl "
        "пройшла без жодних помилок:",
    )
    add_code_block(
        doc,
        "\n".join(line for line in test_kb_proc.stdout.splitlines() if not line.startswith("* Owlready")),
    )

    # --- 8. Регресійні тести (Етап 6) ---
    add_heading_1(doc, "8. Регресійні тести онтології (test_onto_cinema.py, Етап 6)")
    test_rows = [
        ["1", "Структурний", "—", "Консистентність cinema_v5.owl + cinema_rules.swrl у Pellet"],
        ["2", "Структурний", "—", "Когерентність: відсутність невиконуваних класів"],
        ["3", "Позитивний", "CQ8", "The_Matrix автоматично виводиться як ClassicFilm і TopRatedFilm"],
        ["4", "Негативний", "CQ8", "Spirited_Away (AnimatedFilm) і Arrival (7.9) не є TopRatedFilm"],
        ["5", "Позитивний", "CQ10", "Session_2 → AgeViolationSession і User_Taras → AgePolicyViolator"],
        ["6", "Негативний", "CQ10", "User_Maria не виводиться як AgePolicyViolator"],
        ["7", "Позитивний / власт.", "CQ5", "User_Olena → LoyalUser і PropertyChain accessedContent містить Inception"],
        ["8", "Структурний + CWA", "—", "Наявність Disjoint(FreeUser, PremiumUser) і перевірка C3 (hasGenre у всіх відео)"],
        ["9", "Мутаційний (C1)", "—", "User_Olena.sessionUser = User_Maria викликає неконсистентність"],
        ["10", "Мутаційний (C2)", "—", "Друге значення sessionContent для Session_5 викликає неконсистентність"],
    ]
    add_styled_table(
        doc,
        ["№", "Вид тесту", "КП (Лаб. 2)", "Що перевіряється"],
        test_rows,
        [1.1, 3.4, 2.1, 10.4],
    )
    add_code_block(doc, test_onto_proc.stdout)

    # --- 9. Дослідницьке завдання ---
    add_heading_1(doc, "9. Дослідницьке завдання: «Який reasoner обрати для мого проєкту?»")
    add_heading_2(doc, "9.1. Експеримент із масштабуванням ABox")
    add_body(
        doc,
        "Оскільки cinema_v5.owl містить 57 індивідів (у 5 разів більше, ніж 11 індивідів у прикладі "
        "методички), початковий крок k=50 (2850 індивідів) перевищив 4 хвилини на одному HermiT, "
        "тому в scale_benchmark.py адаптовано діапазон SIZES = [1, 5, 10, 20] (57–1140 індивідів, "
        "що точно відповідає діапазону 11–1100 у методичці):",
    )
    add_styled_table(
        doc,
        ["k", "Індивідів", "HermiT, с", "Pellet, с", "Pellet + SWRL, с"],
        [
            [
                str(r["k"]),
                str(r["individuals"]),
                f"{r['hermit']:.2f}",
                f"{r['pellet']:.2f}",
                f"{r['pellet_swrl']:.2f}",
            ]
            for r in bench_rows
        ],
        [2.0, 3.5, 3.5, 3.5, 4.5],
    )
    add_screenshot(
        doc,
        CHART_PATH,
        "Рис. 1. Залежність середнього часу роботи HermiT, Pellet і Pellet+SWRL від кількості індивідів",
    )
    add_body(
        doc,
        f"1) Зростання часу: на діапазоні 57→1140 індивідів час HermiT зріс із {bench_rows[0]['hermit']:.2f} с "
        f"до {bench_rows[-1]['hermit']:.2f} с, Pellet — із {bench_rows[0]['pellet']:.2f} с до "
        f"{bench_rows[-1]['pellet']:.2f} с, Pellet+SWRL — із {bench_rows[0]['pellet_swrl']:.2f} с до "
        f"{bench_rows[-1]['pellet_swrl']:.2f} с (надлінійне зростання при збільшенні ABox через табличну "
        f"обробку AllDifferent і з'єднань SWRL). "
        f"2) Ціна SWRL: різниця між Pellet+SWRL і чистим Pellet становить "
        f"{bench_rows[0]['pellet_swrl'] - bench_rows[0]['pellet']:.2f} с на k=1 і "
        f"{bench_rows[-1]['pellet_swrl'] - bench_rows[-1]['pellet']:.2f} с на k=20. "
        f"3) Накладні витрати JVM: між k=1 і k=5..10 час змінюється помірно, оскільки ~1.5–2.5 с "
        f"займає запуск процесу java і серіалізація в owlready2. "
        f"4) Кратність висновків на scaled_10.owl підтверджено вибірковою перевіркою reason_check.py:\n{scaled10_text}",
    )
    add_body(
        doc,
        "Обмеження методики: усі k копій є структурно однаковими клонами; час вимірюється разом із "
        "стартом JVM та обміном файлами owlready2; TBox (20 класів) залишається незмінним.",
        bold_prefix="Обмеження методики: ",
    )

    add_heading_2(doc, "9.2. Обґрунтування вибору reasoner-а та аналіз профілю OWL 2")
    add_body(
        doc,
        "З урахуванням конструкцій (qualified cardinality, allValuesFrom, datatype restrictions, "
        "InverseOf, Transitive, Symmetric) наша онтологія належить до повного профілю OWL 2 DL [4]. "
        "Спеціалізований поліноміальний reasoner ELK (профіль OWL 2 EL) [3] для повної онтології "
        "недоступний, оскільки не підтримує allValuesFrom (MinorUser), SymmetricProperty і "
        "DisjointClasses із запереченням. Відповідно до результатів бенчмарка й теорії [1, 2]:\n"
        "• у Protégé під час розробки — HermiT [1] (швидший на робочому обсязі k=1..5: 2.09 с "
        "проти 2.96 с у Pellet, має Explanation Workbench, а правила зі swrlb: відокремлені; водночас "
        "на великих ABox 570–1140 індивідів Pellet виявився швидшим за HermiT: 24.27 с проти 48.50 с);\n"
        "• для автоматичних регресійних тестів — Pellet+SWRL [2] (єдиний із двох виконує swrlb:lessThan "
        "і swrlb:greaterThanOrEqual у cinema_rules.swrl);\n"
        "• у прототипі систем Лаб. 6–8 — попередня матеріалізація висновків Pellet-ом при перенесенні "
        "в Neo4j (Лаб. 6) та використання правил OWL 2 RL безпосередньо у GraphDB (Лаб. 7), щоб "
        "онлайн-запити не залежали від повільного перерахунку табличного reasoner-а.",
    )

    add_heading_1(doc, "10. Список використаних джерел")
    add_bullet(
        doc,
        "Glimm, B., Horrocks, I., Motik, B., Stoilos, G., Wang, Z. HermiT: An OWL 2 Reasoner. "
        "Journal of Automated Reasoning, 2014, Vol. 53, pp. 245–269.",
        bold_prefix="[1] ",
    )
    add_bullet(
        doc,
        "Sirin, E., Parsia, B., Cuenca Grau, B., Kalyanpur, A., Katz, Y. Pellet: A Practical "
        "OWL-DL Reasoner. Journal of Web Semantics, 2007, Vol. 5(2), pp. 51–53.",
        bold_prefix="[2] ",
    )
    add_bullet(
        doc,
        "Kazakov, Y., Krötzsch, M., Simančík, F. The Incredible ELK: From Polynomial Procedures "
        "to Efficient Reasoning with EL Ontologies. Journal of Automated Reasoning, 2014, Vol. 53.",
        bold_prefix="[3] ",
    )
    add_bullet(
        doc,
        "W3C Recommendation. OWL 2 Web Ontology Language Profiles (Second Edition). 2012 "
        "(https://www.w3.org/TR/owl2-profiles/).",
        bold_prefix="[4] ",
    )

    doc.save(OUTPUT_PATH)
    return OUTPUT_PATH


if __name__ == "__main__":
    out = build_report()
    print(f"Звіт успішно збережено: {out}")
