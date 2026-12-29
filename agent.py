# agent.py — قدم سوم: مغز (Groq) + دست‌ها (ابزارها) + حلقه
# فقط با پایتون استاندارد نوشته شده؛ نصب پکیج اضافه لازم نیست.

import json
import os
import sys
import urllib.error
import urllib.request

# ابزارها را از فایل کنارش می‌خوانیم
from tools import TOOLS, run_tool

# آدرس سرویس و مدل‌ها
BASE_URL = "https://api.groq.com/openai/v1"
# اول مدل اول امتحان می‌شود؛ اگر جواب نداد، مدل دوم
MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]

# حداکثر چند بار در یک سوال می‌تواند از ابزار استفاده کند
MAX_STEPS = 5

# به مدل می‌گوییم کیست و چه زبانی حرف بزند
SYSTEM_PROMPT = (
    "تو یک دستیار ساده و مهربان به زبان فارسی هستی. "
    "اگر برای جواب دادن به ابزار نیاز داری، از ابزارها استفاده کن. "
    "جواب‌ها را کوتاه و ساده بنویس."
)


def call_model(messages: list, api_key: str) -> dict:
    """لیست پیام‌ها را به مدل می‌فرستد و پیام جواب مدل را برمی‌گرداند."""
    # بدنه درخواست: پیام‌ها + معرفی ابزارها
    body = {
        "messages": messages,
        "tools": TOOLS,
        "temperature": 0.7,
    }

    last_error = None
    for model in MODELS:
        try:
            body["model"] = model
            # درخواست به سرویس Groq
            request = urllib.request.Request(
                f"{BASE_URL}/chat/completions",
                data=json.dumps(body).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=60) as response:
                data = json.loads(response.read().decode("utf-8"))
            # جواب مدل داخل این مسیر است
            return data["choices"][0]["message"]
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as error:
            # این مدل جواب نداد؛ سراغ مدل بعدی می‌رویم
            last_error = error

    raise SystemExit(f"خطا: اتصال به مدل برقرار نشد. ({last_error})")


def run_agent(message: str, api_key: str) -> str:
    """حلقه اصلی: سوال را به مدل می‌دهد و تا رسیدن جواب نهایی، ابزارها را اجرا می‌کند."""
    # تاریخچه گفتگو؛ اول دستور سیستم و بعد پیام کاربر
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message},
    ]

    for _ in range(MAX_STEPS):
        # ۱) پیام‌ها را به مدل می‌فرستیم
        reply = call_model(messages, api_key)

        # اگر مدل ابزار نخواست، جواب نهایی است
        tool_calls = reply.get("tool_calls")
        if not tool_calls:
            return reply.get("content") or ""

        # ۲) جواب مدل را به تاریخچه اضافه می‌کنیم
        messages.append(reply)

        # ۳) هر ابزاری که مدل خواسته را اجرا می‌کنیم
        for call in tool_calls:
            name = call["function"]["name"]
            raw_args = call["function"].get("arguments") or "{}"
            print(f"[ابزار: {name}]")
            try:
                arguments = json.loads(raw_args)
            except json.JSONDecodeError:
                arguments = {}  # ورودی خراب بود؛ ابزار خودش خطا می‌دهد

            result = run_tool(name, arguments)

            # ۴) نتیجه ابزار را به مدل برمی‌گردانیم
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": result,
                }
            )

    # اگر بعد از چند بار هنوز جواب نهایی نیامده بود
    return "خطا: مدل در چند مرحله جواب نهایی نداد."


def main():
    # کلید را از متغیر محیطی می‌خوانیم؛ هیچ کلیدی در کد نیست
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise SystemExit("خطا: متغیر محیطی GROQ_API_KEY تنظیم نشده است.")
    # کلید واقعی فقط حروف و عدد انگلیسی دارد
    if not api_key.isascii():
        raise SystemExit(
            "خطا: کلید API درست نیست. جای «کلید_خودتان» را با کلید واقعی Groq بگذارید."
        )

    # پیام را از خط فرمان می‌گیریم؛ اگر نبود، از ورودی می‌خوانیم
    if len(sys.argv) > 1:
        message = " ".join(sys.argv[1:])
    else:
        message = input("پیام خود را بنویسید: ")

    if not message.strip():
        raise SystemExit("خطا: پیام خالی است.")

    print("در حال فکر کردن...")
    answer = run_agent(message, api_key)
    print("\nجواب مدل:\n" + answer)


# برنامه از اینجا شروع می‌شود
if __name__ == "__main__":
    main()
