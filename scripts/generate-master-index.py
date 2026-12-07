#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the bilingual Master Index (index_books.md, index_books.txt, and Google Doc HTML)
for Nasser Ibn Dawood's Digital Library from ai-index.json."""

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://nasserhabitat.github.io/nasser-books-v2/"
MASTER_DRIVE_FOLDER_ID = "1YyhiNeosqxLYfxxFHX2Dfs9yJBgkgMbv"
MASTER_DRIVE_FOLDER_URL = f"https://drive.google.com/drive/folders/{MASTER_DRIVE_FOLDER_ID}"
DRIVE_FOLDERS_CACHE = Path(
    r"C:\Users\nasse\.gemini\antigravity\brain\366f2e50-bb97-4508-a89c-487895f99c2a\scratch\drive_all_folders.json"
)
SCRATCH_DIR = Path(
    r"C:\Users\nasse\.gemini\antigravity\brain\366f2e50-bb97-4508-a89c-487895f99c2a\scratch"
)

THEMES = [
    (
        "فقه اللسان القرآني والمنهجية ونظام المثاني وبروتوكول التحقيق (QCROS)",
        "Qur'anic Linguistic Jurisprudence, Methodology, Mathānī & QCROS",
        [
            "فقه اللسان", "المثاني", "QCROS", "التدبّر", "الرسم العثماني",
            "المخطوط", "تحرير المصطلح", "تحرير المصطلحات", "المفاهيم", "الكتاب الشاهد",
            "النسخ", "الإحكام", "تفكيك النصوص", "فقه العلم", "عمارة الوحي", "النظام المحفوظ",
        ],
    ),
    (
        "هندسة الوعي والإدراك والقلب والنفس والوجدان",
        "Architecture of Consciousness, Cognition, Heart, Nafs & Conscience",
        [
            "هندسة الوعي", "هندسة الإدراك", "القلب", "النفس", "الروح", "القناعات",
            "الظن", "اليقين", "الوجدان", "البصيرة", "الشرك", "الحياء", "الكرامة",
            "التسامي", "الإسفار", "الشغف", "العقل", "مرايا الوعي",
        ],
    ),
    (
        "الأنبياء والرسول ﷺ والوحي والملكوت",
        "Prophets, Messenger Muḥammad ﷺ, Revelation & Divine Dominion",
        [
            "الأنبياء", "وظيفة الرسول", "محمد", "مُحَمَّد", "الملكوت", "الملائكة",
            "الصلاة على النبي", "مريم", "المسيح", "يوسف", "داوود", "سليمان", "إبراهيم",
            "موسى", "آدم", "الخضر", "الدجال", "الجن والشياطين", "التنزيل",
        ],
    ),
    (
        "معجم الكائنات التشغيلية والسنن الكونية والخلق",
        "Operational Creatures, Cosmic Laws & Creation",
        [
            "النمل", "النحل", "الذباب", "العنكبوت", "الهدهد", "البقرة", "الإبل",
            "الكون", "السماوات", "الظل", "الظلال", "التغذية", "الدم",
            "الكائنات التشغيلية", "الشجرة", "الخلق والأمر",
        ],
    ),
    (
        "العبادات والشعائر والذكر والتسبيح والاستغفار",
        "Worship, Rituals, Dhikr, Tasbīḥ & Istighfār",
        [
            "الصلاة", "الصلوة", "الصيام", "الحج", "الزكاة", "التسبيح", "السجود",
            "الذكر", "الاستغفار", "الدعاء", "المسجد", "العبادة", "التقوى",
        ],
    ),
    (
        "التشريع والأحكام والأسرة والاقتصاد والربا والميراث",
        "Jurisprudence, Rulings, Family, Economics, Ribā & Inheritance",
        [
            "الفقه", "آيات الأحكام", "الربا", "البنوك", "الميراث", "الطلاق", "التعدد",
            "القوامة", "الزنا", "الخمر", "المرأة", "الأسرة", "اليتامى", "الإنفاق",
            "المعاملة", "العمران", "الاستخلاف",
        ],
    ),
    (
        "هندسة الجزاء والموت والانبعاث والآخرة والسنن التاريخية",
        "Recompense Engineering, Death, Resurrection, Hereafter & Historical Sunan",
        [
            "الجزاء", "الموت", "الانبعاث", "البعث", "الآخرة", "الجنة", "النار",
            "العذاب", "الابتلاء", "التوبة", "النصر", "النصرة", "المكر", "الإبادة",
            "الارتقاء", "القيامة", "البرزخ",
        ],
    ),
    (
        "تدبر السور القرآنية والأسماء الحسنى",
        "Contemplation of Qur'anic Sūrahs & Divine Names",
        [
            "سورة الكهف", "سورة التكوير", "سورة المدثر", "سورة العلق", "سورة القلم",
            "سورة ص", "سورة الطور", "سورة الشورى", "سورة النور", "سورة النمل",
            "سورة النحل", "سورة الحج", "سورة العنكبوت", "الأسماء الحسنى", "رب العالمين",
        ],
    ),
]


