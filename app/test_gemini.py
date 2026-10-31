"""
Gemini models ka speed test. Project root (documind/) mein rakho aur chalao:
    python test_gemini.py
Ye tumhari .env ki GEMINI_API_KEY se available models dhoondhta hai aur har ek par ek chhota sawal bhejke time naapta hai.
"""
import os
import time

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

if not os.getenv("GEMINI_API_KEY"):
    raise SystemExit("GEMINI_API_KEY .env mein nahi mili.")

client = OpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    timeout=30.0,
    max_retries=0,
)

print("Available models dhoondh raha hoon...")
try:
    names = [m.id.replace("models/", "") for m in client.models.list()]
except Exception as error:
    raise SystemExit("Model list nahi mili: " + type(error).__name__ + " - " + str(error)[:200])

configured = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
candidates = [configured] + [n for n in names if "flash" in n and n != configured]
candidates = [n for n in candidates if "image" not in n and "tts" not in n and "live" not in n][:8]

print("Test kar raha hoon:", ", ".join(candidates), "\n")
results = []
for name in candidates:
    started = time.time()
    try:
        response = client.chat.completions.create(
            model=name,
            messages=[{"role": "user", "content": "Reply with one word: ok"}],
            temperature=0,
        )
        seconds = time.time() - started
        reply = (response.choices[0].message.content or "").strip()[:20]
        print("OK    %-36s %5.1fs  -> %s" % (name, seconds, reply))
        results.append((seconds, name))
    except Exception as error:
        seconds = time.time() - started
        print("FAIL  %-36s %5.1fs  %s: %s" % (name, seconds, type(error).__name__, str(error)[:80]))

results.sort()
if results:
    print("\n.env mein ye daalo (sabse tez pehla, baaki fallback):")
    print("GEMINI_MODEL=" + results[0][1])
    if len(results) > 1:
        print("GEMINI_FALLBACK_MODELS=" + ",".join(name for _, name in results[1:3]))
else:
    print("\nKoi model nahi chala. API key ya internet check karo.")