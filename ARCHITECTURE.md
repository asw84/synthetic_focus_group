# 🧠 Synthetic Focus Group — Финальная архитектура

> **Продукт:** AI-платформа синтетических фокус-групп  
> **Позиционирование:** "Фокус-группа за 5 минут вместо $50K"  
> **Дата:** 2026-03-23 (FINAL — перед разработкой)  
> **Статус:** Ready to build  
> **Репозиторий:** Будет создан после Phase 0

---

## 1. Обзор продукта

### Что делает
Клиент загружает пресс-релиз / рекламную кампанию / идею продукта →  
Система создаёт 20-50 синтетических людей с разными профилями →  
Они "обсуждают" материал в раундах: реагируют, спорят, влияют друг на друга →  
Клиент получает отчёт: реакции, риски, рекомендации, сценарии.

### Чего НЕ делает
- Не "предсказывает будущее" — **тестирует стратегии**
- Не заменяет аналитику — дополняет
- Не конкурирует с Bloomberg Terminal — конкурирует с фокус-группами
- Не конкурирует с AARU ($50K+ enterprise) — мы для SMB ($49-99)

### Elevator Pitch
> "Представьте, что вы можете показать свой пресс-релиз 30 людям — 
> журналистам, аналитикам, обывателям — и узнать их реакцию за 5 минут.
> Без найма агентства, без $50K, без 4 недель ожидания."

### Целевые сегменты (в порядке приоритета)
1. **PR-агентства** — тестирование пресс-релизов и кризисных стратегий (💰 быстрые деньги)
2. **Маркетинг** — тест креативов на синтетической аудитории (💰 быстрые деньги)
3. **Политконсалтинг** — моделирование реакции электората (⚠️ регуляторные риски)
4. **Корпораты** — "что если мы объявим X?" (💰 чек выше, цикл продажи длиннее)

---

## 2. Конкурентный ландшафт

| Игрок | Модель | Цена | Наше отличие |
|-------|--------|:----:|--------------|
| **AARU** (Lumen) | Enterprise, ground-truth, 100K+ агентов | $50K+ | Мы = self-service SaaS за $49-99 |
| **CulturePulse** | Social simulation | ??? | Мы = фокус на PR/маркетинг |
| **Ditto** | Synthetic personas для опросов | ??? | Мы = дискуссия, не опросы |
| **Evidenza** | AI-интервью | ??? | Мы = групповая динамика |
| **Kimi Agent Swarm** | Task decomposition, 100 sub-agents | API | Не подходит для дискуссий (параллельный, не последовательный) |
| Традиционные фокус-группы | Живые люди | $10K-50K | Мы = 5 минут вместо 4 недель |

### Уроки от AARU (что берём):
- **"What people DO vs what they SAY"** → наш маркетинговый посыл
- **Behavioral architecture** → агенты "принимают решения", а не "отвечают"
- **Validation study** → нам нужен свой (публичные PR-кейсы с известным исходом)
- **Hybrid agents** (LLM + rules) → "молчуны" на правилах, "дебатёры" на LLM

> 📄 Полный анализ: `COMPETITOR_AARU.md`  
> 📄 Технический разбор Kimi: `TECH_KIMI_SWARM.md`

---

## 3. Высокоуровневая архитектура

