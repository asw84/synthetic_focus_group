"""BLIND TEST: FOSSiBOT F116 Pro — launched March 17, 2026 on Kickstarter.

This is a TRUE blind test — the product is too new for LLM training data.
We feed the press release and let SFG predict consumer reaction.
We will compare with actual Kickstarter results later.
"""
import httpx
import os
import time
import sys

BASE = "http://localhost:8000/api"
EMAIL = os.getenv("SFG_BENCH_EMAIL")
PASSWD = os.getenv("SFG_BENCH_PASSWORD")

DOCUMENT = """
FOR IMMEDIATE RELEASE — March 17, 2026

FOSSiBOT F116 Pro: The World's First Mini Rugged 5G Smartphone with Built-In Action Camera

FOSSiBOT today launches the F116 Pro on Kickstarter — a compact, ultra-rugged smartphone 
designed for outdoor enthusiasts, adventurers, and extreme sports lovers who want a pocket-sized 
device that doubles as a professional action camera.

PRODUCT OVERVIEW:
The FOSSiBOT F116 Pro is the world's smallest rugged 5G smartphone with a built-in 48MP 
ultra-wide action camera (152.6° FOV) with Optical Image Stabilization. It measures just 
114.5 x 59.6 x 23mm and weighs 207g — small enough for true one-handed use while surviving 
drops, water submersion, and extreme conditions.

PRICING:
- Retail price: $499
- Early Backer price: $339
- Super Early Bird price: $279 (first 1,000 backers only)
- Shipping: April 25, 2026

KEY SPECIFICATIONS:
- Display: 4.05-inch IPS, 540x1168, 120Hz, 500 cd/m² brightness
- Processor: MediaTek Dimensity 7300 (4nm, 5G)
- RAM: 12GB LPDDR4X (expandable to 36GB virtual)
- Storage: 256GB UFS 2.2 (expandable to 1TB via microSD)
- Battery: 3,700 mAh with 33W fast charging + 10W reverse wired charging
- OS: Android 16 (stock)

CAMERA SYSTEM:
- Main Rear: 50MP SK Hynix Hi-5021Q (4K@30fps, QHD@60fps)
- Action Camera: 48MP Sony IMX586 ultra-wide (152.6° FOV) with OIS
- Front: 32MP GalaxyCore GC32E1
- Dedicated physical camera button for instant access
- Standard 1/4-inch screw mount (compatible with GoPro accessories, tripods, chest straps)

RUGGEDNESS:
- IP68 + IP69K water/dust resistance (submersible, high-pressure water jets)
- MIL-STD-810H military grade certification
- Drop resistance: up to 1.5 meters on concrete
- Operating temperature: -30°C to +55°C

CONNECTIVITY:
- 5G (dual SIM)
- Wi-Fi 6 (802.11ax)
- Bluetooth 5.4
- NFC
- Multi-system GPS (GPS, GLONASS, Galileo, BeiDou)
- Fingerprint sensor (side-mounted) + Face ID

DIFFERENCES FROM COMPETITORS:
Unlike regular rugged phones that are bulky and heavy (300g+), the F116 Pro is compact (207g) 
and pocket-friendly. Unlike GoPro or DJI action cameras, it's a FULL smartphone — no need to 
carry two devices. The 1/4-inch screw mount means instant compatibility with existing action 
camera accessories.

TARGET AUDIENCE:
- Mountain bikers, hikers, climbers
- Construction workers, outdoor professionals
- Extreme sports enthusiasts (skiing, surfing, motocross)
- Travelers and adventure photographers

About FOSSiBOT:
FOSSiBOT is a rugged device manufacturer known for affordable, durable smartphones. Previous 
models include the F102, F106 Pro, and DT1 series.

Campaign: kickstarter.com/fossibot-f116-pro
Contact: pr@fossibot.com
"""


