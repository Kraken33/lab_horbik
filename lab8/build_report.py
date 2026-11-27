"""Генератор діаграм (architecture_diagram.png, rec_metrics_chart.png) і звіту Звіт_Лаб_8.docx.

Виконав: Горбик Станіслав Олегович
Читає фактичні результати роботи програм Лабораторної роботи № 8 та формує підсумковий звіт DOCX.
"""

from __future__ import annotations

import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor


LAB8_DIR = Path(__file__).resolve().parent
LAB7_DIR = LAB8_DIR.parent / "lab7"
ARCH_PATH = LAB8_DIR / "architecture_diagram.png"
CHART_PATH = LAB8_DIR / "rec_metrics_chart.png"
OUTPUT_PATH = LAB8_DIR / "Звіт_Лаб_8.docx"
STUDENT_NAME = "Горбик Станіслав Олегович"


def parse_rec_summary(block_text: str) -> list[dict[str, float | str]]:
    """Витягує підсумкову таблицю метрик рекомендацій з блоку виводу recommend.py eval."""
    m = re.search(
        r"Середнє за \d+ об'єктами;.*\n\s+метод.*\n((?:\s+\w+\s+.*\n?)+)",
        block_text,
    )
    if not m:
        raise ValueError("Не знайдено таблиці середніх метрик")
    rows = []
    for line in m.group(1).strip().splitlines():
        parts = line.split()
        if len(parts) == 6:
            rows.append(
                {
                    "method": parts[0],
                    "P": float(parts[1]),
                    "R": float(parts[2]),
                    "MRR": float(parts[3]),
                    "nDCG": float(parts[4]),
                    "cov": float(parts[5]),
                }
            )
    return rows


def build_architecture_diagram(out_path: Path = ARCH_PATH) -> None:
    """Малює архітектурну схему наскрізної пошуково-рекомендаційної системи «cinema»."""
    fig, ax = plt.subplots(figsize=(11.2, 6.2), dpi=180)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 62)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#EBF3FA", ec="#1F4E79", title_color="#1F4E79"):
        patch = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.6,rounding_size=1.2",
            facecolor=fc, edgecolor=ec, linewidth=1.6,
        )
        ax.add_patch(patch)
        ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top",
                fontsize=9.2, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + (h - 2.8) / 2, body, ha="center", va="center",
                fontsize=7.8, color="#222222", linespacing=1.28)

    def arrow(x1, y1, x2, y2, label="", color="#334E68", rad=0.0):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>", color=color, lw=1.4,
                            connectionstyle=f"arc3,rad={rad}"),
        )
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mx, my + 1.1, label, ha="center", va="bottom",
                    fontsize=7.2, color=color, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))

    # Рівень 1: Зовнішні дані та онтологія
    box(3, 44, 24, 13, "Wikidata (WDQS, CC0)",
        "skos:exactMatch (9 режисерів)\nlinked_data.py -> SPARQL VALUES\nP569 (рік нар.), P27 (громадянство)",
        fc="#FFF4E5", ec="#B45309", title_color="#92400E")

    box(36, 44, 30, 13, "Онтологія cinema_v8.owl + SWRL",
        "22+ класи, 5 ознак рекомендацій\ncinema_rules.swrl (swrlb:)\nadd_texts.py + add_triples.py\nПеревірка: Pellet / HermiT",
        fc="#EBF3FA", ec="#1F4E79", title_color="#1F4E79")

    box(74, 44, 23, 13, "Neo4j 5 Community",
        "onto_to_neo4j.py (67 вузлів,\n156 зв'язків, 6 виведено)\nCypher Q1–Q12, PROFILE,\nмітки Pellet+SWRL",
        fc="#E8F5E9", ec="#2E7D32", title_color="#1B5E20")

    # Рівень 2: RDF-сховище та Індекси
    box(10, 24, 34, 13, "Ontotext GraphDB 10.8.14 Free",
        "Репозиторій cinema (OWL2-RL Optimized)\n1099 явних -> 3361 трійок з виведенням\nHTTP SPARQL API (store.py, port 7200)\nВиводить: directed, accessedContent, PremiumFilm",
        fc="#EDE9FE", ec="#5B21B6", title_color="#4C1D95")

    box(55, 24, 39, 13, "Модуль вербалізації та індексів",
        "search.py build --vectors\nindex_cinema.json (12 вербалізованих описів)\nTF-IDF (words, chars 3–5), BM25 (k1=1.2, b=0.75)\nvectors_cinema.npy (12x384, MiniLM-L12-v2)",
        fc="#F3F4F6", ec="#374151", title_color="#111827")

    # Рівень 3: Двигуни та Прототип
    box(6, 4, 27, 13, "Семантичний пошук (search.py)",
        "SPARQL-фільтри (free_catalog,\nbefore2000, family_12)\nГібрид RRF(bm25, vector)\nМетрики: MRR=1.00, nDCG@5=0.99",
        fc="#E0F2FE", ec="#0369A1", title_color="#075985")

    box(38, 4, 28, 13, "Рекомендації (recommend.py)",
        "Ваги ознак ln(N / df)\nСхожі: RRF(idf, vector)\nПерсональні: ^sessionUser/sessionContent\nПояснення + захист прив. історії",
        fc="#DCFCE7", ec="#15803D", title_color="#166534")

    box(71, 4, 26, 13, "Прототип (app.py CLI)",
        "Команди: s (пошук + | фільтр),\nr (схожі), u (користувач + холд. старт),\ni (картка + Wikidata), f, h, q",
        fc="#FCE7F3", ec="#9D174D", title_color="#831843")

    # Стрілки
    arrow(27.6, 50.5, 35.4, 50.5, "P569, P27")
    arrow(66.6, 50.5, 73.4, 50.5, "Pellet+SWRL")
    arrow(47, 43.4, 32, 37.6, "RDF/XML + OWL2-RL")
    arrow(44.6, 30.5, 54.4, 30.5, "SPARQL")
    arrow(22, 23.4, 19.5, 17.6, "Фільтри + ASK")
    arrow(34, 23.4, 48, 17.6, "Ознаки + user_items")
    arrow(70, 23.4, 29, 17.6, "BM25 + вектори", rad=0.08)
    arrow(74, 23.4, 56, 17.6, "Вектори + docs")
    arrow(33.6, 10.5, 37.4, 10.5, "")
    arrow(66.6, 10.5, 70.4, 10.5, "Пояснення")
    arrow(33.6, 8.2, 70.4, 8.2, "Пошук + фільтр", rad=-0.16)

    ax.set_title("Архітектурна схема наскрізної інтелектуальної пошуково-рекомендаційної системи «cinema» (Лаб. 1–8)",
                 fontsize=11, fontweight="bold", color="#1F4E79", pad=8)
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()


