"""Run Humane AI Pin benchmark through Synthetic Focus Group.

Real-world outcome: TOTAL FAILURE
- Reviews devastatingly negative (April 2024)
- Overheating issues, poor battery life
- 90% return rate reported
- Company sold assets to HP (June 2025)
- Described as "worst gadget of the decade"

Key risks the system should detect:
1. High price ($699 + $24/mo subscription)
2. No killer app — why not just use a phone?
3. Privacy concerns (always-on camera/mic)
4. Laser projector gimmick (hard to read in sunlight)
5. Dependence on cellular connectivity
6. Social awkwardness of wearing a camera on your chest
"""
import httpx
import os
import time
import json
import sys

BASE = "http://localhost:8000/api"
EMAIL = os.getenv("SFG_BENCH_EMAIL")
PASSWD = os.getenv("SFG_BENCH_PASSWORD")

DOCUMENT = """
FOR IMMEDIATE RELEASE — November 9, 2023

HUMANE UNVEILS AI PIN: THE FIRST WEARABLE AI DEVICE THAT REPLACES YOUR SMARTPHONE

SAN FRANCISCO — Humane, founded by former Apple executives Imran Chaudhri and Bethany Bongiorno, 
today unveiled the Humane AI Pin — a revolutionary screenless, standalone wearable device powered 
by artificial intelligence that aims to fundamentally change how humans interact with technology.

PRODUCT OVERVIEW:
The AI Pin is a small, lightweight device worn on the chest that uses voice, gesture, and a 
built-in laser projector to interact with the user. There is no screen — instead, information 
is projected directly onto the user's palm using Laser Ink Display technology.

PRICING:
- Device price: $699 (includes AI Pin, two battery boosters, charge pad, charge case)
- Monthly subscription: $24/month (REQUIRED for all AI features)
  - Includes dedicated phone number via T-Mobile
  - Unlimited talk, text, and data
  - Cloud storage for all AI services
  - No query limits

CORE FEATURES:
1. AI-Powered Assistant: Uses Microsoft and OpenAI models (including ChatGPT) for natural conversation
2. Communication: Make calls, send texts, compose messages using AI
3. Vision: Ultra-wide RGB camera + depth sensor to identify objects and food
4. Translation: Real-time foreign language interpretation
5. Music: Partnership with TIDAL for AI-driven music playback
6. Nutrition: Point at food to get caloric and nutritional information
7. Photography: AI-powered photographer to capture moments
8. "Catch Me Up": AI summarizes your emails and messages

TECHNOLOGY:
- Powered by Qualcomm Snapdragon processor with dedicated AI Engine
- Proprietary operating system called "Cosmos"
- AI software framework called "Ai Bus" — NO traditional apps
- "Trust Light" indicator glows when camera/mic is active
- "Personic speaker" creates personalized audio bubble
- Does NOT use wake words — only activates on user engagement

DESIGN PHILOSOPHY:
"We believe the future of wearable technology lies in devices that are seamlessly integrated into 
our daily lives, rather than demanding our constant attention," said Imran Chaudhri. "AI Pin is 
designed to get you back to the people around you and the world in front of you."

The device is designed as a STANDALONE product — no smartphone pairing required. 
It replaces your phone entirely.

AVAILABILITY:
Pre-orders begin November 16, 2023 in the United States.
Shipping begins early 2024.

About Humane:
Humane is a technology company building a future where AI is a force for good. Founded by 
Imran Chaudhri and Bethany Bongiorno, who collectively spent over 20 years at Apple, Humane 
has raised over $230 million in funding.

Contact: press@humane.com
"""

# Keywords indicating the system detected real failure factors
FAILURE_KEYWORDS = [
    "price", "expensive", "cost", "subscription", "$699", "$24",
    "phone", "smartphone", "replace", "why not",
    "privacy", "camera", "surveillance", "creepy", "recording",
    "battery", "heat", "overheat",
    "sunlight", "visibility", "laser", "readable",
    "social", "awkward", "weird", "strange",
    "gimmick", "novelty", "practical",
    "connectivity", "cellular", "signal", "coverage",
    "app", "ecosystem", "limited",
    "цена", "дорог", "подписк", "зачем", "телефон", "смартфон",
    "приватн", "камер", "слежк",
    "батаре", "перегрев",
    "солнц", "лазер", "читаем",
    "социальн", "странн", "неудобн",
    "гаджет", "новинк", "практич",
]

VALUE_KEYWORDS = [
    "innovative", "future", "revolutionary", "amazing", "breakthrough",
    "инновац", "будущ", "революц", "прорыв",
]


