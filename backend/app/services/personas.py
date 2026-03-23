"""Persona Factory — generate diverse agent profiles from document context.

Optimized: generates personas in parallel batches for speed.
"""

import asyncio
import json
from app.llm import call_cheap

PERSONA_PROMPT = """Based on this document analysis, generate {count} diverse synthetic people who would react to this content.

DOCUMENT ANALYSIS:
{entities_json}

ORIGINAL TEXT (first 1500 chars):
{document_excerpt}

{audience_context}

Requirements:
- Create a DIVERSE spectrum: supporters, neutrals, skeptics, experts, ordinary people
- Roles to use: {roles_hint}
- {silent_count} of them should be "observers" (people who read but rarely comment)
- Each person must feel REAL with specific background and personality
- Include a "decision_model" — how they process information before reacting

Return a JSON array of objects:
[
  {{
    "name": "Full name",
    "age": 35,
    "role": "Journalist / Analyst / Student / Business owner / Housewife / etc.",
    "personality": "2-3 key traits (e.g., skeptical, detail-oriented, impulsive)",
    "background": "1-2 sentences about their life and expertise",
    "communication_style": "How they communicate (ironic, formal, emotional, etc.)",
    "initial_stance": "positive / negative / neutral / curious",
    "decision_model": "How they form opinions (e.g., 'research first, then decide' or 'gut feeling')",
    "is_llm_driven": true
  }}
]

For observers, set is_llm_driven to false and add a note in personality like "quiet observer, rarely comments".

Return ONLY valid JSON array, no markdown, no explanation."""


# Pool of roles split into 3 batches for diversity
ROLE_BATCHES = [
    "Journalist, Business Analyst, Student, Manager, Startup Founder, HR Director, Parent, Investor, Teacher, Retiree",
    "Engineer, Marketing Specialist, Activist, Doctor, IT Specialist, Lawyer, Small Business Owner, Freelancer, Designer, Scientist",
    "Blogger, Government Official, Student, Sales Manager, Farmer, Accountant, Factory Worker, Taxi Driver, Entrepreneur, Consultant",
]


def _build_audience_context(audience_config: dict | None) -> str:
    """Build audience targeting prompt section from config, enriched with real demographic data."""
    if not audience_config:
        return "AUDIENCE: General diverse population."
    
    # Import real demographic data
    from app.services.demographic_data import get_demographic_context
    
    # Get rich context from real data
    demographic_context = get_demographic_context(audience_config)
    
    # Add custom user context if provided
    custom = audience_config.get("custom_context")
    if custom:
        demographic_context += f"\n\n🎯 CUSTOM TARGETING: {custom}"
    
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
        all_profiles.append(_fallback_profile(idx, idx >= count - silent_count))

    return all_profiles[:count], total_tokens


async def _generate_batch(
    entities_json: dict,
    excerpt: str,
    count: int,
    silent_count: int,
    roles_hint: str,
    batch_num: int,
    audience_context: str = "AUDIENCE: General diverse population.",
) -> tuple[list[dict], int]:
    """Generate a single batch of personas."""
    response, tokens = await call_cheap(
        prompt=PERSONA_PROMPT.format(
            count=count,
            entities_json=json.dumps(entities_json, ensure_ascii=False, indent=2),
            document_excerpt=excerpt,
            silent_count=silent_count,
            roles_hint=roles_hint,
            audience_context=audience_context,
        ),
        system="You are a sociologist and psychologist expert. Create realistic, diverse personas. Always respond with valid JSON only.",
        temperature=0.9,
    )

    # Parse JSON
    cleaned = response.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:-1])

    try:
        profiles = json.loads(cleaned)
        if isinstance(profiles, dict):
            profiles = [profiles]
    except json.JSONDecodeError:
        # Fallback for this batch
        profiles = [_fallback_profile(i, i >= count - silent_count) for i in range(count)]

    return profiles, tokens


def _fallback_profile(idx: int, is_silent: bool = False) -> dict:
    roles = [
        ("Journalist", "skeptical", "negative"),
        ("Business Analyst", "analytical", "neutral"),
        ("Student", "curious", "positive"),
        ("Manager", "pragmatic", "neutral"),
        ("Activist", "passionate", "negative"),
        ("Retiree", "experienced", "neutral"),
        ("Marketing Specialist", "creative", "positive"),
        ("Engineer", "logical", "neutral"),
    ]
    role_info = roles[idx % len(roles)]
    return {
        "name": f"Person {idx + 1}",
        "age": 25 + (idx * 3) % 40,
        "role": role_info[0],
        "personality": role_info[1] + (", quiet observer" if is_silent else ""),
        "background": f"A {role_info[0].lower()} with relevant experience.",
        "communication_style": "silent" if is_silent else "direct",
        "initial_stance": role_info[2],
        "decision_model": "evaluate then decide",
        "is_llm_driven": not is_silent,
    }
