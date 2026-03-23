"""Check projects and fix document text if needed."""
import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.config import get_settings
from app.models import Project

settings = get_settings()

SFG_DOC = """SFG — AI-Powered Synthetic Focus Group Platform

Проблема:
Традиционные фокус-группы стоят $5,000-50,000 и занимают 2-6 недель. Малый бизнес и стартапы не могут себе это позволить. 85% стартапов в СНГ запускают продукты без предварительного исследования аудитории.

Решение:
SFG — платформа синтетических фокус-групп на базе AI. Вместо реальных людей, 30 AI-агентов с реалистичными профилями обсуждают ваш продукт, идею или маркетинговый материал. Каждый агент имеет уникальный бэкграунд, ценности и стиль коммуникации, основанные на реальных демографических данных Росстат.

Как это работает:
1. Загрузите описание продукта (PDF, TXT)
2. Настройте целевую аудиторию: регион, возраст, доход
3. 30 AI-агентов проводят многораундовую дискуссию
4. Получите отчёт: risk score, sentiment, рекомендации

Ключевые преимущества:
- Стоимость: ~$0.10 за сессию (vs $5,000+ у традиционных)
- Скорость: 2-5 минут (vs 2-6 недель)
- Первая русскоязычная платформа в СНГ
- Персоны основаны на реальных данных Росстат и RSS
- Open-source, self-hosted вариант
- Реальная дискуссия, не опросник

Целевая аудитория:
- Стартап-фаундеры (проверка идей перед инвестициями)
- Продакт-менеджеры (тестирование фич и новых продуктов)
- Маркетологи (оценка кампаний и месседжей)
- Малый бизнес (быстрая проверка бизнес-идей)

Ценообразование:
- Free: 3 симуляции в месяц
- Pro: $19/мес — безлимитные симуляции
- Team: $49/мес — командный доступ, экспорт, API

Конкуренты:
- Aaru (USA, $1B valuation) — enterprise, $10K+/мес, только английский
- SYMAR — опросники, не дискуссии
- В СНГ конкурентов НЕТ

Текущий статус: MVP готов, работающий прототип, прошёл бенчмарки на исторических кейсах (New Coke, Humane AI Pin) с высокой точностью предсказаний.
"""

async def main():
    engine = create_async_engine(settings.database_url)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as db:
        result = await db.execute(select(Project).order_by(Project.created_at.desc()))
        projects = result.scalars().all()
        
        print("=== ALL PROJECTS ===")
        for p in projects:
            doc_len = len(p.document_text or "")
            print(f"  [{p.id[:8]}] {p.title} | doc_len={doc_len}")
        
        # Find SFG Self-Test and inject document
        for p in projects:
            if "Self-Test" in (p.title or "") or "SFG" in (p.title or ""):
                if not p.document_text or len(p.document_text) < 50:
                    print(f"\n>>> Fixing project: {p.title}")
                    p.document_text = SFG_DOC
                    p.document_filename = "sfg_product_description.txt"
                    p.entities_json = None
                    await db.commit()
                    print(">>> Document injected OK!")
                else:
                    print(f"\n>>> Project {p.title} already has doc ({len(p.document_text)} chars)")
                break

asyncio.run(main())
