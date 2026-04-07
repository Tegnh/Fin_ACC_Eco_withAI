from docx import Document
from pathlib import Path


def read_word(file_path: str) -> str:
    """يستخرج النص والجداول من ملف Word"""
    try:
        doc = Document(file_path)
        output = [f"## ملف Word: {Path(file_path).name}\n"]

        # الفقرات
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        if paragraphs:
            output.append("### النص:")
            output.extend(paragraphs)

        # الجداول
        if doc.tables:
            output.append(f"\n### الجداول ({len(doc.tables)}):")
            for i, table in enumerate(doc.tables, 1):
                output.append(f"\n**جدول {i}:**")
                for row in table.rows:
                    cells = [c.text.strip() for c in row.cells]
                    output.append(" | ".join(cells))

        return "\n\n".join(output)

    except Exception as e:
        return f"❌ خطأ في قراءة Word: {e}"