# SFG — Synthetic Focus Group: Статус разработки

> Последнее обновление: **24.03.2026, 11:57**

## 🏗️ Архитектура платформы

```
Frontend (Vanilla JS)  →  FastAPI Backend  →  Celery Worker  →  MiniMax M2.7 LLM
     index.html              main.py           tasks.py          (via LiteLLM)
     app.js                  routers/          engine.py
     viz.js ← NEW            services/
     style.css          PostgreSQL + Redis
```

---

## ✅ Реализовано (MVP)

### Ядро (было до этой сессии)
- [x] Авторизация (JWT, register/login)
- [x] Проекты (CRUD, загрузка документов)
- [x] Entity extraction из документов
- [x] Генерация персон с обогащением данными (Росстат)
- [x] Симуляция: multi-round дискуссия (до 12 раундов, до 40 агентов)
- [x] Sentiment-based early stopping
- [x] Анализ дискуссии (risk, sentiment, virality, controversy)
- [x] Генерация отчётов (markdown)
- [x] Docker-compose (backend, worker, postgres, redis)
- [x] Настройка аудитории (регион, возраст, доход)

### 📊 Визуализация (NEW — эта сессия)
- [x] **Sentiment Timeline** — анимированный Canvas-график:
  - 3 линии (позитив/негатив/нейтрал) с gradient fill
  - Glow-эффект, easeOutCubic анимация
  - Тултипы при hover (% по сентименту)
  - Автоматическая легенда
- [x] **Interaction Graph** — force-directed network:
  - Узлы = агенты, размер ∝ количеству сообщений
  - Цвет по stance (зелёный=За, красный=Против, синий=Нейтральный)
  - Radial gradient + glow на узлах
  - Curved edges, толщина ∝ частоте взаимодействий
  - Тултипы с деталями (имя, роль, stance, сообщения, связи)
- [x] DPR-aware canvas (чёткий на Retina)
- [x] Responsive (мобильная адаптация)
- [x] Glassmorphism tooltip
- [x] Вкладка "📊 Визуализация" между Отчёт и Агенты
- [x] Re-render при переключении вкладок

