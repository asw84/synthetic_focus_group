"""META-TEST: Synthetic Focus Group оценивает саму себя.

The most meta benchmark possible — our own product reviewed by our own system.
"""
import httpx
import os
import time
import sys

BASE = "http://localhost:8000/api"
EMAIL = os.getenv("SFG_BENCH_EMAIL")
PASSWD = os.getenv("SFG_BENCH_PASSWORD")

DOCUMENT = """
АНОНС ПРОДУКТА — Synthetic Focus Group (SFG)

Команда из России представляет SFG — AI-платформу для проведения синтетических фокус-групп.
Вместо дорогих и долгих исследований с реальными людьми, SFG создаёт виртуальную группу 
из 30 AI-персон, которые обсуждают ваш продукт, идею или документ.

ЧТО ТАКОЕ SFG:
SFG — это веб-приложение, которое принимает ваш документ (пресс-релиз, описание продукта, 
бизнес-план), создаёт 30 разнообразных AI-персон (журналисты, домохозяйки, инженеры, 
скептики, энтузиасты), и запускает между ними дискуссию в нескольких раундах.

КАК ЭТО РАБОТАЕТ:
1. Загрузите документ (текст, PDF)
2. AI анализирует контекст и извлекает ключевые сущности
3. Генерируется 30 персон с разными характерами и позициями
4. Персоны обсуждают документ в 3 раунда (как настоящая фокус-группа)
5. Система анализирует результаты и генерирует отчёт

ЧТО ПОЛУЧАЕТ КЛИЕНТ:
- Risk Score (оценка рисков от 0 до 1)
- Sentiment анализ (распределение позитивных/негативных/нейтральных мнений)
- Virality Score (потенциал вирусности)
- Controversy Score (уровень противоречий)
- Детальный отчёт с цитатами участников
- Ключевые находки и рекомендации

ЦЕНА И СКОРОСТЬ:
- Стоимость одной симуляции: ~$0.10 (десять центов!)
- Время: 2-5 минут от загрузки до отчёта
- Для сравнения: реальная фокус-группа стоит 50,000-300,000 руб. и занимает 2-4 недели

ТЕХНИЧЕСКИЙ СТЕК:
- Backend: FastAPI + Celery + Redis + PostgreSQL
- AI: MiniMax M2.5 через LiteLLM (дешёвая, но качественная модель)
- Архитектура: мультиагентная система на базе ClawSwarm
- Деплой: Docker Compose
- Frontend: SPA (HTML/CSS/JS)

ТЕКУЩИЕ РЕЗУЛЬТАТЫ БЕНЧМАРКОВ:
- New Coke (1985): 100% точность — правильно определила риски, которые Coca-Cola пропустила
- Humane AI Pin: 86% точность — определила все ключевые причины провала
- Bitchat (Jack Dorsey): корректно выявила проблему network effect и крипто-уязвимостей
- Средняя точность по тестам: ~93%

ЦЕЛЕВАЯ АУДИТОРИЯ:
- Стартапы на pre-launch стадии
- Маркетологи и продакт-менеджеры
- Инди-разработчики и контент-мейкеры
- Малый и средний бизнес без бюджета на исследования

ОГРАНИЧЕНИЯ (мы честно о них говорим):
- AI знает историю многих продуктов — "слепой тест" работает только для новых
- Система может быть пессимистичной (склонна завышать risk score)
- Нет настройки аудитории (пока одинаковые персоны для всех)
- Это MVP — дизайн пока базовый
- Агенты иногда рассуждают слишком аналитически, а не как обычные потребители
- Нет мобильной версии

КОНКУРЕНТЫ:
- Synthetic Users (syntheticusers.com) — $499/месяц, enterprise
- UserTesting — от $49/респондент, реальные люди
- Традиционные исследовательские агентства — от $5,000 за группу
- DeepSona — AI-персоны, enterprise pricing
- Poll The People — AI surveys, от $50

УНИКАЛЬНОСТЬ:
- Самая низкая цена на рынке ($0.10 за симуляцию)
- Open source подход
- Русскоязычный интерфейс и отчёты
- Быстрый результат (минуты, не недели)
- Честность о limitations

Контакт: team@sfg.dev
"""


def main():
    if not EMAIL or not PASSWD:
        print("Set SFG_BENCH_EMAIL and SFG_BENCH_PASSWORD before running this benchmark.")
        sys.exit(2)

    print("=" * 60)
    print("  🪞 META-TEST: SFG оценивает сама себя")
    print("  Момент истины — что скажут AI-агенты о нашем продукте?")
    print("=" * 60)

    # Auth
    r = httpx.post(f"{BASE}/auth/register", json={"email": EMAIL, "password": PASSWD})
    r = httpx.post(f"{BASE}/auth/login", json={"email": EMAIL, "password": PASSWD})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    print("✅ Auth OK")

    # Project
    r = httpx.post(f"{BASE}/projects", json={"title": "META: SFG оценивает SFG"}, headers=h)
    pid = r.json()["id"]
    print(f"✅ Project: {pid}")

    # Upload
    r = httpx.post(
        f"{BASE}/projects/{pid}/upload",
        files={"file": ("sfg_product_description.txt", DOCUMENT.encode(), "text/plain")},
        headers=h,
    )
    print(f"✅ Upload: {r.status_code}")

    # Simulate
    r = httpx.post(f"{BASE}/projects/{pid}/simulate", headers=h)
    sim_id = r.json()["simulation_id"]
    print(f"✅ Sim: {sim_id}")

    # Poll
    print("\n⏳ Ждём вердикт...")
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
    print(f"  🪞 ВЕРДИКТ ({total}s)")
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

    print(f"\n📊 Как AI-агенты оценили NAS:")
    for k, v in sentiments.items():
        pct = v / total_a * 100
        bar = "█" * int(pct / 2)
        label = {"positive": "👍 За", "negative": "👎 Против", "neutral": "🤷 Нейтрал"}[k]
        print(f"   {label:12s}: {v:3d} ({pct:4.0f}%) {bar}")

    print(f"\n📈 Метрики:")
    for key in ["risk_score", "sentiment_avg", "virality_score", "controversy_score"]:
        val = report.get(key)
        emoji = {"risk_score": "⚠️", "sentiment_avg": "💬", "virality_score": "🔥", "controversy_score": "⚡"}[key]
        print(f"   {emoji} {key:20s}: {val}")

    # Verdict
    risk = report.get("risk_score", 0) or 0
    sentiment = report.get("sentiment_avg", 0) or 0

    print(f"\n{'='*60}")
    if sentiment > 0.2:
        print("  🎉 AI-АГЕНТЫ ОДОБРЯЮТ! Наш продукт им нравится!")
    elif sentiment > 0:
        print("  🟡 ОСТОРОЖНЫЙ ОПТИМИЗМ — видят потенциал, но есть вопросы")
    elif sentiment > -0.2:
        print("  🟠 СМЕШАННЫЕ ЧУВСТВА — интересно, но сырое")
    else:
        print("  💀 НАС ОБОС$АЛИ — AI-агенты не верят в наш продукт")
    print(f"{'='*60}")

    # Agents
    print(f"\n👥 Кто что думает:")
    for a in agents:
        print(f"   [{a.get('initial_stance', '?'):8s}] {a.get('name', '?')} — {a.get('role', '?')}")

    # Full report
    print(f"\n{'='*60}")
    print(f"  ПОЛНЫЙ ОТЧЁТ")
    print(f"{'='*60}")
    print(report_md[:4000])


if __name__ == "__main__":
    main()
