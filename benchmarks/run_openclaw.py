"""TEST: OpenClaw — хайповый open-source AI agent framework.

OpenClaw — один из самых быстрорастущих open-source проектов 2025-2026.
"""
import httpx
import os
import time
import sys

BASE = "http://localhost:8000/api"
EMAIL = os.getenv("SFG_BENCH_EMAIL")
PASSWD = os.getenv("SFG_BENCH_PASSWORD")

DOCUMENT = """
ОБЗОР ПРОДУКТА — OpenClaw: автономный AI-ассистент с открытым кодом

OpenClaw — один из самых быстрорастущих open-source проектов в истории GitHub. 
Это фреймворк для создания автономного AI-ассистента, который запускается локально 
на вашем компьютере и работает через привычные мессенджеры: WhatsApp, Telegram, 
Slack, Discord, Signal и даже iMessage.

ЧТО ТАКОЕ OPENCLAW:
OpenClaw — это "операционная система для AI-агентов". В отличие от ChatGPT или других 
чат-ботов, OpenClaw не просто отвечает на вопросы — он ДЕЙСТВУЕТ: выполняет команды, 
управляет файлами, открывает браузер, отправляет письма, управляет календарём и 
взаимодействует с любыми API.

КЛЮЧЕВЫЕ ОСОБЕННОСТИ:
1. Open Source (MIT License) — полностью бесплатно
2. Self-hosted — работает на ВАШЕМ компьютере, данные остаются у вас
3. Model Agnostic — работает с любой LLM (Claude, GPT, Gemini, Ollama, LM Studio)
4. Мессенджер-интерфейс — управление через WhatsApp, Telegram, Slack
5. Автономность — может выполнять задачи без постоянного контроля
6. Skills-система — расширяемая архитектура навыков
7. Multi-agent — поддержка нескольких агентов (Claws) с изоляцией
8. Heartbeat — просыпается по расписанию для проактивных задач

АРХИТЕКТУРА:
- Gateway (Node.js) — ядро системы: управление сессиями, моделями, инструментами
- Channels — подключение к мессенджерам
- Tools — инструменты (shell, browser, files, calendar, email)
- Memory — память хранится локально в Markdown/YAML
- Skills — портативный формат навыков (SKILL.md)

ЧТО МОЖЕТ OPENCLAW:
- Выполнять shell-команды на вашем сервере
- Автоматизировать рутинные задачи
- Управлять веб-браузером (парсинг, формы, скрапинг)
- Читать и писать файлы
- Отправлять email и управлять календарём
- Мониторить файловую систему и логи
- Делегировать задачи sub-агентам
- Запускать код и тесты

ЭКОСИСТЕМА:
- ClawSwarm — мультиагентная оркестрация (команды агентов)
- NanoClaw / TinyClaw — лёгкие версии для IoT и edge
- NemoClaw (с NVIDIA) — enterprise-версия с усиленной безопасностью
- ClawBench — бенчмарк для тестирования агентов
- Более 1000 community skills на GitHub

СТАТИСТИКА:
- 75,000+ звёзд на GitHub (январь 2026)
- 5,000+ форков
- 300+ контрибьюторов
- Топ-3 самых быстрорастущих репозиториев 2025 года
- Партнёрства: NVIDIA, DigitalOcean, Anthropic

СПОРНЫЕ МОМЕНТЫ:
- Безопасность: агент имеет полный доступ к вашей системе (shell, файлы)
- "Автономный AI с доступом к shell" пугает экспертов по безопасности
- Зависимость от платных LLM API (Claude, GPT) — "бесплатное" ПО, но API стоит денег
- Сложная настройка для нетехнических пользователей
- Вопрос ответственности: кто виноват, если агент натворит дел?
- Несколько ребрендингов (Clawdbot → Moltbot → OpenClaw) вызывают вопросы
- Потенциальное использование для спама, скрапинга, автоматизации атак
- Проблема "приватности" — данные идут через API облачных LLM

КОНКУРЕНТЫ:
- AutoGPT — pioneер, но потерял импульс
- CrewAI — Python-фреймворк для мультиагентов
- LangGraph — от LangChain, для сложных workflow
- Devin (Cognition) — AI-разработчик, $500/мес
- Мэнни (от Google) — enterprise AI agent

ЦЕЛЕВАЯ АУДИТОРИЯ:
- Разработчики и DevOps инженеры
- Техноэнтузиасты и early adopters
- Компании, ищущие автоматизацию
- AI-стартапы, которым нужен фреймворк

ПОЗИЦИОНИРОВАНИЕ:
"Linux для AI-агентов" — открытый, расширяемый, community-driven стандарт 
для автономных AI-ассистентов.

GitHub: github.com/openclaw
Сайт: openclaw.ai
"""


