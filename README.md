# 🧬 Synthetic Focus Group (SFG)

**AI-powered synthetic audience simulation platform**

Тестируйте документы, офферы и рекламные материалы на синтетической аудитории за минуты вместо недель. Получите детальный отчёт с анализом реакций, рисков и рекомендаций.

> 💡 **Получите инсайты за минуты — в сотни раз дешевле традиционной фокус-группы**

---

## 🎯 Что это?

SFG создаёт виртуальную фокус-группу из AI-персон, обогащённых реальными демографическими данными (Росстат). Персоны обсуждают ваш документ в формате раундовой дискуссии, после чего система генерирует аналитический отчёт.

### Ключевые возможности

| Функция | Описание |
|---------|----------|
| 🎭 **Синтетические персоны** | До 30 уникальных агентов с разными характерами, бэкграундом и стилем общения |
| 📊 **Обогащение данными Росстат** | Персоны основаны на реальной демографии РФ |
| 💬 **Раундовая дискуссия** | Агенты обсуждают документ, реагируют друг на друга, меняют мнение |
| 💉 **Модератор-инъекция** | Вбрасывайте вопросы/информацию в ходе дискуссии в реальном времени |
| 📝 **Аналитический отчёт** | Risk Score, Sentiment, Virality, ключевые находки и рекомендации |
| ⚡ **Early Stop** | Автоматическая остановка при стабилизации мнений |
| 🔒 **Локальный деплой** | Данные не уходят за рубеж |

---

## 🏗️ Архитектура

```
┌─────────────────────────────────────────────┐
│                Frontend (SPA)                │
│         HTML/CSS/JS + Chart.js               │
├─────────────────────────────────────────────┤
│              FastAPI Backend                  │
│  ┌─────────┐  ┌──────────┐  ┌────────────┐  │
│  │  Auth   │  │ Projects │  │Simulations │  │
│  │ Router  │  │  Router  │  │  Router    │  │
│  └─────────┘  └──────────┘  └────────────┘  │
├─────────────────────────────────────────────┤
│            Celery Worker (async)              │
│  Extract → Personas → Simulate → Analyze     │
│                    → Report                   │
├──────────┬───────────┬──────────────────────┤
│ Postgres │   Redis   │   MiniMax LLM API    │
│  (data)  │  (queue)  │  (M2.7 / M2.5)      │
└──────────┴───────────┴──────────────────────┘
```

### Технологический стек

- **Backend**: FastAPI + SQLAlchemy (async) + Pydantic v2
- **Task Queue**: Celery + Redis
- **Database**: PostgreSQL 16
- **LLM**: MiniMax M2.7 (через OpenAI-compatible API)
- **Frontend**: Vanilla HTML/CSS/JS + Chart.js для визуализации
- **Deploy**: Docker Compose

---

## 🚀 Быстрый старт

### Предварительные требования

