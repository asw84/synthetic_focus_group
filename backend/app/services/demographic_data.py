"""Demographic data module — real statistics from Russian open sources.

Sources:
- Росстат (rosstat.gov.ru) — median salaries, population, urbanization
- Russian Social Survey (RSS/CESSI) — values, attitudes by age cohorts
- Household Budget Survey (HBS) — spending structure
- RLMS-HSE — longitudinal monitoring data

Data is pre-aggregated into compact JSON for prompt enrichment.
"""

# === Regional demographic profiles ===
REGION_DATA = {
    "Россия": {
        "population": "146.4 млн",
        "median_salary": 45_000,
        "urbanization": 0.75,
        "unemployment": 3.2,
        "internet_penetration": 0.88,
        "popular_socials": ["Telegram", "VK", "YouTube", "WhatsApp"],
        "popular_media": ["Первый канал", "Яндекс.Новости", "vc.ru", "РБК"],
        "cultural_notes": "Ценят стабильность, настороженно относятся к нововведениям. Высокий уровень доверия к рекомендациям знакомых.",
    },
    "Москва": {
        "population": "13.1 млн",
        "median_salary": 120_000,
        "urbanization": 0.99,
        "unemployment": 1.8,
        "internet_penetration": 0.97,
        "popular_socials": ["Telegram", "Instagram", "YouTube", "LinkedIn"],
        "popular_media": ["vc.ru", "Хабр", "Forbes Russia", "The Village"],
        "cultural_notes": "Космополитичный город, открыт к инновациям. Высокий темп жизни, готовность платить за удобство и экономию времени.",
    },
    "Санкт-Петербург": {
        "population": "5.6 млн",
        "median_salary": 85_000,
        "urbanization": 0.99,
        "unemployment": 2.1,
        "internet_penetration": 0.95,
        "popular_socials": ["Telegram", "VK", "YouTube", "Instagram"],
        "popular_media": ["Фонтанка.ру", "vc.ru", "Собака.ru", "Мойка 78"],
        "cultural_notes": "Культурная столица, ценят образование и интеллектуальный контент. Более рефлексивны и критичны к маркетингу.",
    },
    "СНГ": {
        "population": "240 млн (все страны)",
        "median_salary": 35_000,
        "urbanization": 0.65,
        "unemployment": 5.5,
        "internet_penetration": 0.78,
        "popular_socials": ["Telegram", "WhatsApp", "Instagram", "VK"],
        "popular_media": ["Telegram-каналы", "YouTube", "локальные СМИ"],
        "cultural_notes": "Разнообразие культур (Казахстан, Узбекистан, Беларусь, Украина, Армения). Высокая ценность семьи и традиций. Растущий IT-сектор в Казахстане и Узбекистане.",
    },
    "USA": {
        "population": "335 million",
        "median_salary": 59_000,  # USD/year = ~5000/month
        "urbanization": 0.83,
        "unemployment": 3.7,
        "internet_penetration": 0.93,
        "popular_socials": ["Instagram", "TikTok", "X/Twitter", "Reddit", "LinkedIn"],
        "popular_media": ["CNN", "NYT", "TechCrunch", "The Verge"],
        "cultural_notes": "Consumer-driven culture, value convenience and innovation. Strong brand loyalty. Privacy-conscious but willing to try new tech.",
    },
    "Europe": {
        "population": "450 million (EU)",
        "median_salary": 40_000,  # EUR/year
        "urbanization": 0.75,
        "unemployment": 6.0,
        "internet_penetration": 0.91,
        "popular_socials": ["Instagram", "WhatsApp", "TikTok", "LinkedIn"],
        "popular_media": ["BBC", "DW", "Le Monde", "El País"],
        "cultural_notes": "Strong privacy awareness (GDPR mindset). Sustainability-focused consumers. Skeptical of aggressive marketing.",
    },
    "Global": {
        "population": "8.1 billion",
        "median_salary": 12_000,  # USD/year global median
        "urbanization": 0.57,
        "unemployment": 5.8,
        "internet_penetration": 0.67,
        "popular_socials": ["WhatsApp", "Instagram", "TikTok", "Facebook"],
        "popular_media": ["Social media", "YouTube", "local news"],
        "cultural_notes": "Extremely diverse. Consider global north/south divide. Mobile-first in developing markets.",
    },
}

