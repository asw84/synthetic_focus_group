"""Persona Factory — generate diverse agent profiles from document context.

Optimized: generates personas in parallel batches for speed.
"""

import asyncio
import json
from app.llm import call_cheap

PERSONA_PROMPT = """На основе анализа документа создай {count} разнообразных синтетических персон, которые будут реагировать на этот контент.

АНАЛИЗ ДОКУМЕНТА:
{entities_json}

ОРИГИНАЛЬНЫЙ ТЕКСТ (первые 1500 символов):
{document_excerpt}

{audience_context}

Требования:
- Создай РАЗНООБРАЗНЫЙ спектр: сторонники, нейтральные, скептики, эксперты, обычные люди
- Используй роли: {roles_hint}
- {silent_count} из них должны быть "наблюдателями" (читают, но редко комментируют)
- Каждый человек должен ощущаться РЕАЛЬНЫМ с конкретным бэкграундом и характером
- Включи "decision_model" — как они обрабатывают информацию перед реакцией
- Давай РУССКИЕ имена и фамилии (Иванова Мария, Петров Сергей и т.д.)
- Указывай возраст и город проживания в background

Верни JSON-массив объектов:
[
  {{
    "name": "Имя Фамилия",
    "age": 35,
    "role": "Журналист / Аналитик / Студент / Предприниматель / Домохозяйка и т.д.",
    "personality": "2-3 ключевых качества (напр., скептичный, дотошный, импульсивный)",
    "background": "1-2 предложения о жизни и экспертизе. Город, опыт работы.",
    "communication_style": "Как общается (ирония, формализм, эмоциональность и т.д.)",
    "initial_stance": "positive / negative / neutral / curious",
    "decision_model": "Как формирует мнение (напр., 'сначала изучает, потом решает' или 'по ощущениям')",
    "is_llm_driven": true
  }}
]

Для наблюдателей установи is_llm_driven в false и добавь заметку в personality: "тихий наблюдатель, редко комментирует".

Верни ТОЛЬКО валидный JSON-массив, без markdown, без объяснений."""


# Pool of roles split into 3 batches for diversity (Russian)
ROLE_BATCHES = [
    "Журналист, Бизнес-аналитик, Студент, Менеджер, Стартапер, HR-директор, Родитель, Инвестор, Преподаватель, Пенсионер",
    "Инженер, Маркетолог, Активист, Врач, IT-специалист, Юрист, Предприниматель малого бизнеса, Фрилансер, Дизайнер, Учёный",
    "Блогер, Госслужащий, Студент, Менеджер по продажам, Фермер, Бухгалтер, Рабочий, Таксист, Предприниматель, Консультант",
]

# Russian names for fallback
FALLBACK_NAMES = [
    "Ковалёва Анна", "Петров Дмитрий", "Смирнова Елена", "Козлов Андрей",
    "Новикова Ольга", "Морозов Сергей", "Волкова Мария", "Соколов Алексей",
    "Лебедева Ирина", "Попов Николай", "Фёдорова Татьяна", "Орлов Михаил",
    "Виноградова Светлана", "Захаров Павел", "Кузнецова Наталья", "Егоров Виктор",
    "Макарова Юлия", "Белов Артём", "Данилова Полина", "Тимофеев Илья",
    "Степанова Ксения", "Романов Владимир", "Григорьева Алиса", "Никитин Максим",
    "Медведева Екатерина", "Калинин Роман", "Семёнова Дарья", "Воронов Антон",
    "Павлова Анастасия", "Комаров Денис",
]

FALLBACK_ROLES = [
    ("Журналист", "скептичная, дотошная", "negative", "Москва"),
    ("Бизнес-аналитик", "аналитичный, сдержанный", "neutral", "Санкт-Петербург"),
    ("Студент", "любопытный, открытый", "curious", "Казань"),
    ("Менеджер", "прагматичная, результат-ориентированная", "neutral", "Екатеринбург"),
    ("Активист", "страстный, убеждённый", "negative", "Новосибирск"),
    ("Пенсионер", "опытный, рассудительная", "neutral", "Нижний Новгород"),
    ("Маркетолог", "креативная, открытая новому", "positive", "Москва"),
    ("Инженер", "логичный, системный", "neutral", "Самара"),
]


def _build_audience_context(audience_config: dict | None) -> str:
    """Build audience targeting prompt section from config, enriched with real demographic data."""
    if not audience_config:
        return "АУДИТОРИЯ: Разнообразное население России."
    
    # Import real demographic data
    from app.services.demographic_data import get_demographic_context
    
    # Get rich context from real data
    demographic_context = get_demographic_context(audience_config)
    
    # Add custom user context if provided
    custom = audience_config.get("custom_context")
    if custom:
        demographic_context += f"\n\n🎯 ДОПОЛНИТЕЛЬНЫЙ КОНТЕКСТ: {custom}"
    
    return demographic_context


