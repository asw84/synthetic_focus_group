"""BLIND TEST: Bitchat by Jack Dorsey — Bluetooth mesh messenger.

Context: Russian audience discussing potential Telegram blocking.
This test uses RUSSIAN context which makes it more relevant and unique.
"""
import httpx
import os
import time
import sys

BASE = "http://localhost:8000/api"
EMAIL = os.getenv("SFG_BENCH_EMAIL")
PASSWD = os.getenv("SFG_BENCH_PASSWORD")

DOCUMENT = """
АНОНС ПРОДУКТА — Bitchat от Джека Дорси

Джек Дорси (сооснователь Twitter, CEO Block Inc.) запустил экспериментальный мессенджер 
Bitchat, который работает БЕЗ ИНТЕРНЕТА через Bluetooth mesh-сеть.

ЧТО ТАКОЕ BITCHAT:
Bitchat — это приложение для обмена сообщениями, которое использует Bluetooth Low Energy (BLE) 
для создания mesh-сети между устройствами. Каждый телефон становится одновременно клиентом и 
передатчиком — сообщения передаются от устройства к устройству, пока не достигнут адресата.

КЛЮЧЕВЫЕ ОСОБЕННОСТИ:
1. Работает БЕЗ интернета — не нужен Wi-Fi, не нужна мобильная связь
2. Полная децентрализация — нет серверов, нет аккаунтов, нет регистрации
3. Не требуется email или номер телефона для входа
4. Сквозное шифрование (end-to-end encryption)
5. Эфемерные сообщения — хранятся только в памяти устройства
6. «Panic Mode» — моментальное удаление всех данных
7. Каждому пользователю присваивается случайный Peer ID
8. Open source (исходный код открыт)

КАК ЭТО РАБОТАЕТ:
- Радиус прямого Bluetooth-сигнала: ~100 метров
- Но через mesh (цепочку устройств) дальность неограничена
- Чем больше пользователей в округе — тем стабильнее сеть
- Нет единой точки отказа — невозможно "выключить" одним рубильником

ТЕКУЩИЙ СТАТУС:
- iOS: доступна бета через TestFlight (лимит 10,000 пользователей — заполнен)
- Android: доступна через GitHub
- Дорси назвал это "проектом выходного дня"
- Нет монетизации, нет рекламы
- Инженер из Block отметил возможные криптографические уязвимости

КОНТЕКСТ ДЛЯ РОССИЙСКИХ ПОЛЬЗОВАТЕЛЕЙ:
В связи с обсуждением возможной блокировки Telegram в России, Bitchat рассматривается 
как потенциальная альтернатива для общения в условиях ограниченного доступа к интернету.
Напомним, что в 2018 году попытка блокировки Telegram в РФ привела к массовым сбоям 
других сервисов и в итоге была признана неэффективной.

Приложение может быть полезно:
- При блокировке мессенджеров и интернета
- На протестных акциях
- В зонах стихийных бедствий
- На фестивалях и массовых мероприятиях без связи
- Для конфиденциального общения
- В метро и подземных локациях без сети

ОГРАНИЧЕНИЯ:
- Работает только с текстом (без фото, видео, голосовых)
- Нет групповых чатов (пока)
- Радиус без mesh — всего ~100 метров
- Нужна "критическая масса" пользователей для работы mesh
- Нет гарантии доставки сообщений
- Возможные проблемы с безопасностью (бета-версия)
- Батарея: Bluetooth mesh потребляет дополнительную энергию

МНЕНИЯ ЭКСПЕРТОВ:
Каспрерский: "Интересная технология, но не готова для серьёзного использования"
Инженер Block: "Есть криптографические пробелы, возможна подделка ID"
Техноблогеры: "Революция или игрушка? Зависит от масштаба adoption"
"""