```
┌──────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                              │
│  Web App (Vue 3)    •   API (REST)    •   Telegram Bot (Phase 3) │
└──────────────────────────────┬───────────────────────────────────┘
                               │
┌──────────────────────────────▼───────────────────────────────────┐
│                      API GATEWAY (FastAPI)                        │
│  • Auth (JWT)          • Rate limiting                           │
│  • Request validation  • WebSocket hub (Phase 2, aggregated)     │
└──────┬──────────┬──────────┬──────────┬──────────┬──────────────┘
       │          │          │          │          │
       ▼          ▼          ▼          ▼          ▼
┌──────────┐ ┌─────────┐ ┌────────┐ ┌────────┐ ┌──────────┐
│ Document │ │ Persona │ │ Focus  │ │Analysis│ │  Report  │
│ Ingestion│ │ Factory │ │ Group  │ │ Engine │ │Generator │
│          │ │         │ │ Engine │ │        │ │          │
│ PDF/TXT  │ │ LLM-gen │ │        │ │LLM     │ │ LLM-     │
│ → chunks │ │ profiles│ │Phase 1:│ │zero-   │ │ smart    │
│ → JSONB  │ │ → agents│ │asyncio │ │shot    │ │ отчёт    │
│          │ │         │ │Phase 2:│ │        │ │          │
│          │ │         │ │OpenClaw│ │        │ │          │
└──────┬───┘ └────┬────┘ └───┬────┘ └───┬────┘ └────┬─────┘
       │          │          │          │           │
       └──────────┴──────────┴──────────┴───────────┘
                               │
┌──────────────────────────────▼───────────────────────────────────┐
│                       DATA LAYER                                 │
│  PostgreSQL (users, projects, entities JSONB, profiles, actions)  │
│  Redis (cache, task queue)  •  S3/MinIO (documents, reports)     │
└──────────────────────────────────────────────────────────────────┘
                               │
┌──────────────────────────────▼───────────────────────────────────┐
│                       LLM LAYER (LiteLLM)                        │
│  Cheap:    Gemini 2.0 Flash  (агенты, sentiment — 90% токенов)   │
│  Smart:    GPT-4o            (отчёт — 10% токенов)               │
│  Fallback: Qwen-Plus         (РФ-рынок, если заблокируют)        │
└──────────────────────────────────────────────────────────────────┘
```

---

## 4. Компоненты — детально

### 4.1 Document Ingestion

**Задача:** Принять документ клиента → извлечь сущности и контекст.

```
Вход: PDF / TXT / Markdown / raw text
  │
  ├── 1. Парсинг (PyMuPDF / plain text)
  ├── 2. Chunking (500 токенов, overlap 50)
  ├── 3. Entity + Relation Extraction (1 LLM-вызов)
  │      "Выдели людей, организации, темы, конфликты и связи"
  └── 4. → PostgreSQL JSONB (entities + relations)

Токены: ~2,000-5,000 (одноразово)
Стоимость: ~$0.0004
```

**Зависимости:** PyMuPDF, LiteLLM, psycopg[async]

---

### 4.2 Persona Factory

**Задача:** Создать разнообразные профили синтетических людей.

```
Вход: Entities + контекст документа + параметры (кол-во, демография)
  │
  ├── 1. Определение ролей (LLM)
  │      "Какие типы людей будут реагировать?"
  │      → журналист, чиновник, студент, бизнесмен...
  │
  ├── 2. Генерация профилей (LLM, batch)
  │      {
  │        name: "Иван Петров",
  │        age: 42,
  │        role: "Журналист-расследователь",
  │        personality: "скептичный, въедливый",
  │        background: "15 лет в деловой прессе",
  │        communication_style: "ироничный",
  │        initial_stance: "настороженный",
  │        decision_model: "evaluate → weigh → form opinion → act"
  │      }
  │
  └── 3. → PostgreSQL JSONB

Токены: ~1,000-3,000 (одноразово)
```

**Принцип:** Спектр, не однородность. Сторонники + нейтралы + скептики + эксперты + обыватели.

**Урок от AARU:** Добавляем `decision_model` — агент не просто "реагирует", а "принимает решение" (evaluate options → weigh trade-offs → form opinion → act). Это даёт более реалистичные реакции.

---

### 4.3 Focus Group Engine (ядро продукта) 🔥

**Задача:** Оркестрация раундов дискуссии. Каждый раунд — агенты видят других и реагируют.

```
Вход: Profiles + документ + config (раунды, режим)
  │
  ├── Раунд 1: Первые реакции
  │   ├── Agent_1: system_prompt + документ → "Напишу статью..."
  │   ├── Agent_2: system_prompt + документ → "Перепощу с комментарием"
  │   ├── Agent_3: → "Промолчу" (rule-based, 0 токенов)
  │   └── ...Agent_N (параллельно через asyncio.gather)
  │
  ├── Раунд 2: Реакция на других
  │   ├── Agent_1: + shared_feed (что сделали в R1) → "Отвечу Agent_2..."
  │   ├── Agent_2: + shared_feed → "Agent_3 молчит — напишу ему"
  │   └── ...
  │
  ├── ... (N раундов)
  │
  ├── Early Stop: LLM zero-shot check стабилизации sentiment
  │
  └── → Actions Log (PostgreSQL + JSONL backup)
```

