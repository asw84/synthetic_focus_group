# 🔍 Конкурентный анализ: AARU AI

> **Дата исследования:** 2026-03-23  
> **Источники:** aaru.com, EY validation study, Semafor, AICerts, Accenture press  
> **Цель:** Понять как работает AARU, чтобы определить наши отличия

---

## 1. Что такое AARU

**AARU** — AI-платформа для синтетических исследований. Основана в 2024 году
(Cameron Fink, Ned Koh, John Kessler). Валюация ~$1B (Series A), ARR < $10M.

**Продукт: Lumen** — движок синтетической симуляции популяций.

**Позиционирование:** "Prediction engine" — предсказание поведения популяций.

**Партнёры:**
- **Accenture Ventures** — инвестор + интеграция Lumen в Accenture Song
- **EY** — validation study, Global Wealth Report
- **IPG (Interpublic Group)** — "Simulation Studio" для клиентов

---

## 2. Как работает AARU (техническая архитектура)

### 2.1 Создание синтетической популяции

```
Real-World Data Sources:
  ├── Census data (демография, география)
  ├── Financial institutions data (поведение, транзакции)
  ├── Social media sentiment data
  ├── Proprietary datasets
  └── Public behavioral datasets
        │
        ▼
┌─────────────────────────────────────────┐
│        Agent Generation Engine          │
│                                         │
│  Каждый агент получает:                 │
│  • Demographics (возраст, пол, доход)   │
│  • Psychographics (ценности, интересы)  │
│  • Behavioral patterns (покупки, медиа) │
│  • 100+ personality traits              │
│  • Media consumption model              │
│  • Decision-making architecture         │
└─────────────────────────────────────────┘
```

> 🔑 **Ключевое отличие от нашего подхода:**
> AARU строит агентов на **real-world data** (перепись, финансовые данные,
> соц.сети). Мы генерируем агентов **из контекста документа клиента** (LLM).
> У AARU — "ground truth training". У нас — "context-driven generation".

### 2.2 Multi-Agent Simulation

```
Agent Population (1000s-100,000s agents)
  │
  ├── LLM-powered behavioral architecture
  │   (не просто "ответь на вопрос", а "смоделируй решение")
  │
  ├── Hybrid: LLM agents + rule-based agents
  │   (часть агентов на правилах, часть на LLM)
  │
  ├── Agents "сёрфят интернет" — обновляют свои предпочтения
  │   (динамическая адаптация, не статичные профили)
  │
  ├── Customizable scenarios:
  │   ├── Гипотетические новости
  │   ├── Маркетинговые кампании
  │   ├── Варианты продуктов
  │   ├── Политические сценарии
  │   └── Policy proposals
  │
  └── → Population-level outcomes + behavior patterns
```

### 2.3 Валидация (EY Study, August 2025)

| Метрика | Результат |
|---------|-----------|
| Задача | Воспроизвести EY Global Wealth Survey (3,600 инвесторов, 30+ рынков) |
| Время оригинала | 6 месяцев |
| Время AARU | **1 день** |
| Median Spearman Correlation | **0.90** (53 single-select вопроса) |
| RMSE | 7.1 percentage points |
| Euclidean distance | 12.9 |

**Где AARU оказался ТОЧНЕЕ реального опроса:**

| Вопрос | Реальный опрос | AARU | Реальность |
|--------|:--------------:|:----:|:----------:|
| Наследники сохранят финансового советника | 82% | 43% | **20-30%** ✅ |
| Предпочтение единого провайдера | 69% | 37% | **33%** ✅ |

> 💡 AARU утверждает, что их модель "раздевает" bias:
> social desirability, survey fatigue, hypothetical thinking.
> Люди говорят одно, делают другое. AI моделирует что ДЕЛАЮТ.

**Где были расхождения:**
- Inheritance planning: корреляция **−37.82%** (!)
- Recommendation likelihood: слабая корреляция
- Portfolio review frequency: отклонение

---

## 3. Ценообразование AARU

| Параметр | Значение |
|----------|----------|
| Модель | Enterprise only |
| Публичный прайс | НЕТ (custom pricing) |
| Оценочная стоимость | **$50K+ за проект** (enterprise contracts) |
| Целевые клиенты | Fortune 500, Big 4, политические кампании |
| Партнёрская модель | Через Accenture Song, EY, IPG |

---

## 4. Прямые конкуренты AARU (и наши)

