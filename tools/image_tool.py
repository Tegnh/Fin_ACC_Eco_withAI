import base64
from pathlib import Path
from PIL import Image
import io


SUPPORTED = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def prepare_image(file_path: str, max_size: int = 1024) -> dict:
    """
    يضغط الصورة ويحوّلها لـ base64
    يرجع dict جاهز لـ Ollama multimodal
    """
    try:
        path = Path(file_path)
        if path.suffix.lower() not in SUPPORTED:
            return {"error": f"صيغة غير مدعومة. المدعوم: {SUPPORTED}"}

        img = Image.open(file_path)

        # ضغط إذا كانت كبيرة
        if max(img.size) > max_size:
            img.thumbnail((max_size, max_size), Image.LANCZOS)

        # تحويل لـ RGB إذا لزم (PNG شفاف → JPEG)
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=85)
        img_bytes = buffer.getvalue()

        return {
            "base64": base64.b64encode(img_bytes).decode("utf-8"),
            "size": f"{img.size[0]}x{img.size[1]}",
            "file": path.name,
        }

    except Exception as e:
        return {"error": f"❌ خطأ في معالجة الصورة: {e}"}


def image_to_ollama_message(file_path: str, prompt: str) -> list:
    """
    يبني رسالة Ollama جاهزة مع الصورة
    الاستخدام:
        messages = image_to_ollama_message("chart.png", "حلّل هذا الرسم البياني")
        response = ollama.chat(model="gemma4:e2b", messages=messages)
    """
    result = prepare_image(file_path)
    if "error" in result:
        return [{"role": "user", "content": result["error"]}]

    return [{
        "role": "user",
        "content": prompt,
        "images": [result["base64"]],
    }]