**Ключевое архитектурное решение: Почему OpenClaw 🦞**

OpenClaw — наш стратегический фреймворк для Phase 2+. Причины:

| Фактор | Вес | Обоснование |
|--------|:---:|-------------|
| Маркетинговый рычаг | ⭐⭐⭐ | 300K+ stars, "Powered by OpenClaw" = trust + SEO + discovery |
| Экосистема | ⭐⭐⭐ | awesome-openclaw-agents, TrustMRR, community calls |
| Технические возможности | ⭐⭐ | Sub-agents, sessions, shared vault/memory, message bus |
| Open-source (MIT) | ⭐⭐ | Нет vendor lock-in, можно форкнуть |
| Timing | ⭐⭐⭐ | Окно экосистемного хайпа = Q1-Q3 2026 |

**Что OpenClaw НЕ даёт из коробки** (и что мы дописываем):
- "Социальная лента" (shared feed между агентами)
- Round-robin dispatch (раунды)
- Visibility rules (кто кого видит)

**Объём доработки: ~1 неделя.** OpenClaw уже имеет message bus + shared memory. Нужна только обёртка `FocusGroupSession`.

**Стратегия миграции:**
```
Phase 1 (asyncio)          Phase 2 (OpenClaw)
──────────────────         ──────────────────────
SwarmEngine interface      SwarmEngine interface
  │                          │
  └── AsyncioEngine          └── OpenClawEngine
        │                          │
        ├── Agent.act()            ├── ClawAgent (sub-session)
        ├── MessageBus             ├── OpenClaw message bus
        └── shared_feed[]          └── shared vault/memory
                                   │
                                   └── FocusGroupSession
                                       (наша обёртка:
                                        round dispatch,
                                        feed visibility,
                                        early stop)
```

**Абстракция SwarmEngine — обязательна.** Позволяет:
- Безболезненно мигрировать Phase 1 → Phase 2
- Откатиться на asyncio если OpenClaw сломает API
- Тестировать независимо от фреймворка

```python
# === Абстракция (не меняется между фазами) ===

from abc import ABC, abstractmethod

class SwarmEngine(ABC):
    """Единый интерфейс для всех реализаций."""
    
    @abstractmethod
    async def run(self, profiles: list[AgentProfile], 
                  document: Document, 
                  config: SimConfig) -> SimulationResult:
        ...

class SimConfig:
    max_agents: int = 40          # MVP: 20-40
    max_rounds: int = 12          # MVP: 8-12
    agent_llm: str = "gemini/gemini-2.0-flash"
    agent_temperature: float = 0.8
    early_stop_rounds: int = 3    # стабильность за N раундов
    silent_ratio: float = 0.3     # 30% "молчунов" (rule-based, 0 токенов)


# === Phase 1: AsyncioEngine ===

class AsyncioEngine(SwarmEngine):
    async def run(self, profiles, document, config) -> SimulationResult:
        agents = self._create_agents(profiles, config)
        shared_feed: list[Action] = []
        
        for round_num in range(config.max_rounds):
            # Разделяем: LLM-агенты и rule-based "молчуны"
            active = [a for a in agents if a.should_act(round_num)]
            silent = [a for a in agents if not a.should_act(round_num)]
            
            # Параллельный вызов активных агентов
            actions = await asyncio.gather(*[
                a.act(shared_feed, round_num) for a in active
            ])
            
            # Молчуны — rule-based (0 токенов)
            for s in silent:
                actions.append(Action(agent=s, type="observe", content=""))
            
            shared_feed.extend(actions)
            
            # Early stop: LLM zero-shot проверка стабилизации
            if round_num >= 3 and await self._sentiment_stable(shared_feed):
                break
        
        return SimulationResult(
            actions=shared_feed,
            total_rounds=round_num + 1,
            token_usage=self._count_tokens()
        )


# === Phase 2: OpenClawEngine ===

class OpenClawEngine(SwarmEngine):
    """Миграция на OpenClaw: sub-agents + shared vault."""
    
    async def run(self, profiles, document, config) -> SimulationResult:
        # FocusGroupSession — наша обёртка над OpenClaw
        session = FocusGroupSession(
            agents=[ClawAgent(p) for p in profiles],
            vault=OpenClawVault(),  # shared memory
        )
        
        for round_num in range(config.max_rounds):
            await session.run_round(round_num)
            
            if await session.sentiment_stable(last_n=3):
                break
        
        return session.compile_result()
```

