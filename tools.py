# tools.py — قدم دوم: دست‌های ایجنت (ابزارها)
# فقط با پایتون استاندارد نوشته شده؛ نصب پکیج اضافه لازم نیست.
# این ابزارها هنوز به مدل وصل نیستند. در قدم سوم (حلقه) وصل می‌شوند.

import ast
import operator
import os
from datetime import datetime, timedelta, timezone

# مسیر فایل یادداشت‌ها، کنار همین فایل
NOTES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notes.txt")

# ساعت ایران: سه ساعت و نیم جلوتر از ساعت جهانی
IRAN_TIME = timezone(timedelta(hours=3, minutes=30))

# عملگرهای مجاز برای ماشین‌حساب
OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}


# ---------- خود ابزارها ----------

def current_datetime() -> str:
    """تاریخ و ساعت الان را به وقت ایران برمی‌گرداند."""
    now = datetime.now(IRAN_TIME)
    return now.strftime("%Y-%m-%d %H:%M")


def _calc_node(node):
    """یک تکه از عبارت ریاضی را حساب می‌کند؛ فقط عدد و عملگر ساده مجاز است."""
    if isinstance(node, ast.Expression):
        return _calc_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left = _calc_node(node.left)
        right = _calc_node(node.right)
        # جلوی توان خیلی بزرگ را می‌گیریم تا برنامه کند نشود
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("توان خیلی بزرگ است")
        return OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_calc_node(node.operand))
    raise ValueError("فقط عبارت ریاضی ساده مجاز است")


def calculator(expression: str) -> str:
    """عبارت ریاضی مثل 2 * (3 + 4) را حساب می‌کند و جواب را متنی برمی‌گرداند."""
    try:
        tree = ast.parse(expression, mode="eval")
        result = _calc_node(tree)
        return str(result)
    except Exception:
        return "خطا: عبارت ریاضی درست نبود."


def save_note(text: str) -> str:
    """یک یادداشت را با تاریخ و ساعت به فایل یادداشت‌ها اضافه می‌کند."""
    with open(NOTES_FILE, "a", encoding="utf-8") as file:
        file.write(f"[{current_datetime()}] {text}\n")
    return "یادداشت ذخیره شد."


def read_notes() -> str:
    """همه یادداشت‌های ذخیره‌شده را برمی‌گرداند."""
    if not os.path.exists(NOTES_FILE):
        return "هنوز یادداشتی ذخیره نشده است."
    with open(NOTES_FILE, encoding="utf-8") as file:
        content = file.read().strip()
    return content if content else "هنوز یادداشتی ذخیره نشده است."


# ---------- معرفی ابزارها به مدل ----------
# این قالب استاندارد است که مدل با آن می‌فهمد چه ابزاری دارد و چه ورودی می‌خواهد.
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "current_datetime",
            "description": "تاریخ و ساعت الان را به وقت ایران برمی‌گرداند.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "عبارت ریاضی ساده را حساب می‌کند. مثال: 12 * (5 + 3)",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "عبارت ریاضی"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_note",
            "description": "یک یادداشت را با تاریخ و ساعت ذخیره می‌کند.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "متن یادداشت"}
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_notes",
            "description": "همه یادداشت‌های ذخیره‌شده را نشان می‌دهد.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]

# نام ابزار -> خود تابع. برای قدم سوم که مدل ابزار را صدا می‌زند
HANDLERS = {
    "current_datetime": current_datetime,
    "calculator": calculator,
    "save_note": save_note,
    "read_notes": read_notes,
}


def run_tool(name: str, arguments: dict) -> str:
    """ابزار را با نامش صدا می‌زند و ورودی‌ها را به آن می‌دهد."""
    if name not in HANDLERS:
        return f"خطا: ابزاری به اسم {name} وجود ندارد."
    try:
        return HANDLERS[name](**arguments)
    except Exception as error:
        return f"خطا در اجرای ابزار: {error}"


# برای تست ابزارها، جدا از agent.py:  python my_agent/tools.py
if __name__ == "__main__":
    print("تاریخ و ساعت:", run_tool("current_datetime", {}))
    print("ماشین‌حساب:", run_tool("calculator", {"expression": "12 * (5 + 3)"}))
    print("ماشین‌حساب بد:", run_tool("calculator", {"expression": "__import__('os')"}))
    print("ذخیره یادداشت:", run_tool("save_note", {"text": "اولین یادداشت من"}))
    print("خواندن یادداشت‌ها:\n" + run_tool("read_notes", {}))