def main():
    if not EMAIL or not PASSWD:
        print("Set SFG_BENCH_EMAIL and SFG_BENCH_PASSWORD before running this benchmark.")
        sys.exit(2)

    print("=" * 60)
    print("  🔬 BLIND TEST: Bitchat (Jack Dorsey)")
    print("  Контекст: российская аудитория + угроза блокировки Telegram")
    print("=" * 60)

    # Auth
    r = httpx.post(f"{BASE}/auth/register", json={"email": EMAIL, "password": PASSWD})
    r = httpx.post(f"{BASE}/auth/login", json={"email": EMAIL, "password": PASSWD})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    print("✅ Auth OK")

    # Project
    r = httpx.post(f"{BASE}/projects", json={"title": "Bitchat — Bluetooth Mesh Messenger"}, headers=h)
    pid = r.json()["id"]
    print(f"✅ Project: {pid}")

    # Upload
    r = httpx.post(
        f"{BASE}/projects/{pid}/upload",
        files={"file": ("bitchat_announcement.txt", DOCUMENT.encode(), "text/plain")},
        headers=h,
    )
    print(f"✅ Upload: {r.status_code}")

    # Simulate
    r = httpx.post(f"{BASE}/projects/{pid}/simulate", headers=h)
    sim_id = r.json()["simulation_id"]
    print(f"✅ Sim: {sim_id}")

    # Poll
    print("\n⏳ Polling...")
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

    # Results
    print(f"\n{'='*60}")
    print(f"  RESULTS ({total}s)")
    print(f"{'='*60}")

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
        pct = v / total_a * 100
        bar = "█" * int(pct / 2)
        print(f"   {k:10s}: {v:3d} ({pct:4.0f}%) {bar}")

    print(f"\n📈 Scores:")
    for key in ["risk_score", "sentiment_avg", "virality_score", "controversy_score"]:
        val = report.get(key)
        print(f"   {key:20s}: {val}")

    # Theme analysis
    all_text = report_md.lower() + " ".join(a.get("content", "").lower() for a in actions)

    themes = {
        "🔒 Безопасность/крипто": ["security", "encrypt", "vulnerability", "безопасн", "шифров", "уязвим", "криптограф"],
        "📡 Bluetooth ограничения": ["bluetooth", "100 meter", "range", "radius", "блютуз", "радиус", "дальность", "метр"],
        "👥 Критическая масса": ["critical mass", "adoption", "users", "enough people", "масс", "пользовател", "adoption"],
        "📱 Telegram замена": ["telegram", "messenger", "whatsapp", "блокировк", "телеграм", "замен", "альтернатив"],
        "⚡ Батарея/энергия": ["battery", "drain", "energy", "power", "батаре", "энерг", "заряд"],
        "🕵️ Приватность/протест": ["privacy", "protest", "surveillance", "censorship", "приватн", "протест", "цензур", "слежк"],
        "🔧 Бета/сырой": ["beta", "raw", "bug", "not ready", "бета", "сыр", "баг", "готов"],
        "🌟 Инновация/революция": ["innovative", "revolution", "future", "breakthrough", "инновац", "революц", "будущ", "прорыв"],
    }

    print(f"\n🔍 Theme Analysis:")
    for label, keywords in themes.items():
        found = [kw for kw in keywords if kw in all_text]
        icon = "🟢" if len(found) >= 3 else "🟡" if found else "⚪"
        print(f"   {icon} {label}: {len(found)} → {found[:5]}")

    # Agent details
    print(f"\n👥 Agents:")
    for a in agents:
        print(f"   [{a.get('initial_stance', '?'):8s}] {a.get('name', '?')} — {a.get('role', '?')}")

    # Prediction
    risk = report.get("risk_score", 0) or 0
    sentiment = report.get("sentiment_avg", 0) or 0
    virality = report.get("virality_score", 0) or 0

    print(f"\n{'='*60}")
    print(f"  🔮 SFG PREDICTION for Bitchat in Russia")
    print(f"{'='*60}")

    if sentiment > 0.3 and virality > 0.5:
        verdict = "🟢 ВЫСОКИЙ ИНТЕРЕС — продукт вызывает ажиотаж"
    elif sentiment > 0 and risk < 0.5:
        verdict = "🟡 ОСТОРОЖНЫЙ ОПТИМИЗМ — интересно, но есть сомнения"
    elif sentiment > -0.2 and risk > 0.4:
        verdict = "🟠 СМЕШАННЫЕ РЕАКЦИИ — хайп + скепсис"
    else:
        verdict = "🔴 СКЕПСИС ПРЕОБЛАДАЕТ"

    print(f"\n  {verdict}")
    print(f"  Risk: {risk} | Sentiment: {sentiment} | Virality: {virality}")

    # Report
    print(f"\n{'='*60}")
    print(f"  REPORT (first 3000 chars)")
    print(f"{'='*60}")
    print(report_md[:3000])


if __name__ == "__main__":
    main()