**Файлы:** [viz.js](file:///d:/new_idea/synthetic_focus_group/backend/static/viz.js) (новый), [index.html](file:///d:/new_idea/synthetic_focus_group/backend/static/index.html) (обновлён), [style.css](file:///d:/new_idea/synthetic_focus_group/backend/static/style.css) (обновлён), [app.js](file:///d:/new_idea/synthetic_focus_group/backend/static/app.js) (обновлён)

### 💡 Injection / "Вмешаться в дискуссию" (NEW — эта сессия)
- [x] **Engine**: [continue_with_injection()](file:///d:/new_idea/synthetic_focus_group/backend/app/services/engine.py#204-272) метод + `INJECTION_PROMPT`
  - Восстанавливает shared_feed из существующих actions
  - Инжектирует сообщение модератора
  - Запускает N дополнительных раундов
  - Все LLM-агенты реагируют на новый контекст
- [x] **Celery task**: [inject_message](file:///d:/new_idea/synthetic_focus_group/backend/app/tasks.py#236-240) — полный pipeline:
  - Загрузка simulation + agents + actions из БД
  - Запуск injection engine
  - Сохранение новых actions
  - Пересчёт анализа на ALL actions (old + new)
  - Перегенерация отчёта
- [x] **API**: `POST /api/simulations/{id}/inject`
  - Валидация (только completed симуляции)
  - Dispatch Celery task
  - Schema: [InjectRequest(message, additional_rounds=3)](file:///d:/new_idea/synthetic_focus_group/backend/app/schemas.py#69-72)
- [x] **Frontend**: форма с gold-акцентом
  - Input + кнопка "⚡ Отправить"
  - Enter-to-send
  - Polling статуса (каждые 3 сек)
  - Auto-refresh результатов после завершения
  - Error handling
- [x] **CSS**: Injection сообщения с жёлтой подсветкой
- [x] **UX**: Золотой accent, gradient border-top, glassmorphism

**Результат тестирования injection:**

| Метрика | До injection | После "Снизить цену до 25К?" | Δ |
|---------|-------------|-------------------------------|---|
| Risk | 0.35 | 0.72 | +106% 🔺 |
| Sentiment | 0.05 | -0.31 | Скепсис 🔻 |
| Controversy | 0.42 | 0.58 | +38% 🔺 |
| Раундов | 9 | 12 | +3 |

### 🐛 Баг-фиксы (эта сессия)
- [x] **Content-Type fix**: `body: JSON.stringify()` → `json: {...}` в injection handler
- [x] **Round counter fix**: `on_round_complete` callback обновляет `sim.total_rounds` в БД после каждого раунда (было всегда "Раунд 0")
- [x] **Error display fix**: `[object Object]` → правильный `err.detail`

---

## 🔍 Конкурентный анализ

### vs SYMAR.ai
Подробный анализ: [COMPETITOR_SYMAR.md](file:///d:/new_idea/synthetic_focus_group/COMPETITOR_SYMAR.md)

| Возможность | SYMAR | SFG | Преимущество |
|-------------|-------|-----|-------------|
| Synthetic Memory | ✅ Static | ✅ Dynamic (Injection!) | **SFG** |
| Визуализация | ❌ Нет | ✅ Timeline + Graph | **SFG** |
| Макс. агентов | 3-10 | 30-40 | **SFG** |
| Вмешательство в дискуссию | ❌ Нет | ✅ Live injection | **SFG** |
| Русская локализация | ❌ English only | ✅ Полная | **SFG** |
| Модули (Survey, Interview...) | ✅ 8 модулей | ❌ 1 (Focus Group) | **SYMAR** |
| Ценообразование | Credits ($15+) | Subscription | **SFG** |

### Ключевые дифференциаторы SFG:
1. **Dynamic Context Injection** — ни SYMAR, ни ChatGPT не могут
2. **WOW-визуализация** — нет у SYMAR
3. **Масштаб** — 30-40 агентов vs 3-10
4. **Русский рынок** — нет прямого конкурента

---

## 📁 Изменённые файлы (эта сессия)

### Новые файлы:
- [backend/static/viz.js](file:///d:/new_idea/synthetic_focus_group/backend/static/viz.js) — визуализация (Canvas API)
- [.env](file:///d:/new_idea/synthetic_focus_group/.env) — environment variables
- [test_doc.txt](file:///d:/new_idea/synthetic_focus_group/test_doc.txt) — тестовый документ
- [COMPETITOR_SYMAR.md](file:///d:/new_idea/synthetic_focus_group/COMPETITOR_SYMAR.md) — конкурентный анализ

### Обновлённые файлы:
- [backend/static/index.html](file:///d:/new_idea/synthetic_focus_group/backend/static/index.html) — вкладка визуализации, canvas, injection form
- [backend/static/style.css](file:///d:/new_idea/synthetic_focus_group/backend/static/style.css) — viz styles, injection styles, tooltip
- [backend/static/app.js](file:///d:/new_idea/synthetic_focus_group/backend/static/app.js) — viz integration, injection handler, tab re-render
- [backend/app/services/engine.py](file:///d:/new_idea/synthetic_focus_group/backend/app/services/engine.py) — `INJECTION_PROMPT`, [continue_with_injection()](file:///d:/new_idea/synthetic_focus_group/backend/app/services/engine.py#204-272), [_agent_act_injection()](file:///d:/new_idea/synthetic_focus_group/backend/app/services/engine.py#273-331)
- [backend/app/tasks.py](file:///d:/new_idea/synthetic_focus_group/backend/app/tasks.py) — [inject_message](file:///d:/new_idea/synthetic_focus_group/backend/app/tasks.py#236-240) task, [_run_injection()](file:///d:/new_idea/synthetic_focus_group/backend/app/tasks.py#242-421), `on_round_complete` callback
- [backend/app/routers/simulations.py](file:///d:/new_idea/synthetic_focus_group/backend/app/routers/simulations.py) — `POST /inject` endpoint, injection action_type handling
- [backend/app/schemas.py](file:///d:/new_idea/synthetic_focus_group/backend/app/schemas.py) — [InjectRequest](file:///d:/new_idea/synthetic_focus_group/backend/app/schemas.py#69-72) schema

---

## 🎯 Следующие шаги (приоритет)

### Фаза 2: Усиление MVP
1. **Synthetic Memory v2** — сохранение контекста между симуляциями (longitudinal)
2. **Сравнительный A/B** — запуск двух симуляций на один документ с разными аудиториями
3. **Экспорт** — PDF/DOCX отчёты
4. **Шаблоны аудиторий** — "Москва IT", "Регионы 35+", "B2B Enterprise"

### Фаза 3: Монетизация
5. **Subscription billing** — Stripe/ЮKassa
6. **Landing page** — маркетинговый сайт
7. **Демо-режим** — без регистрации, 5 агентов, 3 раунда

### Технический долг
8. Имена агентов отображаются как "Person 1" → нужно показывать реальные имена из БД
9. JSON-фрагменты в контенте сообщений → нужен лучший parsing
10. Оптимизация force-directed layout для 30+ узлов