**Ограничения по фазам:**

| Параметр | Phase 1 (MVP) | Phase 2 (Product) | Phase 3 (Scale) |
|----------|:-------------:|:-----------------:|:----------------:|
| Агентов | **20-40** | 50-80 | 80-200 |
| Раундов | **8-12** | 15-20 | 20-30 |
| LLM-вызовов | ~100-240 | ~500-1000 | ~1000-3000 |
| "Молчунов" | 30% (rule-based) | 30% | До 50% |
| Live updates | ❌ Нет | Aggregated (top-10% + summary) | Full + debug |

**Токены и стоимость:**

| Конфиг | LLM-вызовов | Токенов | Стоимость (Flash) |
|--------|:-----------:|--------:|:-----------------:|
| 20 × 10 (мин) | ~70 | ~130K | **$0.01** |
| **40 × 12 (MVP)** | **~170** | **~300K** | **$0.03** |
| 50 × 20 | ~350 | ~630K | $0.05 |
| 80 × 25 | ~700 | ~1.3M | $0.10 |

---

### 4.4 Analysis Engine (LLM zero-shot)

**Задача:** Actions log → количественные метрики.

```
Вход: Actions Log (все раунды)
  │
  ├── LLM zero-shot (Gemini Flash):
  │   ├── Sentiment Score per agent (positive/negative/neutral)
  │   ├── Virality Score (сколько ретвитов/реакций)
  │   ├── Controversy Score (разброс мнений)
  │   ├── Risk Score (0.0-1.0)
  │   └── Topic Clusters (о чём говорят)
  │
  └── LLM narrative (для отчёта):
      ├── Key Arguments (за/против)
      ├── Unexpected Reactions
      └── Critical Moments (точки перелома)

Токены: ~5,000-10,000
Стоимость: ~$0.001
```

Без ML на MVP. LLM zero-shot для sentiment/topics в 2026 превосходит локальные модели. ML (RuBERT) добавлять только если LLM даёт >15% брака.

---

### 4.5 Report Generator

**Задача:** Actions + Analysis → человекочитаемый отчёт.

```
Вход: Actions Log + Metrics + исходный документ
  │
  ├── 1. Структура отчёта (LLM-smart, GPT-4o):
  │      Введение → Ключевые находки → Сценарии → Рекомендации
  │
  ├── 2. Секции (LLM-smart, GPT-4o):
  │      Для каждой: релевантные actions + цитаты + рекомендации
  │
  ├── 3. Визуализация (Phase 2+):
  │      ├── Sentiment timeline (D3.js)
  │      ├── Interaction graph (Cytoscape.js)
  │      └── Risk dashboard
  │
  └── 4. → Markdown (MVP) → PDF (Phase 2)

Токены: ~20,000-40,000 (GPT-4o)
Стоимость: ~$0.15-0.40
```

---

## 5. Data Model

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   Project    │    │  Simulation  │    │    Agent     │
├──────────────┤    ├──────────────┤    ├──────────────┤
│ id           │───<│ id           │───<│ id           │
│ user_id      │    │ project_id   │    │ simulation_id│
│ title        │    │ status       │    │ name         │
│ document_text│    │ config (JSON)│    │ role         │
│ entities_json│    │ total_rounds │    │ personality  │
│ created_at   │    │ early_stopped│    │ background   │
└──────────────┘    │ token_usage  │    │ decision_mdl │
                    │ cost_usd     │    │ stance       │
                    │ created_at   │    │ is_llm_driven│
                    └──────────────┘    └──────────────┘
                           │
                    ┌──────▼───────┐    ┌──────────────┐
                    │    Action    │    │    Report     │
                    ├──────────────┤    ├──────────────┤
                    │ id           │    │ id            │
                    │ simulation_id│    │ simulation_id │
                    │ agent_id     │    │ markdown      │
                    │ round_num    │    │ risk_score    │
                    │ action_type  │    │ sentiment_avg │
                    │ content      │    │ key_findings  │
                    │ target_id    │    │ recommendations│
                    │ sentiment    │    │ created_at    │
                    │ tokens_used  │    └──────────────┘
                    └──────────────┘
