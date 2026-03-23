"""Compare persona generation: plain vs data-enriched.

Run: docker exec synthetic_focus_group-backend-1 python /app/test_personas.py
"""
import asyncio
import json
from app.llm import call_cheap
from app.services.personas import _build_audience_context

MOCK_ENTITIES = {
    "product": "Мобильное приложение для заказа еды из ресторанов",
    "category": "FoodTech",
    "key_features": ["быстрая доставка", "программа лояльности", "подписка Premium"],
}

MOCK_EXCERPT = """
FoodRocket — мобильное приложение для заказа еды из ресторанов с доставкой за 30 минут.
Подписка Premium за 299₽/мес даёт бесплатную доставку и кешбэк 10%.
Работает в 15 городах России. Средний чек 850₽.
"""

PROMPT_TMPL = """Based on this document analysis, generate {count} diverse synthetic people who would react to this content.

DOCUMENT ANALYSIS:
{entities}

ORIGINAL TEXT:
{excerpt}

{audience_context}

Requirements:
- Create a DIVERSE spectrum: supporters, neutrals, skeptics
- {silent_count} of them should be "observers" (is_llm_driven: false)
- Each person must feel REAL

Return a JSON array:
[
  {{
    "name": "Full name",
    "age": 35,
    "role": "Role",
    "personality": "2-3 traits",
    "background": "1-2 sentences",
    "communication_style": "style",
    "initial_stance": "positive / negative / neutral",
    "decision_model": "how they decide",
    "is_llm_driven": true
  }}
]
Return ONLY valid JSON array."""


async def gen(label, audience_context, count=5):
    print(f"\n{'=' * 70}")
    print(f"  {label}")
    print(f"{'=' * 70}")

    prompt = PROMPT_TMPL.format(
        count=count,
        entities=json.dumps(MOCK_ENTITIES, ensure_ascii=False),
        excerpt=MOCK_EXCERPT,
        audience_context=audience_context,
        silent_count=1,
    )

    try:
        response, tokens = await call_cheap(
            prompt=prompt,
            system="You are a sociologist. Create realistic diverse personas. Respond with valid JSON only.",
            temperature=0.9,
        )
        print(f"\n  Tokens: {tokens}")
        print(f"  Raw response (first 500 chars):\n  {response[:500]}")

        # Parse
        cleaned = response.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            cleaned = "\n".join(lines[1:-1])

        profiles = json.loads(cleaned)
        if isinstance(profiles, dict):
            profiles = [profiles]

        print(f"\n  ✅ Parsed {len(profiles)} personas:")
        for p in profiles:
            print(f"    [{p.get('initial_stance', '?'):8s}] {p.get('name', '?')} — {p.get('role', '?')}, {p.get('age', '?')} лет")
            print(f"              BG: {p.get('background', '')[:100]}")
            print(f"              Style: {p.get('communication_style', '')}, Decision: {p.get('decision_model', '')[:60]}")

        return profiles

    except Exception as e:
        print(f"\n  ❌ Error: {e}")
        return []


async def main():
    # Test 1: Plain
    profiles1 = await gen(
        "TEST 1: БЕЗ данных (baseline)",
        "AUDIENCE: General diverse population.",
    )

    # Test 2: Enriched Moscow
    audience_moscow = {
        "region": "Москва",
        "age_min": 25,
        "age_max": 35,
        "income_level": "high",
        "language": "ru",
    }
    ctx = _build_audience_context(audience_moscow)
    profiles2 = await gen(
        "TEST 2: Москва, 25-35, высокий доход (обогащённые данные)",
        ctx,
    )

    # Compare
    print(f"\n{'=' * 70}")
    print("  СРАВНЕНИЕ")
    print(f"{'=' * 70}")

    def stats(profiles, label):
        if not profiles:
            print(f"  {label}: нет данных")
            return
        ages = [p.get("age", 0) for p in profiles if isinstance(p.get("age"), (int, float))]
        roles = [p.get("role", "?") for p in profiles]
        stances = [p.get("initial_stance", "?") for p in profiles]
        print(f"\n  {label}:")
        print(f"    Возраст: {min(ages)}-{max(ages)} (средний: {sum(ages)/len(ages):.0f})")
        print(f"    Роли: {', '.join(roles)}")
        print(f"    Стансы: {', '.join(stances)}")

    stats(profiles1, "PLAIN")
    stats(profiles2, "ENRICHED (Москва)")


if __name__ == "__main__":
    asyncio.run(main())