# === Values and priorities by age cohort (based on RSS data) ===
VALUES_BY_AGE = {
    "14-22": {
        "label": "Gen Z",
        "core_values": ["самовыражение", "справедливость", "экология", "diversity"],
        "decision_style": "визуальный контент, TikTok, мнения инфлюенсеров",
        "price_sensitivity": "высокая (студенты/начинающие)",
        "tech_adoption": "ранние адоптеры, digital native",
        "media_trust": "блогеры и peers > традиционные СМИ",
        "typical_roles": ["Студент", "Стажёр", "Фрилансер", "Курьер", "Начинающий специалист"],
    },
    "23-35": {
        "label": "Millennials",
        "core_values": ["карьера", "саморазвитие", "work-life balance", "опыт > вещи"],
        "decision_style": "исследователь: читает отзывы, сравнивает, ищет best value",
        "price_sensitivity": "средняя (готовы платить за качество)",
        "tech_adoption": "активные пользователи, но избирательны",
        "media_trust": "экспертные обзоры, Telegram-каналы, подкасты",
        "typical_roles": ["IT-специалист", "Маркетолог", "Дизайнер", "Менеджер", "Предприниматель", "Врач", "Юрист"],
    },
    "36-50": {
        "label": "Gen X",
        "core_values": ["стабильность", "семья", "финансовая безопасность", "здоровье"],
        "decision_style": "прагматик: оценивает ROI, ищет гарантии и доказательства",
        "price_sensitivity": "средняя-низкая (ценят надёжность)",
        "tech_adoption": "осторожный: пользуется проверенными решениями",
        "media_trust": "традиционные СМИ + проверенные онлайн-источники",
        "typical_roles": ["Руководитель", "Инженер", "Учитель", "Бухгалтер", "Предприниматель", "Врач"],
    },
    "51-65": {
        "label": "Boomers",
        "core_values": ["здоровье", "семья", "накопления", "безопасность", "традиции"],
        "decision_style": "консервативный: предпочитает знакомые бренды, рекомендации знакомых",
        "price_sensitivity": "высокая (пенсионное планирование)",
        "tech_adoption": "поздний последователь, освоил базовое (WhatsApp, Telegram)",
        "media_trust": "ТВ, печатные СМИ, мнение врачей/специалистов",
        "typical_roles": ["Пенсионер", "Ветеран труда", "Бабушка/дедушка", "Консультант", "Мастер"],
    },
    "65+": {
        "label": "Silent Generation",
        "core_values": ["здоровье", "внуки", "стабильность", "государственная поддержка"],
        "decision_style": "очень консервативный, доверяет только личному опыту",
        "price_sensitivity": "очень высокая",
        "tech_adoption": "минимальный, помощь от родственников",
        "media_trust": "телевидение, газеты, мнение врача",
        "typical_roles": ["Пенсионер", "Ветеран", "Садовод", "Активный пенсионер"],
    },
}

# === Spending structure by income level (based on HBS/Росстат) ===
SPENDING_BY_INCOME = {
    "low": {
        "label": "Низкий доход (<30k ₽/мес)",
        "salary_range": "15 000 — 30 000 ₽",
        "spending_structure": {
            "еда": "45-55%",
            "жильё/ЖКХ": "20-25%",
            "транспорт": "8-10%",
            "одежда": "5-7%",
            "здоровье": "3-5%",
            "развлечения": "2-3%",
            "сбережения": "0-2%",
        },
        "consumer_behavior": "Крайне чувствителен к цене. Покупает по акциям, ищет скидки. Бренд не важен — важна цена. Долго решается на крупные покупки.",
        "pain_points": ["рост цен", "отсутствие подушки безопасности", "невозможность откладывать"],
    },
    "medium": {
        "label": "Средний доход (30-80k ₽/мес)",
        "salary_range": "30 000 — 80 000 ₽",
        "spending_structure": {
            "еда": "30-35%",
            "жильё/ЖКХ": "15-20%",
            "транспорт": "10-12%",
            "одежда": "7-10%",
            "здоровье": "5-7%",
            "развлечения": "5-8%",
            "образование": "3-5%",
            "сбережения": "5-10%",
        },
        "consumer_behavior": "Баланс цены и качества. Готов переплатить за удобство. Сравнивает варианты. Подвержен влиянию маркетинга, но скептичен.",
        "pain_points": ["ипотека", "образование детей", "боязнь потерять уровень жизни"],
    },
    "high": {
        "label": "Высокий доход (80k+ ₽/мес)",
        "salary_range": "80 000 — 300 000+ ₽",
        "spending_structure": {
            "жильё": "15-20%",
            "еда/рестораны": "15-20%",
            "путешествия": "10-15%",
            "авто/транспорт": "10-12%",
            "здоровье/спорт": "5-8%",
            "образование": "5-10%",
            "инвестиции": "15-25%",
            "развлечения": "5-8%",
        },
        "consumer_behavior": "Ценит время больше денег. Готов платить за premium. Early adopter. Инвестирует в себя. Высокие требования к сервису.",
        "pain_points": ["нехватка времени", "выбор из множества опций", "безопасность данных"],
    },
    "mixed": {
        "label": "Смешанная аудитория",
        "salary_range": "от 20 000 до 200 000+ ₽",
        "spending_structure": {},
        "consumer_behavior": "Разнообразная аудитория с разными приоритетами и уровнем дохода.",
        "pain_points": ["зависят от конкретного сегмента"],
    },
}