def main():
    if not EMAIL or not PASSWD:
        print("Set SFG_BENCH_EMAIL and SFG_BENCH_PASSWORD before running this benchmark.")
        sys.exit(2)

    print("=" * 60)
    print("  🔬 BLIND TEST: FOSSiBOT F116 Pro")
    print("  Launched: March 17, 2026 (6 days ago)")
    print("  Real result: UNKNOWN (campaign ongoing)")
    print("=" * 60)

    # 1. Auth
    print("\n=== 1. AUTH ===")
    r = httpx.post(f"{BASE}/auth/register", json={"email": EMAIL, "password": PASSWD})
    r = httpx.post(f"{BASE}/auth/login", json={"email": EMAIL, "password": PASSWD})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    print(f"✅ {EMAIL}")

    # 2. Project
    print("\n=== 2. PROJECT ===")
    r = httpx.post(f"{BASE}/projects", json={"title": "FOSSiBOT F116 Pro — Blind Test"}, headers=h)
    pid = r.json()["id"]
    print(f"✅ {pid}")

    # 3. Upload
    print("\n=== 3. UPLOAD ===")
    r = httpx.post(
        f"{BASE}/projects/{pid}/upload",
        files={"file": ("fossibot_f116_pro.txt", DOCUMENT.encode(), "text/plain")},
        headers=h,
    )
    print(f"✅ {r.status_code}")

    # 4. Simulate
    print("\n=== 4. SIMULATE ===")
    r = httpx.post(f"{BASE}/projects/{pid}/simulate", headers=h)
    sim_id = r.json()["simulation_id"]
    print(f"✅ {sim_id}")

    # 5. Poll
    print("\n=== 5. POLLING ===")
    t0 = time.time()
    while True:
        elapsed = int(time.time() - t0)
        r = httpx.get(f"{BASE}/simulations/{sim_id}/status", headers=h)
        d = r.json()
        print(f"  [{elapsed}s] {d['status']}: {d.get('progress_message', '')}")
        if d["status"] == "completed":
            break
        if d["status"] == "failed":
            print(f"❌ FAILED")
            sys.exit(1)
        if elapsed > 900:
            sys.exit(1)
        time.sleep(5)

    total = int(time.time() - t0)

    # 6. Results
    print(f"\n=== 6. RESULTS ({total}s) ===")
    
    report = httpx.get(f"{BASE}/simulations/{sim_id}/report", headers=h).json()
    agents = httpx.get(f"{BASE}/simulations/{sim_id}/agents", headers=h).json()
    actions = httpx.get(f"{BASE}/simulations/{sim_id}/actions", headers=h).json()
    
    report_md = report.get("markdown", "")

    # Sentiment
    sentiments = {"positive": 0, "negative": 0, "neutral": 0}
    for a in actions:
        s = a.get("sentiment", "neutral")
        if s in sentiments:
            sentiments[s] += 1
    total_a = sum(sentiments.values()) or 1

    print(f"\n📊 Sentiment:")
    for k, v in sentiments.items():
        print(f"   {k}: {v} ({v/total_a*100:.0f}%)")

    print(f"\n📈 Scores:")
    print(f"   Risk:        {report.get('risk_score')}")
    print(f"   Sentiment:   {report.get('sentiment_avg')}")
    print(f"   Virality:    {report.get('virality_score')}")
    print(f"   Controversy: {report.get('controversy_score')}")

    # Key themes
    all_text = report_md.lower() + " ".join(a.get("content", "").lower() for a in actions)
    
    themes = {
        "💰 Price/Value": ["price", "expensive", "cheap", "value", "worth", "$499", "$279", "$339", "цена", "дорог", "дёшев", "стоит"],
        "📷 Camera quality": ["camera", "gopro", "action cam", "photo", "video", "4k", "камер", "фото", "видео"],
        "📱 Screen size": ["small screen", "4 inch", "tiny", "display", "экран", "маленьк", "дисплей"],
        "🔋 Battery": ["battery", "3700", "charge", "батаре", "зарядк", "аккумулятор"],
        "💪 Ruggedness": ["rugged", "drop", "water", "dust", "military", "защищ", "удар", "вод", "пыл"],
        "🎯 Niche appeal": ["niche", "outdoor", "adventure", "hiker", "biker", "нишев", "туризм", "поход"],
        "📏 Size advantage": ["compact", "small", "pocket", "one-hand", "компакт", "маленьк", "карман"],
        "🤔 Who needs it?": ["need", "useful", "practical", "why", "нужен", "полезн", "зачем"],
    }
    
    print(f"\n🔍 Theme Analysis:")
    for label, keywords in themes.items():
        found = [kw for kw in keywords if kw in all_text]
        coverage = "🟢" if len(found) >= 3 else "🟡" if len(found) >= 1 else "⚪"
        print(f"   {coverage} {label}: {len(found)} hits → {found[:5]}")

    # Stances
    print(f"\n👥 Agent Stances:")
    for a in agents:
        stance = a.get("initial_stance", "?")
        name = a.get("name", "?")
        role = a.get("role", "?")
        print(f"   [{stance:8s}] {name} — {role}")

    # Prediction
    risk = report.get("risk_score", 0) or 0
    sentiment = report.get("sentiment_avg", 0) or 0
    
    print(f"\n{'='*60}")
    print(f"  🔮 SFG PREDICTION")
    print(f"{'='*60}")
    
    if risk < 0.3 and sentiment > 0.2:
        verdict = "🟢 POSITIVE — product likely to succeed"
    elif risk < 0.5 and sentiment > 0:
        verdict = "🟡 CAUTIOUSLY POSITIVE — potential with concerns"
    elif risk < 0.5 and sentiment <= 0:
        verdict = "🟠 MIXED — significant consumer hesitation"
    elif risk >= 0.5:
        verdict = "🔴 HIGH RISK — significant barriers to adoption"
    else:
        verdict = "⚪ UNCLEAR"
    
    print(f"\n  {verdict}")
    print(f"  Risk Score: {risk}")
    print(f"  Sentiment:  {sentiment}")
    print(f"\n  → Compare with actual Kickstarter results in April 2026!")

    # Report excerpt
    print(f"\n{'='*60}")
    print(f"  REPORT (first 3000 chars)")
    print(f"{'='*60}")
    print(report_md[:3000])


if __name__ == "__main__":
    main()