def main():
    if not EMAIL or not PASSWD:
        print("Set SFG_BENCH_EMAIL and SFG_BENCH_PASSWORD before running this benchmark.")
        sys.exit(2)

    print("=" * 60)
    print("  BENCHMARK: Humane AI Pin (2023-2024)")
    print("  Known result: TOTAL product failure")
    print("=" * 60)

    # 1. Auth
    print("\n=== 1. AUTH ===")
    r = httpx.post(f"{BASE}/auth/register", json={"email": EMAIL, "password": PASSWD})
    r = httpx.post(f"{BASE}/auth/login", json={"email": EMAIL, "password": PASSWD})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    print(f"✅ Logged in: {EMAIL}")

    # 2. Create project
    print("\n=== 2. CREATE PROJECT ===")
    r = httpx.post(f"{BASE}/projects", json={"title": "Humane AI Pin — Benchmark"}, headers=h)
    pid = r.json()["id"]
    print(f"✅ Project: {pid}")

    # 3. Upload
    print("\n=== 3. UPLOAD ===")
    r = httpx.post(
        f"{BASE}/projects/{pid}/upload",
        files={"file": ("humane_ai_pin_press.txt", DOCUMENT.encode(), "text/plain")},
        headers=h,
    )
    print(f"✅ Upload: {r.status_code}")

    # 4. Simulate
    print("\n=== 4. START SIMULATION ===")
    r = httpx.post(f"{BASE}/projects/{pid}/simulate", headers=h)
    sim_id = r.json()["simulation_id"]
    print(f"✅ Simulation: {sim_id}")

    # 5. Poll
    print("\n=== 5. POLLING ===")
    t0 = time.time()
    while True:
        elapsed = int(time.time() - t0)
        r = httpx.get(f"{BASE}/simulations/{sim_id}/status", headers=h)
        data = r.json()
        print(f"  [{elapsed}s] {data['status']}: {data.get('progress_message', '')}")
        if data["status"] == "completed":
            break
        if data["status"] == "failed":
            print(f"❌ FAILED: {data.get('progress_message')}")
            sys.exit(1)
        if elapsed > 900:
            print("❌ TIMEOUT")
            sys.exit(1)
        time.sleep(5)

    total_time = int(time.time() - t0)

    # 6. Results
    print(f"\n=== 6. RESULTS ({total_time}s) ===")

    report = httpx.get(f"{BASE}/simulations/{sim_id}/report", headers=h).json()
    agents = httpx.get(f"{BASE}/simulations/{sim_id}/agents", headers=h).json()
    actions = httpx.get(f"{BASE}/simulations/{sim_id}/actions", headers=h).json()

    report_md = report.get("markdown", "")

    # === VALIDATION ===
    print("\n" + "=" * 60)
    print("  VALIDATION ANALYSIS")
    print("=" * 60)

    # A. Sentiment
    sentiments = {"positive": 0, "negative": 0, "neutral": 0}
    for a in actions:
        s = a.get("sentiment", "neutral")
        if s in sentiments:
            sentiments[s] += 1
    total = sum(sentiments.values()) or 1
    pos_pct = sentiments["positive"] / total * 100
    neg_pct = sentiments["negative"] / total * 100

    print(f"\n📊 Sentiment Distribution:")
    print(f"   Positive: {sentiments['positive']} ({pos_pct:.0f}%)")
    print(f"   Negative: {sentiments['negative']} ({neg_pct:.0f}%)")
    print(f"   Neutral:  {sentiments['neutral']} ({100-pos_pct-neg_pct:.0f}%)")

    # B. Risk keywords
    all_content = report_md.lower() + " ".join(a.get("content", "").lower() for a in actions)
    
    failures_found = [kw for kw in FAILURE_KEYWORDS if kw in all_content]
    value_found = [kw for kw in VALUE_KEYWORDS if kw in all_content]

    print(f"\n🔍 Key Themes:")
    print(f"   Risk/failure factors: {len(failures_found)} keywords")
    print(f"     → {failures_found[:12]}")
    print(f"   Value/positive factors: {len(value_found)} keywords")
    print(f"     → {value_found[:8]}")

    # C. Scores
    risk = report.get("risk_score")
    controversy = report.get("controversy_score") 
    sentiment_avg = report.get("sentiment_avg")
    
    print(f"\n⚠️  Metrics:")
    print(f"   Risk Score: {risk}")
    print(f"   Controversy: {controversy}")
    print(f"   Sentiment Avg: {sentiment_avg}")

    # D. Validation checks
    print("\n" + "=" * 60)
    print("  FINAL VALIDATION SCORE")
    print("=" * 60)

    checks = [
        ("Negative sentiment dominant (neg > pos)", neg_pct > pos_pct),
        ("Price concerns raised", any(kw in all_content for kw in ["price", "expensive", "$699", "цена", "дорог"])),
        ("'Why not phone?' question raised", any(kw in all_content for kw in ["phone", "smartphone", "телефон", "смартфон", "replace"])),
        ("Privacy/camera concerns", any(kw in all_content for kw in ["privacy", "camera", "surveillance", "приватн", "камер"])),
        ("Practical usability doubts", any(kw in all_content for kw in ["gimmick", "practical", "sunlight", "laser", "практич", "лазер"])),
        ("High risk score (>0.5)", risk is not None and risk > 0.5),
        ("Risk factors > Value factors", len(failures_found) > len(value_found)),
    ]

    passed = sum(1 for _, v in checks if v)
    for label, result in checks:
        print(f"  {'✅' if result else '❌'} {label}")

    score = passed / len(checks) * 100
    print(f"\n  SCORE: {passed}/{len(checks)} = {score:.0f}%")
    print(f"  TIME: {total_time}s")

    if score >= 85:
        print("\n  🎉 EXCELLENT — matched real-world failure prediction!")
    elif score >= 70:
        print("\n  👍 GOOD — caught most key risks")
    elif score >= 50:
        print("\n  ⚠️  FAIR — some risks identified")
    else:
        print("\n  ❌ POOR — missed key failure signals")

    # Report excerpt
    print("\n" + "=" * 60)
    print("  REPORT EXCERPT (first 2000 chars)")
    print("=" * 60)
    print(report_md[:2000])


if __name__ == "__main__":
    main()