- Docker и Docker Compose
- API-ключ MiniMax (получить на [minimaxi.com](https://www.minimaxi.com))

### 1. Клонируйте репозиторий

```bash
git clone https://github.com/asw84/synthetic_focus_group.git
cd synthetic_focus_group
```

### 2. Настройте переменные окружения

```bash
cp .env.example .env
# Отредактируйте .env — как минимум укажите MINIMAX_API_KEY
```

**Пример `.env`:**

```env
# Database (Docker internal)
DATABASE_URL=postgresql+asyncpg://sfg:sfg@postgres:5432/sfg

# Redis (Docker internal)
REDIS_URL=redis://redis:6379/0

# JWT
JWT_SECRET=your-secure-secret-key

# LLM — MiniMax API
MINIMAX_API_KEY=sk-api-YOUR-KEY-HERE
AGENT_LLM=minimax/MiniMax-M2.7
REPORT_LLM=minimax/MiniMax-M2.7

# Simulation defaults
MAX_AGENTS=30
MAX_ROUNDS=10
SILENT_RATIO=0.3
```

### 3. Запустите

```bash
docker compose up -d --build
```

Приложение будет доступно по адресу: `http://localhost:8010`

---

## 📚 API Reference

**Base URL**: `http://localhost:8010/api`  
**Документация**: `http://localhost:8010/docs` (Swagger UI)

### Аутентификация

| Метод | Endpoint | Описание |
|-------|----------|----------|
| `POST` | `/api/auth/register` | Регистрация |
| `POST` | `/api/auth/login` | Вход → JWT токен |

### Проекты

| Метод | Endpoint | Описание |
|-------|----------|----------|
| `POST` | `/api/projects` | Создать проект |
| `GET` | `/api/projects` | Список проектов |
| `POST` | `/api/projects/{id}/upload` | Загрузить документ (PDF/TXT) |
| `POST` | `/api/projects/{id}/simulate` | Запустить симуляцию |

### Симуляции

| Метод | Endpoint | Описание |
|-------|----------|----------|
| `GET` | `/api/simulations/{id}/status` | Статус симуляции |
| `GET` | `/api/simulations/{id}` | Детали симуляции |
| `GET` | `/api/simulations/{id}/agents` | Список персон |
| `GET` | `/api/simulations/{id}/actions` | Все действия/реплики |
| `GET` | `/api/simulations/{id}/report` | Аналитический отчёт |
| `POST` | `/api/simulations/{id}/inject` | Модератор-инъекция |

### Пример: запуск симуляции

```bash
# 1. Регистрация
curl -X POST http://localhost:8010/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "secret123"}'

# 2. Логин
TOKEN=$(curl -s -X POST http://localhost:8010/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "secret123"}' \
  | jq -r '.access_token')

# 3. Создать проект
PROJECT_ID=$(curl -s -X POST http://localhost:8010/api/projects \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "Тест оффера"}' \
  | jq -r '.id')

# 4. Загрузить документ
curl -X POST "http://localhost:8010/api/projects/$PROJECT_ID/upload" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@my_document.pdf"

# 5. Запустить симуляцию
curl -X POST "http://localhost:8010/api/projects/$PROJECT_ID/simulate" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "config": {
      "max_agents": 15,
      "max_rounds": 5,
      "audience": {
        "region": "Москва",
        "age_min": 25,
        "age_max": 45,
        "income_level": "high"
      }
    }
  }'
```

### Пример: модератор-инъекция

```bash
# Вбросить вопрос в завершённую симуляцию
curl -X POST "http://localhost:8010/api/simulations/$SIM_ID/inject" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "А что если цена будет на 30% выше?",
    "additional_rounds": 3
  }'
```

---

## 🧩 Пайплайн симуляции

```
1. 📄 EXTRACT    — Извлечение ключевых сущностей из документа (LLM)
2. 👥 PERSONAS   — Генерация профилей персон на основе сущностей + демографии
3. 💬 SIMULATE   — Раундовая дискуссия (параллельные LLM-вызовы)
4. 📊 ANALYZE    — Анализ сентимента, рисков, виральности
5. 📝 REPORT     — Генерация Markdown-отчёта с визуализацией
```

### Настройка аудитории

```json
{
  "audience": {
    "age_min": 18,
    "age_max": 65,
    "region": "Россия",
    "income_level": "mixed",
    "language": "ru",
    "custom_context": "tech-savvy early adopters"
  }
}
```

---

## 📈 Отчёт включает

- **Risk Score** (0–1) — оценка рисков запуска
- **Sentiment Average** (-1 to +1) — общий тон реакций
- **Virality Score** (0–1) — потенциал виральности
- **Controversy Score** (0–1) — степень разногласий
- **Key Findings** — ключевые инсайты
- **Recommendations** — рекомендации по улучшению

---

## 🛠️ Разработка

### Локальный запуск без Docker

```bash
cd backend

# Установка зависимостей
pip install -e .

# Запуск PostgreSQL и Redis (вручную или через docker)
docker compose up postgres redis -d

# Запуск backend
uvicorn app.main:app --reload --port 8000

# Запуск Celery worker (в отдельном терминале)
celery -A app.tasks:celery_app worker --loglevel=info --concurrency=2
```

### Структура проекта

```
synthetic_focus_group/
├── docker-compose.yml        # Оркестрация контейнеров
├── .env                      # Переменные окружения (не в git!)
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml        # Python-зависимости
│   ├── app/
│   │   ├── main.py           # FastAPI entry point
│   │   ├── config.py         # Pydantic Settings
│   │   ├── database.py       # SQLAlchemy async engine
│   │   ├── models.py         # ORM-модели (User, Project, Simulation, etc.)
│   │   ├── schemas.py        # Pydantic schemas
│   │   ├── auth.py           # JWT auth
│   │   ├── llm.py            # LLM wrapper (httpx → MiniMax API)
│   │   ├── tasks.py          # Celery tasks (pipeline)
│   │   ├── routers/
│   │   │   ├── auth.py       # /api/auth/*
│   │   │   ├── projects.py   # /api/projects/*
│   │   │   └── simulations.py # /api/simulations/*
│   │   └── services/
│   │       ├── engine.py     # SwarmEngine (asyncio-based simulation)
│   │       ├── ingestion.py  # Document entity extraction
│   │       ├── personas.py   # Persona generation
│   │       ├── analysis.py   # Discussion analysis
│   │       └── report.py     # Report generation
│   └── static/               # Frontend SPA
│       ├── index.html
│       ├── app.js
│       ├── viz.js            # Chart.js visualizations
│       └── style.css
└── benchmarks/               # Performance tests
```

---

## 🔒 Безопасность

- JWT-аутентификация для всех API-эндпоинтов
- Пароли хешируются через bcrypt
- API-ключи хранятся в `.env` (не попадают в git)
- Локальный деплой — данные не покидают инфраструктуру

---

## 📊 Стоимость

Стоимость сессии зависит от количества агентов и раундов обсуждения. Благодаря использованию LLM, себестоимость запуска **в сотни раз ниже** традиционной фокус-группы.

| Параметр | Значение |
|----------|----------|
| Агенты | до 30 |
| Раунды | до 12 (с Early Stop) |
| Результат | DOCX-отчёт с метриками |
| **Экономия** | **до 99% vs традиционная фокус-группа** |

---

## 🗺️ Roadmap

- [x] MVP: базовая симуляция + отчёт
- [x] Модератор-инъекция (real-time вмешательство)
- [x] UI с визуализацией дискуссии
- [x] Настройка аудитории (регион, возраст, доход)
- [ ] Интеграция с Росстат API
- [ ] A/B-тестирование документов
- [ ] Multi-LLM support (OpenAI, Anthropic, Gemini)
- [ ] Webhook-интеграции
- [ ] White-label API для агентств
- [ ] Telegram-бот для быстрого тестирования

---

## 📄 Лицензия

Proprietary. © 2026 SFG Team.

---

## 🤝 Контакты

- GitHub: [@asw84](https://github.com/asw84)
- Демо: [https://sfg.tgposter.ru](https://sfg.tgposter.ru)
