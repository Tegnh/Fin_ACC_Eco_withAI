from pypdf import PdfReader
from pathlib import Path


def read_pdf(file_path: str, max_pages: int = 5) -> str:
    """يستخرج النص من PDF مع احترام حد الصفحات"""
    try:
        reader = PdfReader(file_path)
        total = len(reader.pages)
        pages = reader.pages[:max_pages]

        output = [f"## ملف PDF: {Path(file_path).name}"]
        output.append(f"- إجمالي الصفحات: {total} | تمت قراءة: {min(total, max_pages)}\n")

        for i, page in enumerate(pages, 1):
            text = page.extract_text() or ""
            if text.strip():
                output.append(f"### صفحة {i}:")
                output.append(text.strip())

        if total > max_pages:
            output.append(f"\n⚠️ تم اقتطاع {total - max_pages} صفحة متبقية.")

        return "\n\n".join(output)

    except Exception as e:
        return f"❌ خطأ في قراءة PDF: {e}"