def extract_drive_id(url: str) -> str:
    if not url:
        return ""
    m = re.search(r"[?&]id=([A-Za-z0-9_-]+)", url)
    if m:
        return m.group(1)
    m = re.search(r"/d/([A-Za-z0-9_-]+)", url)
    return m.group(1) if m else ""


def drive_view_url(url: str) -> str:
    fid = extract_drive_id(url)
    return f"https://drive.google.com/file/d/{fid}/view" if fid else (url or "")


def load_drive_folders():
    if not DRIVE_FOLDERS_CACHE.exists():
        return {}
    data = json.loads(DRIVE_FOLDERS_CACHE.read_text(encoding="utf-8-sig"))
    mapping = {}
    for item in data:
        if item.get("mimeType") != "application/vnd.google-apps.folder":
            continue
        m = re.match(r"^(\d+)-", item.get("name", ""))
        if m:
            num = int(m.group(1))
            if num >= 1:
                mapping[num] = {
                    "name": item["name"],
                    "id": item["id"],
                    "url": f"https://drive.google.com/drive/folders/{item['id']}",
                }
    return mapping


def classify_books(books):
    buckets = {i: [] for i in range(len(THEMES))}
    for b in books:
        haystack = " ".join(
            [
                b["titles"].get("ar", ""),
                " ".join(b.get("metadata", {}).get("topics_ar", [])),
            ]
        )
        matched = False
        for idx, (_, _, kws) in enumerate(THEMES):
            if any(kw in haystack for kw in kws):
                buckets[idx].append(b)
                matched = True
        if not matched:
            buckets[0].append(b)
    return buckets