| Компания | Подход | Цена | Отличие |
|----------|--------|:----:|---------|
| **AARU** | Multi-agent, ground-truth, 100K+ agents | $50K+ | Enterprise, настоящие данные |
| **CulturePulse** | Social simulation | ??? | Культурные тренды |
| **Simile** | Social simulation | ??? | Социальная динамика |
| **Ditto** | Synthetic personas, population data | ??? | Опросы без рекрутинга |
| **Evidenza** | AI-синт. интервью | ??? | Cost-effective research |
| **Keplar** | AI-driven consumer insights | ??? | Product preferences |
| **Listen Labs** | AI queries to humans | ??? | Human-in-the-loop |
| **Panoplai** | AI-augmented respondents | ??? | Validated synthetic samples |
| **🔥 Мы** | **Multi-agent, context-driven, SMB** | **$49-99** | **Быстро, дёшево, фокус на PR/маркетинг** |

---

## 5. AARU vs Наш продукт: ключевые отличия

| Аспект | AARU | Мы (SFG) |
|--------|------|----------|
| **Сегмент** | Enterprise ($50K+) | **SMB ($49-99)** |
| **Данные агентов** | Census + финансы + соц.сети (ground truth) | **Контекст документа клиента** (LLM-generated) |
| **Кол-во агентов** | 1,000 — 100,000 | **20-50** (MVP) |
| **Валидация** | Через реальные данные | Через качество дискуссии |
| **Позиционирование** | "Prediction engine" | **"Фокус-группа тестирования"** |
| **Точность** | ~90% корреляция с реальностью | Не предсказываем — тестируем |
| **Time to value** | Дни (с онбордингом — недели) | **5 минут** |
| **Клиентская работа** | Account managers, custom setup | **Self-service SaaS** |
| **Партнёры** | Accenture, EY, IPG | Indie / direct sales |

---

## 6. Что у AARU можно украсть (идеи, не код)

### 6.1 "Ground Truth Training"
AARU тренирует агентов на реальных данных. Мы можем **не тренировать**,
но **валидировать**: прогнать 3-5 публичных кейсов, где результат известен,
и показать корреляцию в маркетинге.

### 6.2 "Behavioral Architecture" вместо "Personality"
AARU: агенты не просто "скептичный журналист", а имеют **модель принятия решений**
(evaluate options → weigh trade-offs → form opinion → choose).
Мы можем добавить это в system prompt:
```
Ты не просто реагируешь. Ты:
1. Оцениваешь варианты
2. Взвешиваешь за и против  
3. Формируешь мнение
4. Принимаешь решение (действие)
Объясни свою логику на каждом шаге.
```

### 6.3 "What people DO vs what they SAY"
Мощный маркетинговый посыл AARU. Мы можем использовать в своём питче:
> "Наши синтетические агенты не страдают от survey bias,
> social desirability и hypothetical thinking."

### 6.4 Hybrid agents (LLM + rules)
Не все агенты должны быть LLM-driven. Часть может работать на правилах
(дешевле, быстрее, предсказуемее). Например:
- "Passive observer" → rule-based (молчит, считает лайки)
- "Active debater" → LLM-powered (спорит, аргументирует)

### 6.5 Validation narrative
AARU продают через **validation study** (EY). Нам нужен свой:
- Взять 3-5 публичных PR-кризисов с известным исходом
- Прогнать через нашу систему
- Показать, что наша система предсказала реальную реакцию
- Опубликовать как case study

---

## 7. Наше конкурентное преимущество

### Почему клиент выберет НАС, а не AARU:

1. **Цена:** $49 vs $50,000. Это x1000 разница.
2. **Скорость:** 5 минут vs дни/недели с онбордингом.
3. **Self-service:** Не нужен account manager. Загрузил → получил.
4. **Нишевость:** Мы для PR-агентств и маркетологов, не для Fortune 500.
5. **Простота:** Не нужно уметь в data science. Загрузил пресс-релиз → отчёт.

### Где AARU объективно лучше:

1. **Точность:** Ground truth training > LLM-generated personas.
2. **Масштаб:** 100K агентов > 50 агентов.
3. **Доверие:** EY validation study, Accenture backing.
4. **Данные:** Census + proprietary > только LLM-контекст.

### Стратегический вывод:

> **Мы НЕ конкурируем с AARU напрямую.**
> AARU — это BMW 7 Series для корпоратов.
> Мы — это электросамокат для SMB: быстро, дёшево, по делу.
> Разные рынки, разные клиенты, разные ценности.

---

## 8. Риски от AARU

| Риск | Вероятность | Митигация |
|------|:-----------:|-----------|
| AARU запустит SMB-план | Средняя | Мы уже будем в рынке. Lock-in через OpenClaw community |
| AARU покажет что "дешёвая синтетика" = плохо | Средняя | Позиционировать как "тестирование", не "prediction" |
| Клиенты будут сравнивать точность | Высокая | Свой validation study на публичных кейсах |
| AARU станет стандартом enterprise | Высокая | Нам не нужен enterprise. SMB = наш рынок |