def build_rec_metrics_chart(
    rec_k3: list[dict],
    ablation: list[tuple[str, list[dict]]],
    out_path: Path = CHART_PATH,
) -> None:
    """Малює 2-панельний графік: методи рекомендацій (k=3) та ablation study ознак."""
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.4), dpi=180)

    # Панель 1: 5 методів (P@3, R@3, MRR, nDCG)
    methods = [r["method"] for r in rec_k3]
    x = list(range(len(methods)))
    w = 0.20
    metrics_cfg = [
        ("P", "P@3", "#5B9BD5"),
        ("R", "R@3", "#70AD47"),
        ("MRR", "MRR", "#ED7D31"),
        ("nDCG", "nDCG@3", "#1F4E79"),
    ]
    for idx, (key, lbl, col) in enumerate(metrics_cfg):
        vals = [r[key] for r in rec_k3]
        bars = axes[0].bar([i + (idx - 1.5) * w for i in x], vals, w, label=lbl, color=col)
        for b in bars:
            h = b.get_height()
            axes[0].text(b.get_x() + b.get_width() / 2, h + 0.015, f"{h:.2f}",
                         ha="center", va="bottom", fontsize=6.6, rotation=90)
    axes[0].set_title("Якість рекомендацій за методами (k=3)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(methods)
    axes[0].set_ylim(0, 1.15)
    axes[0].set_ylabel("Значення метрики")
    axes[0].grid(True, axis="y", linestyle="--", alpha=0.4)
    axes[0].legend(fontsize=7.5, loc="upper left", ncol=2)

    # Панель 2: Ablation study (nDCG@3 для idf та hybrid)
    labels = ["Усі 5 ознак"] + [f"Без {name}" for name, _ in ablation]
    base_idf = next(r["nDCG"] for r in rec_k3 if r["method"] == "idf")
    base_hyb = next(r["nDCG"] for r in rec_k3 if r["method"] == "hybrid")
    idf_vals = [base_idf] + [next(r["nDCG"] for r in rows if r["method"] == "idf") for _, rows in ablation]
    hyb_vals = [base_hyb] + [next(r["nDCG"] for r in rows if r["method"] == "hybrid") for _, rows in ablation]

    x2 = list(range(len(labels)))
    w2 = 0.34
    b1 = axes[1].bar([i - w2 / 2 for i in x2], idf_vals, w2, label="idf (зважена Жаккара)", color="#2E7D32")
    b2 = axes[1].bar([i + w2 / 2 for i in x2], hyb_vals, w2, label="hybrid RRF(idf, vector)", color="#1F4E79")
    for bars in (b1, b2):
        for b in bars:
            h = b.get_height()
            axes[1].text(b.get_x() + b.get_width() / 2, h + 0.015, f"{h:.2f}",
                         ha="center", va="bottom", fontsize=7.5)
    axes[1].set_title("Внесок ознак (ablation study, nDCG@3)")
    axes[1].set_xticks(x2)
    axes[1].set_xticklabels(labels, rotation=16, ha="right", fontsize=8)
    axes[1].set_ylim(0, 1.05)
    axes[1].grid(True, axis="y", linestyle="--", alpha=0.4)
    axes[1].legend(fontsize=7.5, loc="lower left")

    fig.suptitle("Оцінювання рекомендацій та внеску ознак графа знань (ПО «cinema», Лаб. 8)", fontsize=10.5)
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


def add_code_block(doc: Document, code_text: str, font_size: float = 8.0) -> None:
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


def add_image(doc: Document, img_path: Path, caption: str, width_cm: float = 16.0) -> None:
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
    font_size: float = 8.8,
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
    add_triples_out = (LAB8_DIR / "add_triples_output.txt").read_text(encoding="utf-8")
    enrich_add_out = (LAB8_DIR / "enrich_add_output.txt").read_text(encoding="utf-8")
    store_v8_out = (LAB8_DIR / "store_v8_output.txt").read_text(encoding="utf-8")
    linked_fetch_out = (LAB8_DIR / "linked_fetch_output.txt").read_text(encoding="utf-8")
    features_out = (LAB8_DIR / "features_output.txt").read_text(encoding="utf-8")
    rec_users_out = (LAB8_DIR / "rec_users_output.txt").read_text(encoding="utf-8")
    session_out = (LAB8_DIR / "session_cinema.txt").read_text(encoding="utf-8")
    ablation_text = (LAB8_DIR / "ablation_results.txt").read_text(encoding="utf-8")

    rec_k3 = parse_rec_summary((LAB8_DIR / "eval_rec_k3.txt").read_text(encoding="utf-8"))
    rec_k5 = parse_rec_summary((LAB8_DIR / "eval_rec_k5.txt").read_text(encoding="utf-8"))

    ablation_blocks = re.split(r"=== WITHOUT (\w+) ===", ablation_text)
    ablation_data: list[tuple[str, list[dict]]] = []
    for i in range(1, len(ablation_blocks), 2):
        ablation_data.append((ablation_blocks[i], parse_rec_summary(ablation_blocks[i + 1])))

    build_architecture_diagram(ARCH_PATH)
    build_rec_metrics_chart(rec_k3, ablation_data, CHART_PATH)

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
    rt = p_title.add_run("ЗВІТ З ЛАБОРАТОРНОЇ РОБОТИ № 8")
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(14.5)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(6)
    rs = p_sub.add_run(
        "Тема: Розробка прототипу інтелектуальної пошукової/рекомендаційної системи на основі графа знань"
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
        "Онтологія: ontology/cinema_v8.owl | Wikidata (27.11.2026, ліцензія CC0)"
    )
    rm.font.name = "Times New Roman"
    rm.font.size = Pt(10.5)

    # --- Розділ 1 ---
    add_heading_1(doc, "1. Ознаки для рекомендацій і посилання на Wikidata (Етап 1)")
    add_body(
        doc,
        "Для побудови рекомендацій на основі знань онтологію cinema_v7.owl доповнено таблицею "
        "lab8/triples_cinema.csv (72 рядки): додано два нові класи ознак (NarrativeStyle «Стиль оповіді» "
        "із 5 індивідами та Setting «Середовище дії» із 4 індивідами), дві об'єктні властивості-ознаки "
        "(hasNarrativeStyle, hasSetting), нового користувача User_Dmytro (без сеансів перегляду — для "
        "перевірки холодного старту) та 9 перевірених зовнішніх посилань skos:exactMatch на Wikidata "
        "для всіх 9 режисерів. Загалом об'єкти пошуку описуються 5 властивостями-ознаками (5–6 ознак на фільм).",
    )
    feat_props_table = [
        ["directedBy (наявна)", "знято режисером", "Director (9 індивідів)", "Спільна авторська школа (Нолан — 3, Вільньов — 2 фільми)"],
        ["hasGenre (наявна)", "має жанр", "Genre (6 індивідів)", "Базова тематико-жанрова належність (Драма 10, Sci-Fi 6, Кримінал 4)"],
        ["hasTheme (наявна)", "має тему", "Theme (6 індивідів)", "Ключова ідея сюжету (Симульована реальність 3, Соціальна нерівність 3)"],
        ["hasNarrativeStyle (нова)", "стиль оповіді", "NarrativeStyle (5 індивідів)", "Нелінійна оповідь (4), антиутопія/нео-нуар (3), сага (2), сатира (2), магічний реалізм (2)"],
        ["hasSetting (нова)", "середовище дії", "Setting (4 індивіди)", "Сучасний мегаполіс (5), світ майбутнього (3), замкнений простір (3), сюрреалістичний світ (3)"],
    ]
    add_styled_table(
        doc,
        ["Властивість", "Назва (label)", "Діапазон (кількість значень)", "Роль у рекомендаціях"],
        feat_props_table,
        [3.8, 3.0, 4.2, 6.3],
        font_size=8.4,
    )
    wd_verify_rows = [
        ["Christopher_Nolan", "Q25191", "10", "людина (Q5), 1970, UK/US filmmaker", "Підтверджено"],
        ["Lana_Wachowski", "Q9545711", "2", "людина (Q5), 1965, American film director", "Підтверджено"],
        ["Denis_Villeneuve", "Q548823", "3", "людина (Q5), 1967, Canadian film director", "Підтверджено"],
        ["Francis_Ford_Coppola", "Q56094", "10", "людина (Q5), 1939, American filmmaker", "Підтверджено"],
        ["Quentin_Tarantino", "Q3772", "10", "людина (Q5), 1963, American filmmaker", "Підтверджено"],
        ["Bong_Joon_Ho", "Q495980", "5", "людина (Q5), 1969, South Korean filmmaker", "Підтверджено"],
        ["Hayao_Miyazaki", "Q55400", "8", "людина (Q5), 1941, Japanese animator", "Підтверджено"],
        ["Peter_Weir", "Q55424", "10", "людина (Q5), 1944, Australian film director", "Підтверджено"],
        ["Frank_Darabont", "Q295445", "2", "людина (Q5), 1959, American film director", "Підтверджено"],
    ]
    add_styled_table(
        doc,
        ["Сутність cinema", "Wikidata ID", "Кандидати пошуку", "Атрибути звірки (P31, P569, опис)", "Статус"],
        wd_verify_rows,
        [3.6, 2.0, 2.2, 6.8, 2.7],
        font_size=8.3,
    )
    add_body(
        doc,
        "Перевірка add_triples.py із правилами cinema_rules.swrl (reasoner Pellet) підтвердила повну "
        "консистентність ontology/cinema_v8.owl. Після збагачення з Wikidata (Етап 2) усі три сховища "
        "синхронізовано: у GraphDB (OWL2-RL) через CLEAR DEFAULT та повторний імпорт (1099 явних і 3361 "
        "виведена трійка), у Neo4j 5 (onto_to_neo4j.py --clear і check_graph.py -> 67 вузлів, 156 зв'язків, "
        "«Перенесення повне») та у пошуковому індексі (search.py build --vectors).",
    )
    add_code_block(
        doc,
        add_triples_out + "\n--- після збагачення з Wikidata ---\n" + enrich_add_out + "\n--- GraphDB store.py ---\n" + store_v8_out,
        font_size=7.9,
    )

    # --- Розділ 2 ---
    add_heading_1(doc, "2. Отримання фактів із Wikidata (Етап 2)")
    add_body(
        doc,
        "За допомогою linked_data.py запитом SPARQL до сервісу https://query.wikidata.org/sparql (WDQS) "
        "отримано дві властивості для всіх 9 режисерів: P569 (дата народження -> birthYear «рік народження», "
        "xsd:integer) та P27 (країна громадянства -> citizenship «громадянство», xsd:string; для "
        "Christopher_Nolan отримано два значення: «Сполучене Королівство» і «Сполучені Штати Америки»). "
        "Дата отримання даних: 27 листопада 2026 р. Ліцензія структурованих даних Wikidata — CC0 1.0 "
        "(Public Domain Dedication), що дозволяє вільне копіювання й інтеграцію у базу знань без обмежень. "
        "Ручна перевірка 3 режисерів на вебсторінках Wikidata підтвердила точність: Q25191 (Крістофер Нолан, "
        "нар. 30.07.1970, Велика Британія/США), Q548823 (Дені Вільньов, нар. 03.10.1967, Канада), "
        "Q55400 (Хаяо Міядзакі, нар. 05.01.1941, Японія).",
    )
    add_code_block(doc, linked_fetch_out, font_size=7.8)

    # --- Розділ 3 ---
    add_heading_1(doc, "3. Рекомендації схожих об'єктів і персональні рекомендації (Етап 3)")
    add_body(
        doc,
        "Перевірка командою features підтвердила, що кожен із 12 фільмів має від 5 до 6 ознак із "
        "людиночитаними українськими назвами (без технічних ідентифікаторів). Нижче наведено витяг ознак, "
        "порівняння 6 фільмів у методах jaccard та idf і персональні рекомендації трьом користувачам.",
    )
    add_code_block(doc, "\n".join(features_out.splitlines()[:6]) + "\n...", font_size=7.7)
    rec_cmp_rows = [
        ["Interstellar", "1. Arrival (0.500), 2. Blade_Runner_2049 (0.333), 3. Inception (0.273)", "1. Arrival (0.388), 2. Inception (0.220), 3. Blade_Runner_2049 (0.204)", "idf підняв Inception вище Blade_Runner через рідкісного режисера (w=1.386) і нелінійну оповідь (1.099) проти частої Драми (0.182)"],
        ["Inception", "1. Interstellar (0.273), 2. The_Dark_Knight (0.250), 3. The_Matrix (0.250)", "1. The_Dark_Knight (0.241), 2. Interstellar (0.220), 3. The_Matrix (0.195)", "Бойовик і Нолан (по w=1.386) переважили над спільною частою Sci-Fi (w=0.693)"],
        ["The_Matrix", "1. Blade_Runner_2049 (0.444), 2. Inception (0.250), 3. Interstellar (0.182)", "1. Blade_Runner_2049 (0.402), 2. Inception (0.195), 3. The_Dark_Knight (0.184)", "idf вивів Dark_Knight на 3-є через спільні Бойовик та антиутопію (w=1.386+1.386)"],
        ["The_Godfather", "1. Pulp_Fiction (0.500), 2. The_Dark_Knight (0.300), 3. The_Green_Mile (0.300)", "1. Pulp_Fiction (0.334), 2. The_Green_Mile (0.201), 3. The_Dark_Knight (0.157)", "Класичний приклад: за jaccard нічия 3/10, а idf ставить Green_Mile вище через рідкісну «класичну драматичну сагу» (df=2, w=1.792 > 0.876)"],
        ["Parasite", "1. The_Dark_Knight (0.300), 2. Pulp_Fiction (0.200), 3. The_Godfather (0.200)", "1. The_Dark_Knight (0.177), 2. Inception (0.157), 3. The_Truman_Show (0.136)", "idf піднімає сатиру The_Truman_Show (df=2, w=1.792) і Трилер Inception (w=1.792) у топ-3"],
        ["The_Green_Mile", "1. The_Godfather (0.300), 2. The_Dark_Knight (0.273), 3. Arrival (0.182)", "1. The_Godfather (0.201), 2. The_Dark_Knight (0.176), 3. Spirited_Away (0.104)", "Рідкісний «магічний реалізм» (df=2, w=1.792) підняв Spirited_Away на 3-є місце"],
    ]
    add_styled_table(
        doc,
        ["Фільм", "Топ-3 (jaccard)", "Топ-3 (idf)", "Пояснення збігу / розбіжності"],
        rec_cmp_rows,
        [2.5, 4.5, 4.5, 5.8],
        font_size=7.9,
    )
    add_body(
        doc,
        "Персональні рекомендації будуються за SPARQL-шляхом ^ns:sessionUser/ns:sessionContent (об'єднання ознак "
        "переглянутих фільмів у профіль користувача та виключення вже бачених). Застосування фільтрів "
        "free_catalog (для User_Olena та User_Taras) і family_12 (для User_Maria) миттєво виключає "
        "преміум-фільми чи стрічки 16+/18+, залишаючи лише допустимі пропозиції:",
    )
    add_code_block(doc, rec_users_out, font_size=7.7)

    # --- Розділ 4 ---
    add_heading_1(doc, "4. Консольний прототип системи app.py (Етап 4)")
    add_body(
        doc,
        "Усі модулі об'єднано в консольному прототипі lab8/app.py. Повний протокол виконання сценарію "
        "commands_cinema.txt демонструє перегляд фільтрів (f), семантичний і гібридний пошук (s), "
        "рекомендації схожих фільмів (r), персональні рекомендації (u), картку режисера з посиланням на "
        "Wikidata та завантаженими фактами (i Christopher_Nolan -> Q25191, 1970, Велика Британія/США), "
        "обробку холодного старту (u User_Dmytro), неіснуючого користувача (u nobody) і некоректного вводу (i invalid id):",
    )
    add_code_block(doc, session_out, font_size=7.6)

    # --- Розділ 5 ---
    add_heading_1(doc, "5. Оцінювання рекомендацій та регресійна перевірка пошуку (Етап 5)")
    add_body(
        doc,
        "До запуску рекомендацій складено еталонний набір lab8/gold_rec_cinema.csv для 10 фільмів каталогу "
        "(по 2–3 експертно схожих об'єкти без самого фільму). Нижче наведено зведені метрики для k=3 і k=5. "
        "Повторна перевірка пошуку Лаб. 7 командою search.py eval gold_cinema.csv --k 3 на версії v8 дала "
        "ідентичні значення (words MRR=0.46, chars MRR=0.68, bm25 MRR=0.46, vector MRR=0.89, hybrid MRR=1.00, "
        "nDCG@3=0.97), що підтверджує відсутність регресії.",
    )
    rec_tbl_rows = []
    for r3, r5 in zip(rec_k3, rec_k5):
        rec_tbl_rows.append([
            str(r3["method"]),
            f"{r3['P']:.2f}", f"{r3['R']:.2f}", f"{r3['MRR']:.2f}", f"{r3['nDCG']:.2f}", f"{r3['cov']:.2f}",
            f"{r5['P']:.2f}", f"{r5['R']:.2f}", f"{r5['MRR']:.2f}", f"{r5['nDCG']:.2f}", f"{r5['cov']:.2f}",
        ])
    add_styled_table(
        doc,
        ["Метод", "P@3", "R@3", "MRR@3", "nDCG@3", "Покр.3", "P@5", "R@5", "MRR@5", "nDCG@5", "Покр.5"],
        rec_tbl_rows,
        [1.9, 1.4, 1.4, 1.6, 1.7, 1.5, 1.4, 1.4, 1.6, 1.7, 1.7],
        font_size=8.4,
    )

    # --- Розділ 6: Підсумкова документація ---
    add_heading_1(doc, "6. Підсумкова документація наскрізного проєкту (Етап 6)")
    add_image(
        doc,
        ARCH_PATH,
        "Рис. 1. Архітектурна схема прототипу інтелектуальної пошуково-рекомендаційної системи «cinema»",
        width_cm=15.8,
    )

    decisions = [
        ["Лаб. 1", "Розділення знань на 3 класичні моделі (продукції, фрейми, сем. мережа)", "Задало чітку архітектуру правил доступу (18+, преміум) та ієрархію класів"],
        ["Лаб. 2", "Виділення Genre, Theme, Mood, Director у класи з індивідами (cinema_v2.owl)", "Створило спільні вузли перетину графа, необхідні для Cypher, SPARQL і рекомендацій"],
        ["Лаб. 3", "Формалізація OWL 2 DL: EquivalentTo (TopRatedFilm, ClassicFilm), InverseOf, Transitive", "Забезпечило автоматичну класифікацію фільмів без дублювання тверджень"],
        ["Лаб. 4", "Подія WatchSession + PropertyChain accessedContent + SWRL (cinema_rules.swrl)", "Відокремило n-арні перегляди від статичних вподобань і виявило вікові порушення"],
        ["Лаб. 5", "Захисні аксіоми AllDisjoint + AllDifferent + регресійні тести (cinema_v5.owl)", "Унеможливило тихі логічні злиття та несанкціоноване змішування сутностей"],
        ["Лаб. 6", "Перенесення в Neo4j 5 (модель події vs ярлик, індексування ресурсів)", "Прискорило пошук за назвою (4026 -> 3 db hits) та зберегло висновки Pellet+SWRL"],
        ["Лаб. 7", "GraphDB OWL2-RL + компактна вербалізація + RRF(bm25, vector) з фільтрами", "Дало MRR=1.00, nDCG@5=0.99 у пошуку; зафіксувало межі OWL 2 RL щодо SWRL"],
        ["Лаб. 8", "Ознаки NarrativeStyle/Setting + skos:exactMatch (Wikidata) + app.py", "Додало пояснювані рекомендації (hybrid nDCG@3=0.81) і зовнішні факти з Wikidata"],
    ]
    add_styled_table(
        doc,
        ["Етап", "Ключове інженерне рішення", "Вплив на кінцеву систему"],
        decisions,
        [1.4, 7.6, 8.3],
        font_size=8.2,
    )
    add_body(
        doc,
        "При масштабуванні каталогу у 100 разів (1200+ фільмів, тисячі користувачів) повний матричний "
        "перебір векторів (vectors @ q) потребуватиме наближеного векторного індексу (HNSW/FAISS), а "
        "послідовні SPARQL-запити в Recommender.load_features() (по запиту на кожну властивість) — батчингу "
        "або кешування графа. На поточних 12 об'єктах вимірювання Етапу 5 виявили конкретне головне "
        "вузьке місце базового рішення для розвитку в курсовому проєкті: розрив між розрідженим графовим "
        "ранжуванням і неструктурованою векторною схожістю разом із ігноруванням контекстних обмежень у "
        "рекомендаціях. Так, на Parasite (jaccard P@3=0.00, idf nDCG=0.31) широка ознака «Соціальна "
        "нерівність» стягувала супергеройський The_Dark_Knight, а для векторного методу на The_Green_Mile "
        "(P@3=0.00) описи не відбили жанрову близькість до класичної драми. Водночас персональні "
        "рекомендації recommend.py не накладають автоматично віковий ценз (userAge < ageLimit) і права "
        "підписки через відсутність SWRL у GraphDB OWL2-RL, вимагаючи ручного --filter.",
        bold_prefix="Обмеження, масштабування ×100 та головне вузьке місце: ",
    )
    add_body(
        doc,
        "Персональними даними є ідентифікатори, вік (userAge), кількість активних потоків та історія "
        "переглядів користувачів (WatchSession). У прототипі пояснення рекомендацій для користувача "
        "ґрунтуються виключно на узагальнених ознаках його власного профілю й не розкривають переглядів "
        "інших глядачів; вікові обмеження гарантують захист неповнолітніх (MinorUser). Зовнішні дані "
        "про режисерів отримано з Wikidata (WDQS) на умовах відкритої ліцензії CC0 1.0 зі збереженням "
        "посилання skos:exactMatch для прозорості походження факту.",
        bold_prefix="Відповідальність та конфіденційність: ",
    )

    # --- Розділ 7: Дослідницьке завдання ---
    add_heading_1(doc, "7. Обов'язкове дослідницьке завдання: «Які ознаки роблять рекомендації кращими?»")
    add_heading_2(doc, "7.1. Частина 1. Внесок ознак (ablation study)")
    add_body(
        doc,
        "Почергово вилучено кожну з 5 ознак із розділу recommend.features і виміряно метрики за k=3 на "
        "тому самому еталоні gold_rec_cinema.csv (також проаналізовано частоти df і ваги ln(12 / df)):",
    )
    ab_rows = [[
        "Усі 5 ознак (база)",
        f"{next(r['P'] for r in rec_k3 if r['method']=='idf'):.2f}",
        f"{next(r['R'] for r in rec_k3 if r['method']=='idf'):.2f}",
        f"{next(r['MRR'] for r in rec_k3 if r['method']=='idf'):.2f}",
        f"{next(r['nDCG'] for r in rec_k3 if r['method']=='idf'):.2f}",
        f"{next(r['nDCG'] for r in rec_k3 if r['method']=='hybrid'):.2f}",
    ]]
    for name, rows in ablation_data:
        ri = next(r for r in rows if r["method"] == "idf")
        rh = next(r for r in rows if r["method"] == "hybrid")
        ab_rows.append([
            f"Без {name}",
            f"{ri['P']:.2f}", f"{ri['R']:.2f}", f"{ri['MRR']:.2f}", f"{ri['nDCG']:.2f}", f"{rh['nDCG']:.2f}",
        ])
    add_styled_table(
        doc,
        ["Набір ознак", "idf P@3", "idf R@3", "idf MRR", "idf nDCG@3", "hybrid nDCG@3"],
        ab_rows,
        [4.5, 2.3, 2.3, 2.5, 2.8, 2.9],
        font_size=8.6,
    )
    add_image(
        doc,
        CHART_PATH,
        "Рис. 2. Порівняння методів рекомендацій (k=3) та результати ablation study",
        width_cm=15.8,
    )
    add_body(
        doc,
        "Найбільший внесок у якість дає ознака directedBy (вилучення обвалює idf nDCG@3 із 0.80 до 0.66, "
        "hybrid — з 0.81 до 0.71) і нова ознака hasNarrativeStyle (без неї idf nDCG@3 падає до 0.68, "
        "а MRR — із 0.93 до 0.86). Ознаки стилю мають оптимальну середню частотність (df = 2..4 з вагою "
        "ln(12/df) від 1.099 до 1.792), тому ефективно з'єднують близькі стрічки (наприклад, «магічний реалізм» "
        "між The_Green_Mile і Spirited_Away). Натомість вилучення hasTheme несподівано покращило метрики "
        "(idf nDCG@3 зріс до 0.84, MRR — до 0.95; hybrid nDCG@3 — до 0.83). Це пояснюється механізмом "
        "ln(N / df): серед 6 тем у каталозі дві є унікальними (df=1, w=2.485 для «Дорослішання» і "
        "«Свідомість і сни»), що лише збільшують знаменник w(A U B) без жодного збігу, а «Соціальна "
        "нерівність» (df=3, w=1.386) штучно завищувала схожість The_Dark_Knight із Parasite.",
    )

    add_heading_2(doc, "7.2. Частина 2. Порівняння мір схожості")
    add_body(
        doc,
        "За Етапом 5 (k=3) графові методи суттєво випереджають текстові: idf (nDCG=0.80, MRR=0.93, "
        "покриття 1.00) кращий за jaccard (nDCG=0.75, MRR=0.88), бо вага ln(N/df) пригнічує надто часту "
        "ознаку «Драма» (df=10, w=0.182) і посилює рідкісні стилі та режисерів. Текстовий метод chars (0.64) "
        "та векторний vector (0.57) виграють лише там, де зв'язки графа розходяться із загальною атмосферою "
        "сюжету — наприклад, на Parasite (vector дає MRR=1.00, знаходячи The_Truman_Show першим, тоді як "
        "jaccard дає 0.00) і на The_Dark_Knight (text дає nDCG=0.77 проти 0.47 у idf). Гібрид RRF(idf, vector) "
        "досягає найвищого середнього nDCG@3 = 0.81 і P@3 = 0.70 (на Blade_Runner_2049 піднімає точність "
        "до 1.00, виводячи The_Truman_Show до топ-3), проте на поодиноких об'єктах зі слабким векторним "
        "сигналом (The_Godfather, The_Green_Mile) шум від vector трохи занижує чистий idf.",
    )

    add_heading_2(doc, "7.3. Частина 3. Якість пов'язаних даних (Wikidata і skos:exactMatch)")
    add_body(
        doc,
        "Під час зв'язування 9 режисерів пошук за назвою у Wikidata давав від 2 кандидатів (Lana_Wachowski, "
        "Frank_Darabont) до 10 кандидатів (Christopher_Nolan, Francis_Ford_Coppola, Quentin_Tarantino, "
        "Peter_Weir — через однофамільців і тезки, наприклад австралійського режисера Пітера Віра Q55424 "
        "потрібно відрізняти від політиків і спортсменів). Звірка типу (людина Q5), року народження (P569) "
        "та громадянства (P27) виключила неоднозначність. Відповідно до Лекції 8 (п. 8.3) та досліджень "
        "Halpin et al. [3] і Bizer et al. [4], використано skos:exactMatch (анотаційну властивість), а не "
        "логічну owl:sameAs: за помилкового owl:sameAs reasoner об'єднав би всі твердження двох різних "
        "осіб у графі [1], що в умовах наших аксіом AllDifferent та функціонального directedBy миттєво "
        "призвело б до логічної суперечності онтології або масового спотворення рекомендацій.",
    )

    # --- Джерела ---
    add_heading_1(doc, "8. Список використаних джерел")
    refs = [
        ("[1] ", "Hogan, A., Blomqvist, E., Cochez, M., et al. Knowledge Graphs. ACM Computing Surveys, 54(4), 1–37 (https://kgbook.org/), 2021."),
        ("[2] ", "Herlocker, J. L., Konstan, J. A., Terveen, L. G., & Riedl, J. T. Evaluating Collaborative Filtering Recommender Systems. ACM Transactions on Information Systems (TOIS), 22(1), 5–53, 2004."),
        ("[3] ", "Halpin, H., Hayes, P. J., McCusker, J. P., McGuinness, D. L., & Thompson, H. S. When owl:sameAs Isn't the Same: An Analysis of Identity in Linked Data. ISWC, LNCS 6496, 305–320, 2010."),
        ("[4] ", "Bizer, C., Heath, T., & Berners-Lee, T. Linked Data – The Story So Far. International Journal on Semantic Web and Information Systems, 5(3), 1–22, 2009."),
        ("[5] ", "Конспект лекції № 8 з дисципліни «Інженерія знань та семантичного пошуку в інтелектуальних системах», ХНТУ (пп. 8.2–8.9)."),
    ]
    for pref, txt in refs:
        add_bullet(doc, txt, bold_prefix=pref)

    doc.save(OUTPUT_PATH)
    return OUTPUT_PATH


if __name__ == "__main__":
    out = build_report()
    print(f"Звіт успішно збережено: {out}")