```

---

## 6. Технологический стек

### Backend
| Компонент | Технология | Почему |
|-----------|-----------|--------|
| API Framework | **FastAPI** | Async, WebSocket, typed |
| Task Queue | **Celery + Redis** | Async симуляции в фоне |
| LLM Gateway | **LiteLLM** | Один интерфейс, 100+ провайдеров, prompt caching |
| Primary DB | **PostgreSQL + JSONB** | Стандарт + гибкий JSON для entities/profiles |
| Cache/Queue | **Redis** | Prompt caching, Celery broker |
| Object Storage | **MinIO / S3** | Документы и PDF-отчёты |
| Agent Framework | **OpenClaw** (Phase 2) | Маркетинг + экосистема + sub-agents |

### Frontend
| Компонент | Технология |
|-----------|-----------|
| Framework | **Vue 3** + Vite |
| Графы | **Cytoscape.js** (Phase 2) |
| Графики | **D3.js** (Phase 2) |
| Стили | **Tailwind CSS** |
| Realtime | **WebSocket** (Phase 2) |

### Инфраструктура
| Компонент | Технология |
|-----------|-----------|
| Контейнеризация | Docker + docker-compose |
| CI/CD | GitHub Actions |
| Хостинг (MVP) | Railway / VPS |
| Мониторинг | Sentry |

---

## 7. LLM-стратегия

### Dual-model архитектура

```env
# === Агенты (90% токенов, дешёвая модель) ===
AGENT_LLM=gemini/gemini-2.0-flash       # $0.075/1M input
AGENT_FALLBACK=qwen/qwen-plus            # РФ fallback
AGENT_MAX_TOKENS=400
AGENT_TEMPERATURE=0.8                    # разнообразие реакций

# === Отчёт (10% токенов, умная модель) ===
REPORT_LLM=openai/gpt-4o                # $2.50/1M input
REPORT_FALLBACK=qwen/qwen-max
REPORT_MAX_TOKENS=4000
REPORT_TEMPERATURE=0.3                   # точность анализа

# === Extraction + Analysis (одноразово) ===
EXTRACT_LLM=gemini/gemini-2.0-flash      # максимально дёшево
```

### Prompt Caching
System prompts агентов повторяются → OpenAI/Gemini Prompt Caching (50% скидка).

### Экономика MVP-сессии (40 агентов, 12 раундов):
```
Document ingestion:    ~3K tok  × $0.075/1M  = $0.0002
Persona generation:    ~2K tok  × $0.075/1M  = $0.0002
Swarm (170 calls):   ~300K tok  × $0.075/1M  = $0.023
Analysis:             ~10K tok  × $0.075/1M  = $0.001
Report:              ~30K tok  × $2.50/1M    = $0.075
────────────────────────────────────────────────────
ИТОГО СЕБЕСТОИМОСТЬ:                         ~$0.10
ЦЕНА ДЛЯ КЛИЕНТА:                           $49-99
GROSS MARGIN:                                ~99.8%
```

---

## 8. API Design

```
# === Core Flow ===
POST   /api/projects                    — создать проект
POST   /api/projects/{id}/upload        — загрузить документ
POST   /api/projects/{id}/simulate      — запустить симуляцию (→ Celery task)
GET    /api/simulations/{id}/status     — статус + прогресс (polling)
GET    /api/simulations/{id}/report     — получить отчёт (Markdown)

# === Детали ===
GET    /api/simulations/{id}/agents     — список агентов с профилями
GET    /api/simulations/{id}/actions    — лог всех действий
GET    /api/simulations/{id}/metrics    — sentiment, risk, virality

