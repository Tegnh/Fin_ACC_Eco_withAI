import ollama
import json
from pathlib import Path
from tools.excel_tool import analyze_excel
from tools.pdf_tool import read_pdf
from tools.word_tool import read_word
from tools.image_tool import image_to_ollama_message

# ─── تعريف الأدوات للنموذج ───────────────────
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "analyze_excel",
            "description": "تحليل ملف Excel وقراءة بياناته وإحصائياته",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "مسار ملف Excel"}
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_pdf",
            "description": "استخراج النص من ملف PDF",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "مسار ملف PDF"},
                    "max_pages": {"type": "integer", "description": "عدد الصفحات (افتراضي 20)"},
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_word",
            "description": "قراءة محتوى ملف Word",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "مسار ملف Word"}
                },
                "required": ["file_path"],
            },
        },
    },
]

# ─── تنفيذ الأداة ─────────────────────────────
def execute_tool(name: str, args: dict) -> str:
    if name == "analyze_excel":
        return analyze_excel(**args)
    elif name == "read_pdf":
        return read_pdf(**args)
    elif name == "read_word":
        return read_word(**args)
    return f"أداة غير معروفة: {name}"


# ─── Agent الرئيسي ────────────────────────────
def run_agent(
    messages: list,
    model: str = "gemma3:1b",
    temperature: float = 0.7,
    image_path: str = None,
) -> str:
    """
    يشغّل الـ agent مع دعم الأدوات والصور
    - messages: تاريخ المحادثة
    - image_path: مسار الصورة إذا رفع المستخدم صورة
    """

    # ─── حالة الصورة: مسار مباشر بدون tools ───
    if image_path:
        last_prompt = messages[-1]["content"] if messages else "حلّل هذه الصورة"
        img_messages = image_to_ollama_message(image_path, last_prompt)
        if img_messages[0]["content"].startswith("❌"):
            return img_messages[0]["content"]
        response = ollama.chat(model=model, messages=img_messages)
        return response.message.content

    # ─── الحالة العادية مع أدوات ───────────────
    response = ollama.chat(
        model=model,
        messages=messages,
        tools=TOOLS,
        options={"temperature": temperature},
    )

    # النموذج طلب أداة
    if response.message.tool_calls:
        tool_results = []

        for tool_call in response.message.tool_calls:
            name = tool_call.function.name
            args = tool_call.function.arguments
            if isinstance(args, str):
                args = json.loads(args)

            result = execute_tool(name, args)
            tool_results.append(f"**نتيجة {name}:**\n{result}")

        # أرسل النتائج للنموذج ليصيغ الرد النهائي
        updated_messages = messages + [
            {"role": "tool", "content": "\n\n".join(tool_results)}
        ]
        final = ollama.chat(
            model=model,
            messages=updated_messages,
            options={"temperature": temperature},
        )
        return final.message.content

    return response.message.content