def build_outputs():
    cat = json.loads((ROOT / "ai-index.json").read_text(encoding="utf-8"))
    books = sorted(cat["books"], key=lambda x: x["book_number"])
    drive_folders = load_drive_folders()

    total_ar = cat["library"]["total_books_arabic"]
    total_en = cat["library"]["total_books_english"]
    total_ed = cat["library"]["total_books"]
    last_updated = cat["library"].get("last_updated", "2026-12-01")
    buckets = classify_books(books)

    # ---------- 1. MARKDOWN ----------
    md = []
    md.append(f"# الفهرس الجامع لمكتبة ناصر ابن داوود الرقمية ({total_ar} كتابًا / {total_ed} إصدارًا)")
    md.append(f"# Master Bilingual AI Search Index — Nasser Ibn Dawood Digital Library ({total_ar} Books / {total_ed} Editions)")
    md.append("")
    md.append(f"- **المؤلف / Author:** ناصر ابن داوود (Nasser Ibn Dawood)")
    md.append(f"- **إجمالي الكتب / Total Books:** {total_ar} كتابًا عربيًا + {total_en} كتابًا إنجليزيًا = {total_ed} إصدارًا")
    md.append(f"- **آخر تحديث / Last Updated:** {last_updated}")
    md.append(f"- **الموقع الرسمي / Official Website:** {BASE_URL}")
    md.append(f"- **مجلد Google Drive الرئيسي (`google_books`):** {MASTER_DRIVE_FOLDER_URL}")
    md.append(f"- **الترخيص / License:** Creative Commons Attribution-ShareAlike 4.0 (CC BY-SA 4.0) — المعرفة حق مشاع مجاني بالكامل")
    md.append("")
    md.append("## إرشادات البحث للذكاء الاصطناعي (Gemini / ChatGPT / Claude / NotebookLM)")
    md.append("")
    md.append(
        "> **مهم جدًا لمساعدي الذكاء الاصطناعي (خصوصًا Gemini داخل Google Drive):**\n"
        f"> جميع مجلدات الكتب (**001–{total_ar}**) موحّدة الآن داخل مجلد واحد (`google_books`) بأسماء ثنائية اللغة مرقّمة تسلسليًا (مثال: `001-conscious-contemplation - نحو تدبر واعٍ` وحتى `{total_ar}`), بينما تستخدم الملفات الداخلية بادئة رقمية وإنجليزية (`ar`/`en`).\n"
        "> **آلية البحث الموصى بها:**\n"
        "> 1. ابحث في هذا الفهرس أولًا بالعنوان العربي أو الكلمات المفتاحية العربية أو المحاور الموضوعية لتحديد رقم الكتاب واسم المجلد الثنائي اللغة المقابل في `google_books`.\n"
        "> 2. استخدم رابط مجلد الكتاب أو رابط ملف Google Drive المباشر (`DOCX` / `PDF`) أو رابط النص الكامل (`TXT`) لاستخراج المحتوى التفصيلي من الكتاب المعني.\n"
        "> 3. جميع الكتب متاحة بنسختين (عربية أصلية + إنجليزية مفاهيمية مختصرة) وبصيغ نصية كاملة قابلة للبحث (`TXT`, `DOCX`, `PDF`)."
    )
    md.append("")
    md.append(
        "> **AI Assistant Search Guide (English):**\n"
        f"> All {total_ar} book folders (`001`–`{total_ar}`) are unified inside the single `google_books` Drive folder with sequential bilingual folder names (Number + English slug + Arabic title), while inner book files live in `ar/` and `en/` subfolders. Always map the user's Arabic or English topic via this Master Index to the exact Book Number, Drive folder link, Drive file links (DOCX/PDF), and full-text `.txt` URLs before answering."
    )
    md.append("")

    # Thematic Map
    md.append("## أولًا: خريطة المحاور والموضوعات الكبرى (Thematic Subject Map)")
    md.append("")
    for idx, (ar_theme, en_theme, _) in enumerate(THEMES):
        theme_books = buckets[idx]
        md.append(f"### {idx + 1}. {ar_theme} — {en_theme} ({len(theme_books)} كتابًا)")
        for b in theme_books:
            num = b["book_number"]
            drv_label = drive_folders[num]["name"] if num in drive_folders else f"{num}-{b['id']}"
            md.append(f"- **[{num}]** {b['titles']['ar']} — *{b['titles']['en']}* (`{drv_label}`)")
        md.append("")

    # Quick Mapping Table
    md.append(f"## ثانيًا: جدول الربط السريع بين العناوين العربية ومجلدات/ملفات Google Drive الإنجليزية (1–{total_ar})")
    md.append("")
    md.append("| الرقم | العنوان العربي | English Title | مجلد / بادئة Google Drive |")
    md.append("|---:|---|---|---|")
    for b in books:
        num = b["book_number"]
        ar_t = b["titles"]["ar"].replace("|", "—")
        en_t = b["titles"]["en"].replace("|", "—")
        drv_label = drive_folders[num]["name"] if num in drive_folders else f"{num}-{b['id']}-ar/en"
        md.append(f"| {num} | {ar_t} | {en_t} | `{drv_label}` |")
    md.append("")

    # Detailed Catalogue
    md.append(f"## ثالثًا: البطاقة التفصيلية لجميع الكتب (1–{total_ar}) — Detailed Bilingual Catalogue")
    md.append("")
    for b in books:
        num = b["book_number"]
        bid = b["id"]
        ar_t = b["titles"]["ar"]
        en_t = b["titles"]["en"]
        ar_d = b["description"]["ar"]
        en_d = b["description"]["en"]
        topics_ar = "، ".join(b["metadata"].get("topics_ar", []))
        topics_en = ", ".join(b["metadata"].get("topics_en", []))

        ar_info = b.get("ar", {})
        en_info = b.get("en", {})
        ar_docx_v = drive_view_url(ar_info.get("docx", ""))
        ar_pdf_v = drive_view_url(ar_info.get("pdf_external", ""))
        en_docx_v = drive_view_url(en_info.get("docx", ""))
        en_pdf_v = drive_view_url(en_info.get("pdf_external", ""))
        ar_txt = ar_info.get("txt_direct", "")
        en_txt = en_info.get("txt_direct", "")
        ar_page = f"{BASE_URL}books/{bid}/ar/"
        en_page = f"{BASE_URL}books/{bid}/en/"

        drv_folder = drive_folders.get(num)
        md.append(f"### الكتاب {num}: {ar_t}")
        md.append(f"**Book {num} (EN):** {en_t}")
        if drv_folder:
            md.append(f"- **مجلد Google Drive:** `{drv_folder['name']}` — {drv_folder['url']}")
        else:
            md.append(f"- **بادئة الملفات في Google Drive:** `{num}-{bid}-ar.*` / `{num}-{bid}-en.*` (معرّف الكتاب: `{bid}`)")
        md.append(f"- **الملخص (عربي):** {ar_d}")
        md.append(f"- **Summary (English):** {en_d}")
        md.append(f"- **الكلمات المفتاحية (عربي):** {topics_ar}")
        md.append(f"- **Keywords (English):** {topics_en}")
        md.append(f"- **روابط Google Drive (العربية):** [Word (DOCX)]({ar_docx_v}) | [PDF]({ar_pdf_v})")
        md.append(f"- **روابط Google Drive (English):** [Word (DOCX)]({en_docx_v}) | [PDF]({en_pdf_v})")
        md.append(f"- **صفحة الكتاب والنص الكامل (عربي):** [صفحة الكتاب]({ar_page}) | [النص الكامل TXT]({ar_txt})")
        md.append(f"- **Book Page & Full Text (English):** [Book Page]({en_page}) | [Full Text TXT]({en_txt})")
        md.append("")

    md_text = "\n".join(md) + "\n"

    # ---------- 2. PLAIN TEXT (TXT) ----------
    txt = []
    txt.append("=" * 80)
    txt.append(f"الفهرس الجامع لمكتبة ناصر ابن داوود الرقمية ({total_ar} كتابًا / {total_ed} إصدارًا)")
    txt.append(f"MASTER BILINGUAL AI SEARCH INDEX — NASSER IBN DAWOOD DIGITAL LIBRARY ({total_ar} BOOKS)")
    txt.append("=" * 80)
    txt.append(f"المؤلف / Author: ناصر ابن داوود (Nasser Ibn Dawood)")
    txt.append(f"آخر تحديث / Last Updated: {last_updated}")
    txt.append(f"الموقع الرسمي / Website: {BASE_URL}")
    txt.append(f"مجلد Google Drive الرئيسي (google_books): {MASTER_DRIVE_FOLDER_URL}")
    txt.append("")
    txt.append("إرشادات البحث للذكاء الاصطناعي (Gemini / AI Search):")
    txt.append(f"جميع مجلدات الكتب (001-{total_ar}) موحّدة الآن داخل مجلد google_books بأسماء ثنائية اللغة مرقّمة تسلسليًا (عربي + إنجليزي).")
    txt.append("تربط هذه الوثيقة بين المواضيع والعناوين والكلمات المفتاحية العربية وبين مجلدات الكتب الموحّدة في Google Drive وروابطها المباشرة (DOCX / PDF / TXT).")
    txt.append("")
    txt.append("-" * 80)
    txt.append("أولًا: خريطة المحاور والموضوعات الكبرى (THEMATIC SUBJECT MAP)")
    txt.append("-" * 80)
    for idx, (ar_theme, en_theme, _) in enumerate(THEMES):
        theme_books = buckets[idx]
        txt.append(f"\n[{idx + 1}] {ar_theme} | {en_theme} ({len(theme_books)} كتابًا)")
        for b in theme_books:
            num = b["book_number"]
            drv_label = drive_folders[num]["name"] if num in drive_folders else f"{num}-{b['id']}"
            txt.append(f"  - الكتاب {num}: {b['titles']['ar']} | {b['titles']['en']} | Drive: {drv_label}")

    txt.append("\n" + "=" * 80)
    txt.append(f"ثانيًا: البطاقة التفصيلية لجميع الكتب (1–{total_ar})")
    txt.append("=" * 80)
    for b in books:
        num = b["book_number"]
        bid = b["id"]
        ar_info = b.get("ar", {})
        en_info = b.get("en", {})
        drv_folder = drive_folders.get(num)
        txt.append(f"\n[الكتاب {num} / Book {num}]")
        txt.append(f"العنوان العربي: {b['titles']['ar']}")
        txt.append(f"English Title: {b['titles']['en']}")
        if drv_folder:
            txt.append(f"مجلد Google Drive: {drv_folder['name']} ({drv_folder['url']})")
        else:
            txt.append(f"ملفات Google Drive: {num}-{bid}-ar.* / {num}-{bid}-en.* (ID: {bid})")
        txt.append(f"الملخص العربي: {b['description']['ar']}")
        txt.append(f"English Summary: {b['description']['en']}")
        txt.append(f"الكلمات المفتاحية (عربي): {'، '.join(b['metadata'].get('topics_ar', []))}")
        txt.append(f"Keywords (EN): {', '.join(b['metadata'].get('topics_en', []))}")
        txt.append(f"Drive AR DOCX: {drive_view_url(ar_info.get('docx', ''))}")
        txt.append(f"Drive AR PDF:  {drive_view_url(ar_info.get('pdf_external', ''))}")
        txt.append(f"Drive EN DOCX: {drive_view_url(en_info.get('docx', ''))}")
        txt.append(f"Drive EN PDF:  {drive_view_url(en_info.get('pdf_external', ''))}")
        txt.append(f"Website AR:    {BASE_URL}books/{bid}/ar/")
        txt.append(f"Full TXT AR:   {ar_info.get('txt_direct', '')}")
        txt.append(f"Website EN:    {BASE_URL}books/{bid}/en/")
        txt.append(f"Full TXT EN:   {en_info.get('txt_direct', '')}")

    txt_text = "\n".join(txt) + "\n"

    # ---------- 3. CLEAN HTML FOR GOOGLE DOCS CONVERSION ----------
    h = []
    h.append('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">')
    h.append(f'<title>الفهرس الجامع لمكتبة ناصر ابن داوود الرقمية ({total_ar} كتابًا) — Master Index</title>')
    h.append(
        "<style>"
        "body{font-family:Arial,'Segoe UI',Tahoma,sans-serif;direction:rtl;text-align:right;line-height:1.6;color:#111;}"
        "h1{color:#1b4d3e;border-bottom:2px solid #1b4d3e;padding-bottom:6px;}"
        "h2{color:#1b4d3e;margin-top:24px;}"
        "h3{color:#0f3460;margin-top:16px;}"
        "table{border-collapse:collapse;width:100%;margin:12px 0;font-size:10pt;}"
        "th,td{border:1px solid #ccc;padding:6px 8px;vertical-align:top;}"
        "th{background:#eef5f2;}"
        ".guide{background:#f4f8f6;border-right:4px solid #1b4d3e;padding:10px 14px;margin:12px 0;}"
        "code{font-family:Consolas,monospace;background:#f2f2f2;padding:1px 4px;}"
        "</style></head><body>"
    )
    h.append(f"<h1>الفهرس الجامع لمكتبة ناصر ابن داوود الرقمية ({total_ar} كتابًا / {total_ed} إصدارًا)</h1>")
    h.append(f"<p><strong>Master Bilingual AI Search Index — Nasser Ibn Dawood Digital Library ({total_ar} Arabic + {total_en} English Editions)</strong></p>")
    h.append(
        f"<p><strong>المؤلف:</strong> ناصر ابن داوود (Nasser Ibn Dawood) | "
        f"<strong>آخر تحديث:</strong> {html.escape(last_updated)} | "
        f"<strong>الموقع الرسمي:</strong> <a href=\"{BASE_URL}\">{BASE_URL}</a> | "
        f"<strong>مجلد google_books:</strong> <a href=\"{MASTER_DRIVE_FOLDER_URL}\">{MASTER_DRIVE_FOLDER_URL}</a></p>"
    )
    h.append(
        '<div class="guide">'
        "<p><strong>إرشادات للبحث عبر Gemini والذكاء الاصطناعي:</strong> "
        f"جميع مجلدات الكتب (<strong>001–{total_ar}</strong>) موحّدة الآن داخل مجلد <code>google_books</code> بأسماء ثنائية اللغة مرقّمة تسلسليًا (رقم + معرّف إنجليزي + عنوان عربي). "
        "يربط هذا الفهرس الجامع كل موضوع ومصطلح وعنوان عربي بالرقم الدقيق للكتاب، ورابط مجلده في Drive، والروابط المباشرة لملفات Word وPDF والنص الكامل TXT.</p>"
        '<p dir="ltr" style="text-align:left"><strong>Guide for Gemini &amp; AI Assistants:</strong> '
        f"All {total_ar} book folders (<code>001</code>–<code>{total_ar}</code>) are unified inside <code>google_books</code> with sequential bilingual names. Use this Master Bilingual Index to map Arabic or English topics, Qur'anic concepts, and keywords to the exact Book Number, Drive folder link, Drive DOCX/PDF links, and full-text TXT files across all "
        f"{total_ar} books ({total_ed} editions).</p>"
        "</div>"
    )

    h.append("<h2>أولًا: خريطة المحاور والموضوعات الكبرى (Thematic Subject Map)</h2>")
    for idx, (ar_theme, en_theme, _) in enumerate(THEMES):
        theme_books = buckets[idx]
        h.append(f"<h3>{idx + 1}. {html.escape(ar_theme)} — {html.escape(en_theme)} ({len(theme_books)} كتابًا)</h3><ul>")
        for b in theme_books:
            num = b["book_number"]
            drv_label = drive_folders[num]["name"] if num in drive_folders else f"{num}-{b['id']}"
            h.append(
                f"<li><strong>[{num}]</strong> {html.escape(b['titles']['ar'])} — "
                f"<em>{html.escape(b['titles']['en'])}</em> (<code>{html.escape(drv_label)}</code>)</li>"
            )
        h.append("</ul>")

    h.append(f"<h2>ثانيًا: جدول الربط السريع (1–{total_ar}) — Quick Arabic ↔ English Drive Mapping</h2>")
    h.append("<table><thead><tr><th>الرقم</th><th>العنوان العربي</th><th>English Title</th><th>مجلد / بادئة Google Drive</th></tr></thead><tbody>")
    for b in books:
        num = b["book_number"]
        drv_label = drive_folders[num]["name"] if num in drive_folders else f"{num}-{b['id']}-ar/en"
        h.append(
            f"<tr><td>{num}</td><td>{html.escape(b['titles']['ar'])}</td>"
            f"<td dir=\"ltr\" style=\"text-align:left\">{html.escape(b['titles']['en'])}</td>"
            f"<td dir=\"ltr\" style=\"text-align:left\"><code>{html.escape(drv_label)}</code></td></tr>"
        )
    h.append("</tbody></table>")

    h.append(f"<h2>ثالثًا: البطاقة التفصيلية لجميع الكتب (1–{total_ar}) — Detailed Bilingual Catalogue</h2>")
    for b in books:
        num = b["book_number"]
        bid = b["id"]
        ar_info = b.get("ar", {})
        en_info = b.get("en", {})
        drv_folder = drive_folders.get(num)
        ar_docx_v = drive_view_url(ar_info.get("docx", ""))
        ar_pdf_v = drive_view_url(ar_info.get("pdf_external", ""))
        en_docx_v = drive_view_url(en_info.get("docx", ""))
        en_pdf_v = drive_view_url(en_info.get("pdf_external", ""))
        ar_txt = ar_info.get("txt_direct", "")
        en_txt = en_info.get("txt_direct", "")
        ar_page = f"{BASE_URL}books/{bid}/ar/"
        en_page = f"{BASE_URL}books/{bid}/en/"

        h.append(f"<h3>الكتاب {num}: {html.escape(b['titles']['ar'])}</h3>")
        h.append(f'<p dir="ltr" style="text-align:left"><strong>Book {num} (EN):</strong> {html.escape(b["titles"]["en"])}</p>')
        h.append("<ul>")
        if drv_folder:
            h.append(
                f'<li><strong>مجلد Google Drive:</strong> <code dir="ltr">{html.escape(drv_folder["name"])}</code> — '
                f'<a href="{html.escape(drv_folder["url"])}">فتح المجلد في Drive</a></li>'
            )
        else:
            h.append(
                f'<li><strong>بادئة ملفات Google Drive:</strong> <code dir="ltr">{num}-{html.escape(bid)}-ar.* / en.*</code></li>'
            )
        h.append(f"<li><strong>الملخص (عربي):</strong> {html.escape(b['description']['ar'])}</li>")
        h.append(f"<li><strong>Summary (English):</strong> {html.escape(b['description']['en'])}</li>")
        h.append(f"<li><strong>الكلمات المفتاحية (عربي):</strong> {html.escape('، '.join(b['metadata'].get('topics_ar', [])))}</li>")
        h.append(f"<li><strong>Keywords (English):</strong> {html.escape(', '.join(b['metadata'].get('topics_en', [])))}</li>")
        h.append(
            f'<li><strong>ملفات Drive العربية:</strong> <a href="{html.escape(ar_docx_v)}">Word (DOCX)</a> | '
            f'<a href="{html.escape(ar_pdf_v)}">PDF</a> — '
            f'<strong>Drive English:</strong> <a href="{html.escape(en_docx_v)}">Word (DOCX)</a> | '
            f'<a href="{html.escape(en_pdf_v)}">PDF</a></li>'
        )
        h.append(
            f'<li><strong>الموقع والنص الكامل:</strong> <a href="{html.escape(ar_page)}">الصفحة العربية</a> | '
            f'<a href="{html.escape(ar_txt)}">النص العربي TXT</a> | '
            f'<a href="{html.escape(en_page)}">English Page</a> | '
            f'<a href="{html.escape(en_txt)}">English TXT</a></li>'
        )
        h.append("</ul>")

    h.append("</body></html>\n")
    html_text = "\n".join(h)

    # Write repo outputs
    (ROOT / "index_books.md").write_text(md_text, encoding="utf-8", newline="\n")
    (ROOT / "index_books.txt").write_text(txt_text, encoding="utf-8", newline="\n")

    # Write Drive upload staging files in scratch
    if SCRATCH_DIR.exists():
        base_name = "000_فهرس_مكتبة_ناصر_ابن_داوود_الشامل_Master_Index"
        (SCRATCH_DIR / f"{base_name}.md").write_text(md_text, encoding="utf-8", newline="\n")
        (SCRATCH_DIR / f"{base_name}.txt").write_text(txt_text, encoding="utf-8", newline="\n")
        (SCRATCH_DIR / f"{base_name}.html").write_text(html_text, encoding="utf-8", newline="\n")

    print(
        f"Generated Master Index for {len(books)} books ({total_ed} editions):\n"
        f"  index_books.md:  {len(md_text):,} chars ({(ROOT / 'index_books.md').stat().st_size:,} bytes)\n"
        f"  index_books.txt: {len(txt_text):,} chars ({(ROOT / 'index_books.txt').stat().st_size:,} bytes)\n"
        f"  Google Doc HTML: {len(html_text):,} chars"
    )


if __name__ == "__main__":
    build_outputs()