# === Phase 2+ ===
WS     /ws/simulations/{id}/live        — aggregated live updates
POST   /api/simulations/{id}/what-if    — "а что если?" сценарий
POST   /api/simulations/{id}/interview  — "интервью" с конкретным агентом

# === Auth ===
POST   /api/auth/register
POST   /api/auth/login
GET    /api/auth/me
```

---

## 9. Фазы разработки

### Phase 0: Валидация (1 неделя) ⭐
> **Цель:** Доказать спрос ДО кода. Zero lines of code.

- [ ] 5-10 мок-отчётов вручную (ChatGPT + шаблон)
- [ ] Landing page (Carrd / Notion / простой HTML)
- [ ] Outreach: 20-30 PR/маркетинг контактов
- [ ] Собрать 3+ предзаказа / LOI
- [ ] Зафиксировать формат отчёта и цену

> 📄 Детальный план: `PHASE_0_VALIDATION.md`

**Критерий GO:** 3+ "готов заплатить" + response rate >10%

---

### Phase 1: Прототип на asyncio (2-3 недели)
> **Цель:** Работающий продукт, первые платящие клиенты. Throwaway engine.

**Backend:**
- [ ] FastAPI + JWT auth + PostgreSQL
- [ ] Document ingestion (PDF/TXT → LLM extraction → JSONB)
- [ ] Persona Factory (LLM → 20-40 профилей)
- [ ] **AsyncioEngine** (20-40 агентов, 8-12 раундов)
- [ ] SwarmEngine interface (абстракция для Phase 2)
- [ ] LLM zero-shot analysis (sentiment, risk, topics)
- [ ] Report Generator (Markdown)
- [ ] LiteLLM integration (Gemini Flash + GPT-4o)
- [ ] Celery + Redis (фоновые задачи)

**Frontend:**
- [ ] Minimal Vue 3 SPA (загрузка → прогресс → отчёт)
- [ ] Список проектов / симуляций
- [ ] Просмотр отчёта (Markdown render)

**Инфра:**
- [ ] Docker-compose
- [ ] Deploy на Railway / VPS
- [ ] Sentry для ошибок

**Бизнес:**
- [ ] Первые 3-5 клиентов (ручная продажа)
- [ ] Сбор feedback по качеству отчётов

---

### Phase 2: OpenClaw + SaaS (4-6 недель) 🦞
> **Цель:** Пересесть на OpenClaw, запустить self-service SaaS. Ловим хайп.

**Engine:**
- [ ] **Миграция AsyncioEngine → OpenClawEngine**
- [ ] FocusGroupSession (обёртка: раунды + shared feed + early stop)
- [ ] ClawAgent (sub-session per agent, OpenClaw vault)

**Маркетинг OpenClaw (критично по времени):**
- [ ] "Powered by OpenClaw" badge на лендинге
- [ ] Публикация в awesome-openclaw-agents
- [ ] Build-in-public на Twitter + TrustMRR
- [ ] Демо-видео (YouTube/Twitter)
- [ ] Пост: "Как мы построили синтетическую фокус-группу на OpenClaw"

**Продукт:**
- [ ] WebSocket live updates (aggregated: top-10% + round summary)
- [ ] Cytoscape.js граф взаимодействий агентов
- [ ] D3.js sentiment timeline
- [ ] PDF экспорт отчётов
- [ ] "What-if" сценарии
- [ ] "Интервью" с агентом (поговорить с конкретным участником)
- [ ] Stripe / ЮKassa оплата
- [ ] Early-stop по стабилизации sentiment

**Validation Study:**
- [ ] 3-5 публичных PR-кейсов с известным исходом
- [ ] Прогнать через систему → сравнить с реальностью
- [ ] Опубликовать как case study (наш аналог "EY study" от AARU)

---

### Phase 3: Scale (8-12 недель)
- [ ] Увеличение до 80-200 агентов (batch API, multi-provider rate limiting)
- [ ] Neo4j knowledge graph (при необходимости для "what-if")
- [ ] ML sentiment (RuBERT) — только если LLM-качество <85%
- [ ] Telegram bot интерфейс
- [ ] Public API для интеграций
- [ ] Multi-tenant + RBAC
- [ ] Analytics dashboard
- [ ] Open revenue на TrustMRR

### Phase 4: Enterprise
- [ ] SSO (SAML/OIDC)
- [ ] On-premise deployment
- [ ] Custom LLM models
- [ ] White-label для агентств
- [ ] NemoClaw integration (enterprise security)

---

## 10. Риски и митигация

| Риск | P | Критичность | Митигация |
|------|:-:|:-----------:|-----------|
| Клиенты не верят AI-результатам | Высокая | ⚠️ | "Тестирование", не "предсказание". Validation study |
| OpenClaw поменяет API/лицензию | Средняя | 🔴 | SwarmEngine абстракция → откат на asyncio за день |
| Западные LLM заблокируют в РФ | Средняя | 🔴 | Qwen/Mistral fallback через LiteLLM |
| 50+ агентов = rate-limit у провайдеров | Высокая | ⚠️ | MVP 20-40 агентов, multi-provider, batch API |
| Регуляторные риски (политконсалтинг) | Средняя | 🔴 | Осторожно с позиционированием. ЕС AI Act → compliance |
| AARU запустит SMB-план | Средняя | ⚠️ | Lock-in через OpenClaw community, скорость выхода |
| LLM-косты вырастут | Низкая | ⚠️ | LLM-agnostic через LiteLLM, dual-model |
| OpenClaw не подходит для "соцленты" | ✅Решено | — | FocusGroupSession обёртка (~1 неделя) |
| Кто-то сделает то же самое на OpenClaw | Средняя | ⚠️ | First-mover advantage, build in public |

---

## 11. Маркетинговый рычаг OpenClaw 🦞

| Действие | Охват | Стоимость | Когда |
|----------|:-----:|:---------:|:-----:|
| awesome-openclaw-agents | 50K+ devs | Бесплатно | Phase 2 week 1 |
| "Powered by OpenClaw" badge | SEO + trust | Бесплатно | Phase 2 day 1 |
| TrustMRR (OpenClaw категория) | Indie-хакеры | Бесплатно | Phase 2 |
| Демо-видео YouTube/Twitter | Вирусный | Время | Phase 2 |
| OpenClaw community call | 1K+ devs live | Бесплатно | Phase 2-3 |
| Build in public (Twitter) | Organic growth | Время | Phase 1+ |
| Пост "How we built X with OpenClaw" | Dev community | Время | Phase 2 |

---

## 12. Стоимость запуска (оценка)

| Статья | Стоимость |
|--------|:---------:|
| LLM API (первый месяц, ~100 сессий) | ~$10-15 |
| Railway / VPS хостинг | ~$5-20/мес |
| Домен | ~$10/год |
| Sentry (free tier) | $0 |
| PostgreSQL (Railway) | Включено |
| Redis (Railway) | Включено |
| **ИТОГО запуск** | **~$25-45** |

---

## 13. Файлы проекта

```
synthetic_focus_group/
├── ARCHITECTURE.md          ← вы здесь (финальная версия)
├── PHASE_0_VALIDATION.md    ← план валидации до кода
├── COMPETITOR_AARU.md       ← конкурентный анализ AARU
├── TECH_KIMI_SWARM.md       ← анализ Kimi Agent Swarm
└── report_mirofish_vs_openclaw.html  ← сравнение фреймворков
```

---

## Changelog

| Версия | Дата | Изменения |
|--------|------|-----------|
| rev.1 | 2026-03-22 | Первая версия архитектуры |
| rev.2 | 2026-03-23 | Ревью Grok: Neo4j→JSONB, MVP сужен, ML→LLM, Phase 0 |
| **FINAL** | **2026-03-23** | **Финальная версия перед разработкой. Добавлено: конкурентный ландшафт (AARU, Kimi), decision_model от AARU, hybrid agents (LLM+rules), стратегия OpenClaw 🦞 (обоснование + FocusGroupSession), validation study план, SwarmEngine абстракция (AsyncioEngine→OpenClawEngine), экономика запуска, структура файлов** |
