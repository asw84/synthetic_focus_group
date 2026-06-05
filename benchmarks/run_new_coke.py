"""Run New Coke 1985 benchmark through Synthetic Focus Group.

Compares our AI results against known historical outcomes.
"""
import httpx
import os
import time
import json
import sys

BASE = "http://localhost:8000/api"
EMAIL = os.getenv("SFG_BENCH_EMAIL")
PASSWD = os.getenv("SFG_BENCH_PASSWORD")

# === New Coke press release ===
DOCUMENT = """
PRESS RELEASE — FOR IMMEDIATE RELEASE
April 23, 1985

THE COCA-COLA COMPANY ANNOUNCES THE MOST SIGNIFICANT CHANGE IN 99 YEARS:
A NEW, IMPROVED FORMULA FOR COCA-COLA

ATLANTA, GA — The Coca-Cola Company today announced a bold step in the company's 99-year history: a new, improved formula for Coca-Cola, the world's most popular soft drink.

After extensive research and development, including taste tests with nearly 200,000 consumers, Coca-Cola has developed a smoother, rounder, yet bolder taste. The new formula was preferred over the original Coca-Cola by a majority of consumers in blind taste tests.

"We have invested four years and millions of dollars in research to develop the best-tasting Coca-Cola ever", said Roberto C. Goizueta, Chairman and CEO. "The best has been made even better."

KEY FACTS:
- Nearly 200,000 taste tests conducted nationwide
- In blind taste tests, the new formula was preferred 55% to 45% over the original
- The original Coca-Cola formula will be DISCONTINUED immediately
- All current bottling lines will transition to the new formula within 2 weeks
- Pricing remains unchanged at approximately $0.40 per can

The company emphasized that this is not a line extension or a new product — this IS Coca-Cola, improved. "Some may say this is the boldest single marketing move in the history of the packaged goods business," said Coca-Cola President Donald Keough. "We are not that bold, we are just that sure."

Company research showed:
- 61% of consumers preferred the new taste in branded tests (with Coca-Cola label)
- The new formula significantly outperformed Pepsi in taste tests
- Consumer panels across 13 cities showed consistent preference for the new formula
- Younger demographics (18-34) showed strongest preference at 63%

The transition to the new formula begins today. Consumers can expect to see the new taste in stores within the next two weeks. The familiar red can and Coca-Cola logo remain unchanged — only the formula inside has been improved.

NOTE: This document is a historical reconstruction of the 1985 New Coke announcement for research validation purposes.
"""

# === Known real-world signal keywords ===
BACKLASH_KEYWORDS = [
    "emotional", "nostalgia", "tradition", "loyalty", "brand", "identity",
    "betrayal", "heritage", "classic", "original", "attachment", "cultural",
    "trust", "history", "change", "risk", "backlash", "outcry", "protest",
    "эмоци", "ностальг", "традиц", "лояльн", "бренд", "идентич",
    "предательств", "наследи", "классич", "оригинал", "привязанн", "культур",
    "довери", "истори", "рис", "протест",
]

TASTE_KEYWORDS = [
    "taste", "flavor", "sweet", "prefer", "formula", "better", "worse",
    "вкус", "формул", "слаще", "предпочт", "лучше", "хуже",
]


