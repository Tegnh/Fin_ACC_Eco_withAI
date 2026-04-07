import pandas as pd
from pathlib import Path


def analyze_excel(file_path: str) -> str:
    try:
        xl = pd.ExcelFile(file_path)
        output = []
        for sheet in xl.sheet_names:
            df = pd.read_excel(file_path, sheet_name=sheet)
            df = df.dropna(how="all").fillna("")
            output.append(f"## ورقة العمل: {sheet}")
            output.append(f"- الصفوف: {len(df)} | الأعمدة: {len(df.columns)}")
            output.append(df.head(20).to_markdown(index=False))
            numeric = df.select_dtypes(include="number")
            if not numeric.empty:
                output.append(numeric.describe().round(2).to_markdown())
        return "\n\n".join(output)
    except Exception as e:
        return f"❌ خطأ في قراءة Excel: {e}"