def main():
    if not EMAIL or not PASSWD:
        print("Set SFG_BENCH_EMAIL and SFG_BENCH_PASSWORD before running this benchmark.")
        sys.exit(2)

    print("=" * 60)
    print("  🦞 TEST: OpenClaw — AI Agent Framework")
    print("  75K+ stars, хайповый и спорный")
    print("=" * 60)

    r = httpx.post(f"{BASE}/auth/register", json={"email": EMAIL, "password": PASSWD})
    r = httpx.post(f"{BASE}/auth/login", json={"email": EMAIL, "password": PASSWD})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    print("✅ Auth OK")

    r = httpx.post(f"{BASE}/projects", json={"title": "OpenClaw — AI Agent Framework"}, headers=h)
    pid = r.json()["id"]
    print(f"✅ Project: {pid}")

    r = httpx.post(
        f"{BASE}/projects/{pid}/upload",
        files={"file": ("openclaw_overview.txt", DOCUMENT.encode(), "text/plain")},
        headers=h,
    )
    print(f"✅ Upload: {r.status_code}")

    r = httpx.post(f"{BASE}/projects/{pid}/simulate", headers=h)
    sim_id = r.json()["simulation_id"]
    print(f"✅ Sim: {sim_id}")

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
            print("❌ FAILED"); sys.exit(1)
        if elapsed > 900:
            sys.exit(1)
        time.sleep(5)

    total = int(time.time() - t0)
    print(f"\n{'='*60}")
    print(f"  🦞 RESULTS ({total}s)")
    print(f"{'='*60}")

    report = httpx.get(f"{BASE}/simulations/{sim_id}/report", headers=h).json()
    actions = httpx.get(f"{BASE}/simulations/{sim_id}/actions", headers=h).json()
    agents = httpx.get(f"{BASE}/simulations/{sim_id}/agents", headers=h).json()
    report_md = report.get("markdown", "")

    sentiments = {"positive": 0, "negative": 0, "neutral": 0}
    for a in actions:
        s = a.get("sentiment", "neutral")
        if s in sentiments: sentiments[s] += 1
    total_a = sum(sentiments.values()) or 1

    print(f"\n📊 Sentiment:")
    for k, v in sentiments.items():
        pct = v / total_a * 100
        bar = "█" * int(pct / 2)
        label = {"positive": "👍 За", "negative": "👎 Против", "neutral": "🤷 Нейтрал"}[k]
        print(f"   {label:12s}: {v:3d} ({pct:4.0f}%) {bar}")

    print(f"\n📈 Scores:")
    for key in ["risk_score", "sentiment_avg", "virality_score", "controversy_score"]:
        print(f"   {key:20s}: {report.get(key)}")

    print(f"\n👥 Agents:")
    for a in agents:
        print(f"   [{a.get('initial_stance','?'):8s}] {a.get('name','?')} — {a.get('role','?')}")

    print(f"\n{'='*60}")
    print(f"  REPORT (first 3000 chars)")
    print(f"{'='*60}")
    print(report_md[:3000])


if __name__ == "__main__":
    main()