def get_demographic_context(audience_config: dict | None) -> str:
    """Build rich demographic context string from audience config and real data."""
    if not audience_config:
        return ""

    parts = ["REAL DEMOGRAPHIC DATA (use this to make personas realistic):"]

    # Region data
    region = audience_config.get("region", "Россия")
    region_info = REGION_DATA.get(region, REGION_DATA["Россия"])
    parts.append(f"\n📍 REGION: {region}")
    parts.append(f"  Population: {region_info['population']}")
    parts.append(f"  Median salary: {region_info['median_salary']:,} ₽/month")
    parts.append(f"  Urbanization: {region_info['urbanization']:.0%}")
    parts.append(f"  Internet: {region_info['internet_penetration']:.0%}")
    parts.append(f"  Popular socials: {', '.join(region_info['popular_socials'])}")
    parts.append(f"  Popular media: {', '.join(region_info['popular_media'])}")
    parts.append(f"  Cultural context: {region_info['cultural_notes']}")

    # Age cohort values
    age_min = audience_config.get("age_min", 18)
    age_max = audience_config.get("age_max", 65)
    parts.append(f"\n👤 AGE RANGE: {age_min}-{age_max}")
    relevant_cohorts = _get_relevant_cohorts(age_min, age_max)
    for cohort_key, cohort in relevant_cohorts:
        parts.append(f"\n  [{cohort['label']}] ({cohort_key}):")
        parts.append(f"    Core values: {', '.join(cohort['core_values'])}")
        parts.append(f"    Decision style: {cohort['decision_style']}")
        parts.append(f"    Tech adoption: {cohort['tech_adoption']}")
        parts.append(f"    Media trust: {cohort['media_trust']}")
        parts.append(f"    Typical roles: {', '.join(cohort['typical_roles'])}")

    # Income/spending data
    income = audience_config.get("income_level", "mixed")
    income_info = SPENDING_BY_INCOME.get(income, SPENDING_BY_INCOME["mixed"])
    parts.append(f"\n💰 INCOME LEVEL: {income_info['label']}")
    parts.append(f"  Salary range: {income_info['salary_range']}")
    if income_info["spending_structure"]:
        spend_str = ", ".join(f"{k}: {v}" for k, v in income_info["spending_structure"].items())
        parts.append(f"  Spending: {spend_str}")
    parts.append(f"  Consumer behavior: {income_info['consumer_behavior']}")
    parts.append(f"  Pain points: {', '.join(income_info['pain_points'])}")

    parts.append("\n⚠️ IMPORTANT: Use the REAL data above to create personas with:")
    parts.append("  - Salaries matching the region's median (±30%)")
    parts.append("  - Values and priorities matching their age cohort")
    parts.append("  - Realistic spending patterns for their income level")
    parts.append("  - Media consumption habits matching data above")
    parts.append("  - Names and cultural references appropriate for the region")

    return "\n".join(parts)


def _get_relevant_cohorts(age_min: int, age_max: int) -> list[tuple[str, dict]]:
    """Return age cohorts that overlap with the given range."""
    result = []
    cohort_ranges = {
        "14-22": (14, 22),
        "23-35": (23, 35),
        "36-50": (36, 50),
        "51-65": (51, 65),
        "65+": (65, 100),
    }
    for key, (cmin, cmax) in cohort_ranges.items():
        if age_min <= cmax and age_max >= cmin:
            result.append((key, VALUES_BY_AGE[key]))
    return result
