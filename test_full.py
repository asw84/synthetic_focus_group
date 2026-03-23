"""Full E2E test: register → login → create project → upload → simulate → poll → report."""
import httpx
import time

BASE = "http://localhost:8000/api"

# 1. Register + Login
print("=== 1. REGISTER + LOGIN ===")
httpx.post(f"{BASE}/auth/register", json={"email": "test@sfg.dev", "password": "test1234"})
r = httpx.post(f"{BASE}/auth/login", json={"email": "test@sfg.dev", "password": "test1234"})
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
print(f"✅ Token: {token[:40]}...")

# 2. Me
r = httpx.get(f"{BASE}/auth/me", headers=headers)
me = r.json()
print(f"✅ User: {me['email']}")

# 3. Create project
print("\n=== 3. CREATE PROJECT ===")
r = httpx.post(f"{BASE}/projects", json={"title": "AR Glasses Focus Group"}, headers=headers)
project = r.json()
print(f"✅ Project: {project['id']} - {project['title']}")

# 4. Upload document
print("\n=== 4. UPLOAD DOCUMENT ===")
doc_text = """
Компания "TechVision" запускает новый продукт — умные очки с функцией дополненной реальности 
для строительных бригад.

Основные характеристики:
- Отображение чертежей и инструкций прямо на линзах
- Распознавание объектов и измерение расстояний
- Голосовое управление для работы без рук
- Аккумулятор на 8 часов работы
- Защита IP67 (пыль и влага)
- Цена: 89 000 руб. за комплект

Целевая аудитория: прорабы, инженеры, архитекторы на строительных объектах.
Конкуренты: Microsoft HoloLens (от 350 000 руб.), RealWear Navigator 500 (от 250 000 руб.).

Вопрос для обсуждения: Готов ли российский строительный рынок к внедрению AR-очков? 
Какова реальная ценность продукта для бригад?
""".strip()

r = httpx.post(
    f"{BASE}/projects/{project['id']}/upload",
    headers=headers,
    files={"file": ("test_doc.txt", doc_text.encode("utf-8"), "text/plain")},
)
print(f"✅ Upload status: {r.status_code}")
if r.status_code != 200:
    print(f"❌ Error: {r.text}")
else:
    data = r.json()
    print(f"✅ Document uploaded, has_document: {data.get('has_document')}")

# 5. Start simulation (small: 10 agents, 3 rounds)
print("\n=== 5. START SIMULATION ===")
r = httpx.post(
    f"{BASE}/projects/{project['id']}/simulate",
    headers=headers,
)
if r.status_code != 200:
    print(f"❌ Error: {r.status_code} {r.text}")
    exit(1)
sim = r.json()
sim_id = sim["simulation_id"]
print(f"✅ Simulation started: {sim_id}")

# 6. Poll status
print("\n=== 6. POLLING STATUS ===")
for i in range(120):
    time.sleep(5)
    r = httpx.get(f"{BASE}/simulations/{sim_id}/status", headers=headers)
    status = r.json()
    print(f"  [{i*5}s] Status: {status['status']}")
    
    if status["status"] in ("completed", "failed"):
        break

# 7. Results
if status["status"] == "completed":
    print("\n=== 7. REPORT ===")
    r = httpx.get(f"{BASE}/simulations/{sim_id}/report", headers=headers)
    report = r.json()
    print(report.get("markdown", "No report"))
    
    print("\n=== STATS ===")
    print(f"Rounds: {status.get('total_rounds')}")
    print(f"Tokens: {status.get('token_usage')}")
    print(f"Cost: ${status.get('cost_usd', 0):.4f}")
    print(f"Early stopped: {status.get('early_stopped')}")
    
    # Agents
    r = httpx.get(f"{BASE}/simulations/{sim_id}/agents", headers=headers)
    agents = r.json()
    print(f"\n=== AGENTS ({len(agents)}) ===")
    for a in agents[:5]:
        print(f"  - {a['name']} ({a['role']}) | LLM: {a.get('is_llm_driven')}")
else:
    print(f"\n❌ Simulation failed: {status}")