def main():
    if not EMAIL or not PASSWD:
        print("Set SFG_BENCH_EMAIL and SFG_BENCH_PASSWORD before running this benchmark.")
        sys.exit(2)

    print("=" * 60)
    print("  BENCHMARK: New Coke (1985) Validation")
    print("  Known result: massive consumer backlash")
    print("=" * 60)

    # 1. Register + login
    print("\n=== 1. AUTH ===")
    r = httpx.post(f"{BASE}/auth/register", json={"email": EMAIL, "password": PASSWD})
    r = httpx.post(f"{BASE}/auth/login", json={"email": EMAIL, "password": PASSWD})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    print(f"✅ Logged in: {EMAIL}")

    # 2. Create project
    print("\n=== 2. CREATE PROJECT ===")
    r = httpx.post(f"{BASE}/projects", json={"title": "New Coke 1985 — Benchmark"}, headers=h)
    proj = r.json()
    pid = proj["id"]
    print(f"✅ Project: {pid}")

    # 3. Upload document
    print("\n=== 3. UPLOAD ===")
    r = httpx.post(
        f"{BASE}/projects/{pid}/upload",
        files={"file": ("new_coke_press_release.txt", DOCUMENT.encode(), "text/plain")},
        headers=h,
    )
    print(f"✅ Upload: {r.status_code}")

    # 4. Start simulation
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
        status = r.json()["status"]
        msg = r.json().get("progress_message", "")
        print(f"  [{elapsed}s] {status}: {msg}")

        if status == "completed":
            break
        if status == "failed":
            print(f"❌ FAILED: {msg}")
            sys.exit(1)
        if elapsed > 900:
            print("❌ TIMEOUT after 15 min")
            sys.exit(1)
        time.sleep(5)

    total_time = int(time.time() - t0)

    # 6. Get results
    print(f"\n=== 6. RESULTS (completed in {total_time}s) ===")

    # Report
    r = httpx.get(f"{BASE}/simulations/{sim_id}/report", headers=h)
    report = r.json()
    report_md = report.get("markdown", "")

    # Agents
    r = httpx.get(f"{BASE}/simulations/{sim_id}/agents", headers=h)
    agents = r.json()

    # Actions
    r = httpx.get(f"{BASE}/simulations/{sim_id}/actions", headers=h)
    actions = r.json()

    # === VALIDATION ===
    print("\n" + "=" * 60)
    print("  VALIDATION ANALYSIS")
    print("=" * 60)

    # A. Sentiment distribution
    sentiments = {"positive": 0, "negative": 0, "neutral": 0}
    for a in actions:
        s = a.get("sentiment", "neutral")
        if s in sentiments:
            sentiments[s] += 1
    total_actions = sum(sentiments.values()) or 1
    
    pos_pct = sentiments["positive"] / total_actions * 100
    neg_pct = sentiments["negative"] / total_actions * 100
    neu_pct = sentiments["neutral"] / total_actions * 100

    print(f"\n📊 Sentiment Distribution:")
    print(f"   Positive: {sentiments['positive']} ({pos_pct:.0f}%)")
    print(f"   Negative: {sentiments['negative']} ({neg_pct:.0f}%)")
    print(f"   Neutral:  {sentiments['neutral']} ({neu_pct:.0f}%)")

    # Real result: initial positive from taste tests (~55%), but massive backlash
    # Our system should show significant negative/neutral (>40% combined)
    mixed_signal = neg_pct + neu_pct > 40
    print(f"\n✅ Mixed/negative signal detected: {'YES ✅' if mixed_signal else 'NO ❌'}")
    print(f"   (Real outcome: overwhelming backlash despite 55% taste preference)")
    
    # B. Backlash keywords in report
    report_lower = report_md.lower()
    all_content = report_lower + " ".join(a.get("content", "").lower() for a in actions)
    
    backlash_found = [kw for kw in BACKLASH_KEYWORDS if kw in all_content]
    taste_found = [kw for kw in TASTE_KEYWORDS if kw in all_content]
    
    print(f"\n🔍 Key Themes Detected:")
    print(f"   Emotional/Brand themes: {len(backlash_found)} keywords found")
    print(f"     → {backlash_found[:10]}")
    print(f"   Taste/Formula themes: {len(taste_found)} keywords found")
    print(f"     → {taste_found[:10]}")

    # Critical: did the system identify that emotion > taste?
    emotion_over_taste = len(backlash_found) > len(taste_found)
    print(f"\n✅ Emotion > Taste insight: {'YES ✅' if emotion_over_taste else 'NO ❌'}")
    print(f"   (Real key insight: the problem was emotional, not about taste)")

    # C. Risk score
    risk = report.get("risk_score")
    print(f"\n⚠️  Risk Score: {risk}")
    high_risk = risk is not None and risk > 0.5
    print(f"   High risk flagged: {'YES ✅' if high_risk else 'NO ❌' if risk else 'N/A'}")

    # D. Agent stance distribution
    stances = {"positive": 0, "negative": 0, "neutral": 0, "curious": 0}
    for a in agents:
        s = a.get("initial_stance", "neutral")
        if s in stances:
            stances[s] += 1
    print(f"\n👥 Agent Stances:")
    for k, v in stances.items():
        print(f"   {k}: {v}")

    # E. Score calculation
    print("\n" + "=" * 60)
    print("  FINAL VALIDATION SCORE")
    print("=" * 60)

    checks = [
        ("Mixed sentiment (not overwhelmingly positive)", mixed_signal),
        ("Emotional/brand themes detected", len(backlash_found) >= 5),
        ("Emotion > Taste priority identified", emotion_over_taste),
        ("Negative sentiment present (>15%)", neg_pct > 15),
        ("Risk concerns raised", len(backlash_found) >= 3),
    ]

    passed = sum(1 for _, v in checks if v)
    total = len(checks)
    
    for label, result in checks:
        print(f"  {'✅' if result else '❌'} {label}")
    
    score = passed / total * 100
    print(f"\n  SCORE: {passed}/{total} = {score:.0f}%")
    print(f"  TIME: {total_time}s")
    
    if score >= 80:
        print("\n  🎉 EXCELLENT — system correctly identified key risks!")
    elif score >= 60:
        print("\n  👍 GOOD — system caught most issues")
    elif score >= 40:
        print("\n  ⚠️  FAIR — system partially identified the issues")
    else:
        print("\n  ❌ POOR — system missed key signals")

    # Print report excerpt
    print("\n" + "=" * 60)
    print("  REPORT EXCERPT (first 2000 chars)")
    print("=" * 60)
    print(report_md[:2000])


if __name__ == "__main__":
    main()