async def generate_personas(
    entities_json: dict,
    document_text: str,
    count: int = 30,
    silent_ratio: float = 0.3,
    audience_config: dict | None = None,
) -> tuple[list[dict], int]:
    """Generate diverse agent profiles in parallel batches.
    
    Splits generation into parallel chunks for 3x speedup.
    Returns (list_of_profiles, tokens_used).
    """
    silent_count = int(count * silent_ratio)
    excerpt = document_text[:1500]
    audience_context = _build_audience_context(audience_config)

    # Split into batches (e.g., 30 → 3 batches of 10)
    batch_count = min(3, max(1, count // 5))
    batch_size = count // batch_count
    remainder = count % batch_count
    
    # Determine silent distribution per batch
    silent_per_batch = silent_count // batch_count
    silent_remainder = silent_count % batch_count

    tasks = []
    for i in range(batch_count):
        this_batch = batch_size + (1 if i < remainder else 0)
        this_silent = silent_per_batch + (1 if i < silent_remainder else 0)
        roles_hint = ROLE_BATCHES[i % len(ROLE_BATCHES)]
        
        tasks.append(_generate_batch(
            entities_json=entities_json,
            excerpt=excerpt,
            count=this_batch,
            silent_count=this_silent,
            roles_hint=roles_hint,
            batch_num=i + 1,
            audience_context=audience_context,
        ))

    results = await asyncio.gather(*tasks, return_exceptions=True)

    all_profiles = []
    total_tokens = 0
    for result in results:
        if isinstance(result, Exception):
            print(f"Batch failed: {result}")
            continue
        profiles, tokens = result
        all_profiles.extend(profiles)
        total_tokens += tokens

    # Pad if some batches failed
    while len(all_profiles) < count:
        idx = len(all_profiles)
        all_profiles.append(_fallback_profile(idx, False))  # active by default, ratio enforced below

    all_profiles = all_profiles[:count]

    # === Enforce silent ratio (don't trust LLM's is_llm_driven) ===
    # Shuffle to randomize who becomes silent
    import random
    random.shuffle(all_profiles)
    active_count = count - silent_count
    for i, p in enumerate(all_profiles):
        p["is_llm_driven"] = (i < active_count)
        # Update personality for observers
        if not p["is_llm_driven"] and "наблюдатель" not in p.get("personality", "").lower():
            p["personality"] = p.get("personality", "") + ", тихий наблюдатель, редко комментирует"
            p["communication_style"] = "молчаливый, наблюдает"

    print(f"[PERSONAS] Generated {count} profiles: {active_count} active, {silent_count} silent")

    return all_profiles, total_tokens


async def _generate_batch(
    entities_json: dict,
    excerpt: str,
    count: int,
    silent_count: int,
    roles_hint: str,
    batch_num: int,
    audience_context: str = "АУДИТОРИЯ: Разнообразное население России.",
) -> tuple[list[dict], int]:
    """Generate a single batch of personas."""
    from app.llm import call_llm
    from app.config import get_settings
    s = get_settings()

    # Use enough tokens for structured JSON output (400 is way too few for 10 personas)
    response, tokens = await call_llm(
        prompt=PERSONA_PROMPT.format(
            count=count,
            entities_json=json.dumps(entities_json, ensure_ascii=False, indent=2),
            document_excerpt=excerpt,
            silent_count=silent_count,
            roles_hint=roles_hint,
            audience_context=audience_context,
        ),
        system="Ты — социолог и психолог-эксперт. Создавай реалистичных, разнообразных персон с русскими именами. Всегда отвечай валидным JSON.",
        model=s.agent_llm,
        temperature=0.9,
        max_tokens=3000,
    )

    # Robust JSON parsing
    cleaned = response.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:])
        if cleaned.rstrip().endswith("```"):
            cleaned = cleaned.rstrip()[:-3]
        cleaned = cleaned.strip()

    profiles = _parse_json_array(cleaned)
    if profiles is None:
        print(f"[PERSONAS] Batch {batch_num} JSON parse failed. Response[:300]: {response[:300]}")
        profiles = [_fallback_profile(i, i >= count - silent_count) for i in range(count)]
    else:
        # Ensure each profile has required fields
        for p in profiles:
            p.setdefault("name", "Неизвестный")
            p.setdefault("role", "Участник")
            p.setdefault("is_llm_driven", True)

    return profiles, tokens


def _parse_json_array(text: str) -> list[dict] | None:
    """Try to parse JSON array from text with multiple strategies."""
    def _validate_list(data) -> list[dict] | None:
        """Ensure data is a list of dicts with required 'name' key."""
        if isinstance(data, dict) and "name" in data:
            return [data]
        if isinstance(data, list):
            valid = [item for item in data if isinstance(item, dict) and "name" in item]
            return valid if valid else None
        return None

    # Strategy 1: direct parse
    try:
        result = json.loads(text)
        validated = _validate_list(result)
        if validated is not None:
            return validated
    except json.JSONDecodeError:
        pass

    # Strategy 2: find [ ... ] in text
    start = text.find('[')
    if start >= 0:
        depth = 0
        for i, ch in enumerate(text[start:], start):
            if ch == '[':
                depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0:
                    try:
                        parsed = json.loads(text[start:i + 1])
                        validated = _validate_list(parsed)
                        if validated is not None:
                            return validated
                    except json.JSONDecodeError:
                        pass
                    break

    return None


def _fallback_profile(idx: int, is_silent: bool = False) -> dict:
    role_info = FALLBACK_ROLES[idx % len(FALLBACK_ROLES)]
    name = FALLBACK_NAMES[idx % len(FALLBACK_NAMES)]
    age = 25 + (idx * 3) % 40
    
    return {
        "name": name,
        "age": age,
        "role": role_info[0],
        "personality": role_info[1] + (", тихий наблюдатель" if is_silent else ""),
        "background": f"{role_info[0]} из {role_info[3]}, {age} лет. Имеет профильный опыт.",
        "communication_style": "молчаливый" if is_silent else "прямой",
        "initial_stance": role_info[2],
        "decision_model": "анализирует, потом решает",
        "is_llm_driven": not is_silent,
    }
