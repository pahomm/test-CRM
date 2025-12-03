# Mini-CRM: Система распределения лидов

Мини-CRM система для автоматического распределения лидов между операторами на основе источников обращений (ботов). Система учитывает загрузку операторов, их компетенции по разным источникам и автоматически назначает оператора при поступлении нового обращения.

## Описание

Система реализует алгоритм взвешенного случайного распределения обращений между операторами с учетом:
- Активности оператора
- Текущей загрузки оператора
- Лимита нагрузки оператора
- Весов операторов для конкретных источников

## Технологический стек

- **Python 3.11+**
- **FastAPI** - современный веб-фреймворк для создания API
- **SQLAlchemy** - ORM для работы с базой данных
- **SQLite** - легковесная база данных
- **Pydantic** - валидация данных
- **Uvicorn** - ASGI сервер

## Модель данных

### Диаграмма связей

```
┌─────────────┐         ┌──────────────────┐         ┌─────────────┐
│  Operator   │────────▶│ OperatorSource   │◀────────│   Source    │
│             │ 1     * │                  │ *     1 │             │
│ - id        │         │ - id             │         │ - id        │
│ - name      │         │ - operator_id    │         │ - name      │
│ - is_active │         │ - source_id      │         │ - external_id│
│ - max_load  │         │ - weight         │         └─────────────┘
│ - current_  │         └──────────────────┘                │
│   load      │                                              │
└─────────────┘                                              │
       │                                                     │
       │ 1                                                   │ 1
       │                                                     │
       │                  ┌─────────────┐                   │
       │                  │   Request   │                   │
       └─────────────────▶│             │◀──────────────────┘
                        * │ - id        │ *
                          │ - lead_id   │
                          │ - source_id │           ┌─────────────┐
                          │ - operator_id│          │    Lead     │
                          │ - status    │◀──────────│             │
                          │ - created_at│ *       1 │ - id        │
                          │ - additional│           │ - external_id│
                          │   _data     │           │ - contact_  │
                          └─────────────┘           │   info      │
                                                    └─────────────┘
```

### Основные сущности

#### 1. Operator (Оператор)
Сотрудник, обрабатывающий обращения лидов.

**Поля:**
- `id` (Integer, PK) - уникальный идентификатор
- `name` (String) - имя оператора
- `is_active` (Boolean) - флаг активности (может ли получать новые обращения)
- `max_load` (Integer) - максимальное количество активных обращений
- `current_load` (Integer) - текущее количество активных обращений

**Связи:**
- Один оператор может иметь много назначений на источники (OperatorSource)
- Один оператор может обрабатывать много обращений (Request)

#### 2. Source (Источник)
Канал обращения (бот), через который лиды связываются с системой.

**Поля:**
- `id` (Integer, PK) - уникальный идентификатор
- `name` (String) - название источника
- `external_id` (String, Unique) - внешний идентификатор источника

**Связи:**
- Один источник может иметь много назначений операторов (OperatorSource)
- Один источник может получать много обращений (Request)

#### 3. Lead (Лид)
Конечный клиент, который может обращаться через разные источники.

**Поля:**
- `id` (Integer, PK) - уникальный идентификатор
- `external_id` (String, Unique) - внешний идентификатор лида (используется для идентификации)
- `contact_info` (Text, nullable) - дополнительная контактная информация

**Связи:**
- Один лид может создавать много обращений (Request)

#### 4. OperatorSource (Назначение)
Связь оператора с источником, определяющая распределение трафика.

**Поля:**
- `id` (Integer, PK) - уникальный идентификатор
- `operator_id` (Integer, FK) - ссылка на оператора
- `source_id` (Integer, FK) - ссылка на источник
- `weight` (Integer) - вес оператора для данного источника (целое число > 0)

**Ограничения:**
- Уникальная пара (operator_id, source_id) - один оператор может быть назначен на источник только один раз

**Связи:**
- Принадлежит одному оператору (Operator)
- Принадлежит одному источнику (Source)

#### 5. Request (Обращение)
Конкретный факт контакта лида через определенный источник.

**Поля:**
- `id` (Integer, PK) - уникальный идентификатор
- `lead_id` (Integer, FK) - ссылка на лида
- `source_id` (Integer, FK) - ссылка на источник
- `operator_id` (Integer, FK, nullable) - ссылка на оператора (может быть NULL, если нет доступных операторов)
- `status` (String) - статус обращения ('open' или 'closed')
- `created_at` (DateTime) - время создания обращения
- `additional_data` (Text, nullable) - дополнительные данные обращения

**Связи:**
- Принадлежит одному лиду (Lead)
- Принадлежит одному источнику (Source)
- Может быть назначено одному оператору (Operator) или не назначено никому

## Алгоритм распределения

Система использует алгоритм взвешенного случайного распределения для автоматического назначения операторов на входящие обращения.

### Подробное описание алгоритма

#### Шаг 1: Идентификация лида
При поступлении обращения система проверяет, существует ли лид с указанным `external_id`:
- Если лид существует - используется существующая запись
- Если лид не существует - создается новая запись с указанным `external_id` и `contact_info`

Это позволяет связывать обращения из разных источников с одним клиентом.

#### Шаг 2: Поиск источника
Система находит источник по `external_id`. Если источник не найден, возвращается ошибка 404.

#### Шаг 3: Фильтрация доступных операторов
Система выбирает операторов, которые могут обработать обращение:

**Критерии фильтрации:**
1. Оператор должен быть назначен на данный источник (существует запись в OperatorSource)
2. Оператор должен быть активен (`is_active = true`)
3. Текущая нагрузка оператора должна быть меньше лимита (`current_load < max_load`)

**SQL запрос (концептуально):**
```sql
SELECT operator, weight 
FROM operator_source 
JOIN operator ON operator_source.operator_id = operator.id
WHERE operator_source.source_id = :source_id
  AND operator.is_active = true
  AND operator.current_load < operator.max_load
```

#### Шаг 4: Взвешенный случайный выбор
Если есть доступные операторы, система выбирает одного из них с вероятностью, пропорциональной весу.

**Алгоритм:**
1. Вычисляется сумма весов всех доступных операторов: `total_weight = sum(weights)`
2. Генерируется случайное число в диапазоне [0, total_weight): `rand_value = random(0, total_weight)`
3. Операторы перебираются с накоплением весов:
   ```
   cumulative = 0
   for each (operator, weight):
       cumulative += weight
       if rand_value < cumulative:
           return operator
   ```

**Пример:**
- Оператор A: вес 3
- Оператор B: вес 2
- Оператор C: вес 5
- Общий вес: 10

Вероятности выбора:
- Оператор A: 30% (3/10)
- Оператор B: 20% (2/10)
- Оператор C: 50% (5/10)

#### Шаг 5: Создание обращения
Создается новая запись Request со следующими параметрами:
- `lead_id` - идентификатор лида (из шага 1)
- `source_id` - идентификатор источника (из шага 2)
- `operator_id` - идентификатор выбранного оператора (из шага 4) или NULL
- `status` - 'open'
- `created_at` - текущее время
- `additional_data` - дополнительные данные из запроса

#### Шаг 6: Обновление нагрузки
Если оператор был назначен, его `current_load` увеличивается на 1:
```python
operator.current_load += 1
```

#### Шаг 7: Обработка отсутствия операторов
Если на шаге 3 не найдено ни одного доступного оператора:
- Обращение создается со статусом 'open' и `operator_id = NULL`
- В ответе API возвращается предупреждение: `"No available operators for this source"`
- HTTP статус: 201 Created (обращение создано успешно, но без оператора)

### Освобождение нагрузки
При закрытии обращения (изменение статуса на 'closed'):
1. Проверяется, что обращение имело назначенного оператора
2. `current_load` оператора уменьшается на 1
3. Оператор становится доступным для новых обращений (если `current_load < max_load`)

### Особенности алгоритма

**Преимущества:**
- Гибкое распределение нагрузки через настройку весов
- Автоматическая балансировка с учетом текущей загрузки
- Возможность временно отключать операторов без удаления настроек
- Поддержка разных компетенций операторов для разных источников

**Гарантии:**
- Оператор никогда не получит больше обращений, чем его `max_load`
- Неактивные операторы не получают новые обращения
- Обращения всегда создаются, даже если нет доступных операторов

## Установка и запуск

### Требования

- Python 3.11 или выше
- pip (менеджер пакетов Python)

### Шаг 1: Клонирование репозитория

```bash
git clone https://github.com/pahomm/test-CRM.git
cd test-CRM
```

### Шаг 2: Создание виртуального окружения

#### Windows (CMD)
```cmd
python -m venv venv
venv\Scripts\activate
```

#### Windows (PowerShell)
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

#### Linux/macOS
```bash
python -m venv venv
source venv/bin/activate
```

### Шаг 3: Установка зависимостей

```bash
pip install -r requirements.txt
```

### Шаг 4: Запуск приложения

```bash
uvicorn app.main:app --reload
```

Приложение будет доступно по адресу: `http://localhost:8000`

### Шаг 5: Доступ к документации API

После запуска приложения откройте в браузере:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Шаг 6: Тестирование через Swagger UI

Swagger UI предоставляет интерактивный интерфейс для тестирования всех API endpoints:

1. Откройте http://localhost:8000/docs в браузере
2. Вы увидите список всех доступных endpoints, сгруппированных по категориям:
   - **operators** - управление операторами
   - **sources** - управление источниками
   - **assignments** - назначения операторов на источники
   - **requests** - создание и управление обращениями
   - **leads** - просмотр лидов
   - **stats** - статистика распределения

3. Для тестирования endpoint:
   - Нажмите на нужный endpoint, чтобы развернуть его
   - Нажмите кнопку "Try it out"
   - Заполните необходимые параметры в форме
   - Нажмите "Execute"
   - Просмотрите ответ сервера в разделе "Response"

4. Рекомендуемая последовательность тестирования:
   - Создайте оператора через `POST /api/operators`
   - Создайте источник через `POST /api/sources`
   - Назначьте оператора на источник через `POST /api/assignments`
   - Создайте обращение через `POST /api/requests` и убедитесь, что оператор назначен автоматически
   - Проверьте статистику через `GET /api/stats/distribution`

## API Endpoints

### Операторы
- `POST /api/operators` - создание оператора
- `GET /api/operators` - список операторов
- `PATCH /api/operators/{id}` - обновление оператора

### Источники
- `POST /api/sources` - создание источника
- `GET /api/sources` - список источников

### Назначения
- `POST /api/assignments` - назначение оператора на источник
- `PUT /api/assignments/{id}` - обновление веса
- `DELETE /api/assignments/{id}` - удаление назначения
- `GET /api/sources/{id}/assignments` - назначения источника

### Обращения
- `POST /api/requests` - создание обращения (с автоматическим распределением)
- `PATCH /api/requests/{id}` - обновление статуса
- `GET /api/requests` - список обращений с фильтрами

### Лиды
- `GET /api/leads` - список лидов
- `GET /api/leads/{id}/requests` - обращения лида

### Статистика
- `GET /api/stats/distribution` - статистика распределения

## Примеры использования API

### Полный сценарий настройки системы

#### 1. Создание операторов

```bash
# Создание первого оператора
curl -X POST "http://localhost:8000/api/operators" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Иван Иванов",
    "is_active": true,
    "max_load": 10
  }'

# Ответ:
# {
#   "id": 1,
#   "name": "Иван Иванов",
#   "is_active": true,
#   "max_load": 10,
#   "current_load": 0
# }

# Создание второго оператора
curl -X POST "http://localhost:8000/api/operators" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Мария Петрова",
    "is_active": true,
    "max_load": 15
  }'
```

#### 2. Создание источников

```bash
# Создание Telegram бота
curl -X POST "http://localhost:8000/api/sources" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Telegram Bot",
    "external_id": "telegram_bot_1"
  }'

# Ответ:
# {
#   "id": 1,
#   "name": "Telegram Bot",
#   "external_id": "telegram_bot_1"
# }

# Создание WhatsApp бота
curl -X POST "http://localhost:8000/api/sources" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "WhatsApp Bot",
    "external_id": "whatsapp_bot_1"
  }'
```

#### 3. Назначение операторов на источники с весами

```bash
# Назначение Ивана на Telegram с весом 3
curl -X POST "http://localhost:8000/api/assignments" \
  -H "Content-Type: application/json" \
  -d '{
    "operator_id": 1,
    "source_id": 1,
    "weight": 3
  }'

# Ответ:
# {
#   "id": 1,
#   "operator_id": 1,
#   "source_id": 1,
#   "weight": 3
# }

# Назначение Марии на Telegram с весом 7
curl -X POST "http://localhost:8000/api/assignments" \
  -H "Content-Type: application/json" \
  -d '{
    "operator_id": 2,
    "source_id": 1,
    "weight": 7
  }'

# Теперь Мария будет получать 70% обращений из Telegram, а Иван - 30%
```

#### 4. Создание обращений

```bash
# Первое обращение от нового лида
curl -X POST "http://localhost:8000/api/requests" \
  -H "Content-Type: application/json" \
  -d '{
    "lead_external_id": "lead_12345",
    "source_external_id": "telegram_bot_1",
    "contact_info": "@username",
    "additional_data": "Вопрос по продукту"
  }'

# Ответ:
# {
#   "id": 1,
#   "lead_id": 1,
#   "source_id": 1,
#   "operator_id": 2,
#   "operator_name": "Мария Петрова",
#   "status": "open",
#   "created_at": "2025-12-03T10:30:00"
# }

# Повторное обращение от того же лида
curl -X POST "http://localhost:8000/api/requests" \
  -H "Content-Type: application/json" \
  -d '{
    "lead_external_id": "lead_12345",
    "source_external_id": "telegram_bot_1",
    "contact_info": "@username",
    "additional_data": "Дополнительный вопрос"
  }'

# Система автоматически свяжет обращение с существующим лидом
```

#### 5. Обновление статуса обращения

```bash
# Закрытие обращения
curl -X PATCH "http://localhost:8000/api/requests/1" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "closed"
  }'

# Ответ:
# {
#   "id": 1,
#   "lead_id": 1,
#   "source_id": 1,
#   "operator_id": 2,
#   "status": "closed",
#   "created_at": "2025-12-03T10:30:00",
#   "additional_data": "Вопрос по продукту"
# }

# После закрытия current_load оператора уменьшится на 1
```

### Управление операторами

#### Получение списка операторов

```bash
curl -X GET "http://localhost:8000/api/operators"

# Ответ:
# [
#   {
#     "id": 1,
#     "name": "Иван Иванов",
#     "is_active": true,
#     "max_load": 10,
#     "current_load": 3
#   },
#   {
#     "id": 2,
#     "name": "Мария Петрова",
#     "is_active": true,
#     "max_load": 15,
#     "current_load": 7
#   }
# ]
```

#### Обновление оператора

```bash
# Временное отключение оператора
curl -X PATCH "http://localhost:8000/api/operators/1" \
  -H "Content-Type: application/json" \
  -d '{
    "is_active": false
  }'

# Изменение лимита нагрузки
curl -X PATCH "http://localhost:8000/api/operators/2" \
  -H "Content-Type: application/json" \
  -d '{
    "max_load": 20
  }'
```

### Работа с назначениями

#### Просмотр назначений источника

```bash
curl -X GET "http://localhost:8000/api/sources/1/assignments"

# Ответ:
# [
#   {
#     "id": 1,
#     "operator_id": 1,
#     "operator_name": "Иван Иванов",
#     "source_id": 1,
#     "weight": 3
#   },
#   {
#     "id": 2,
#     "operator_id": 2,
#     "operator_name": "Мария Петрова",
#     "source_id": 1,
#     "weight": 7
#   }
# ]
```

#### Обновление веса

```bash
curl -X PUT "http://localhost:8000/api/assignments/1" \
  -H "Content-Type: application/json" \
  -d '{
    "weight": 5
  }'

# Теперь распределение будет 50/50 между операторами
```

#### Удаление назначения

```bash
curl -X DELETE "http://localhost:8000/api/assignments/1"

# Ответ:
# {
#   "message": "Assignment deleted successfully"
# }
```

### Просмотр данных

#### Список лидов

```bash
curl -X GET "http://localhost:8000/api/leads"

# Ответ:
# [
#   {
#     "id": 1,
#     "external_id": "lead_12345",
#     "contact_info": "@username"
#   }
# ]
```

#### Обращения конкретного лида

```bash
curl -X GET "http://localhost:8000/api/leads/1/requests"

# Ответ:
# [
#   {
#     "id": 1,
#     "lead_id": 1,
#     "source_id": 1,
#     "operator_id": 2,
#     "status": "closed",
#     "created_at": "2025-12-03T10:30:00",
#     "additional_data": "Вопрос по продукту"
#   },
#   {
#     "id": 2,
#     "lead_id": 1,
#     "source_id": 1,
#     "operator_id": 1,
#     "status": "open",
#     "created_at": "2025-12-03T11:15:00",
#     "additional_data": "Дополнительный вопрос"
#   }
# ]
```

#### Фильтрация обращений

```bash
# Все обращения конкретного оператора
curl -X GET "http://localhost:8000/api/requests?operator_id=1"

# Все открытые обращения
curl -X GET "http://localhost:8000/api/requests?status=open"

# Обращения из конкретного источника
curl -X GET "http://localhost:8000/api/requests?source_id=1"

# Комбинация фильтров
curl -X GET "http://localhost:8000/api/requests?operator_id=2&status=open"
```

#### Статистика распределения

```bash
curl -X GET "http://localhost:8000/api/stats/distribution"

# Ответ:
# {
#   "by_operator": [
#     {
#       "operator_id": 1,
#       "operator_name": "Иван Иванов",
#       "total_requests": 15,
#       "open_requests": 3,
#       "closed_requests": 12
#     },
#     {
#       "operator_id": 2,
#       "operator_name": "Мария Петрова",
#       "total_requests": 35,
#       "open_requests": 7,
#       "closed_requests": 28
#     }
#   ],
#   "by_source": [
#     {
#       "source_id": 1,
#       "source_name": "Telegram Bot",
#       "total_requests": 40
#     },
#     {
#       "source_id": 2,
#       "source_name": "WhatsApp Bot",
#       "total_requests": 10
#     }
#   ]
# }
```

### Обработка ошибок

#### Обращение без доступных операторов

```bash
# Если все операторы перегружены или неактивны
curl -X POST "http://localhost:8000/api/requests" \
  -H "Content-Type: application/json" \
  -d '{
    "lead_external_id": "lead_99999",
    "source_external_id": "telegram_bot_1",
    "contact_info": "@newuser"
  }'

# Ответ (HTTP 201):
# {
#   "id": 50,
#   "lead_id": 25,
#   "source_id": 1,
#   "operator_id": null,
#   "operator_name": null,
#   "status": "open",
#   "created_at": "2025-12-03T15:45:00",
#   "warning": "No available operators for this source"
# }
```

#### Несуществующий источник

```bash
curl -X POST "http://localhost:8000/api/requests" \
  -H "Content-Type: application/json" \
  -d '{
    "lead_external_id": "lead_12345",
    "source_external_id": "unknown_source"
  }'

# Ответ (HTTP 404):
# {
#   "detail": "Source with external_id 'unknown_source' not found"
# }
```

## Структура проекта

```
mini-crm/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI приложение
│   ├── database.py          # Настройка БД
│   ├── models.py            # SQLAlchemy модели
│   ├── schemas.py           # Pydantic схемы
│   ├── services.py          # Бизнес-логика
│   └── routers/
│       ├── __init__.py
│       ├── operators.py
│       ├── sources.py
│       ├── assignments.py
│       ├── leads.py
│       └── requests.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Запуск через Docker

Docker позволяет запустить приложение в изолированном контейнере без необходимости настройки Python окружения на вашей машине.

### Требования

- Docker Desktop (Windows/macOS) или Docker Engine (Linux)
- Docker Compose (обычно входит в Docker Desktop)

### Установка Docker

#### Windows
1. Скачайте Docker Desktop с официального сайта: https://www.docker.com/products/docker-desktop
2. Запустите установщик и следуйте инструкциям
3. После установки перезагрузите компьютер
4. Запустите Docker Desktop

#### macOS
1. Скачайте Docker Desktop для Mac: https://www.docker.com/products/docker-desktop
2. Перетащите Docker.app в папку Applications
3. Запустите Docker из Applications

#### Linux
```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install docker.io docker-compose

# Запуск Docker
sudo systemctl start docker
sudo systemctl enable docker
```

### Запуск приложения

#### Вариант 1: Использование docker-compose (рекомендуется)

```bash
# Сборка и запуск контейнера
docker-compose up --build

# Или в фоновом режиме
docker-compose up -d --build
```

Приложение будет доступно по адресу: `http://localhost:8000`

#### Вариант 2: Использование Docker напрямую

```bash
# Сборка образа
docker build -t mini-crm .

# Запуск контейнера
docker run -d -p 8000:8000 -v $(pwd)/crm.db:/app/crm.db --name mini-crm-app mini-crm

# Windows CMD
docker run -d -p 8000:8000 -v %cd%/crm.db:/app/crm.db --name mini-crm-app mini-crm

# Windows PowerShell
docker run -d -p 8000:8000 -v ${PWD}/crm.db:/app/crm.db --name mini-crm-app mini-crm
```

### Управление контейнером

#### Просмотр логов

```bash
# docker-compose
docker-compose logs -f

# docker
docker logs -f mini-crm-app
```

#### Остановка приложения

```bash
# docker-compose
docker-compose down

# docker
docker stop mini-crm-app
docker rm mini-crm-app
```

#### Перезапуск приложения

```bash
# docker-compose
docker-compose restart

# docker
docker restart mini-crm-app
```

#### Просмотр запущенных контейнеров

```bash
docker ps
```

### Обновление приложения

После изменения кода:

```bash
# docker-compose
docker-compose down
docker-compose up --build

# docker
docker stop mini-crm-app
docker rm mini-crm-app
docker build -t mini-crm .
docker run -d -p 8000:8000 -v $(pwd)/crm.db:/app/crm.db --name mini-crm-app mini-crm
```

### Доступ к базе данных

База данных SQLite сохраняется в файле `crm.db` в корневой директории проекта благодаря volume mapping. Это означает, что данные сохраняются даже после остановки контейнера.

Для сброса базы данных:

```bash
# Остановите контейнер
docker-compose down

# Удалите файл базы данных
# Windows
del crm.db

# Linux/macOS
rm crm.db

# Запустите контейнер снова
docker-compose up
```

### Преимущества Docker

- **Изоляция**: приложение работает в изолированной среде
- **Портативность**: одинаковая работа на любой ОС
- **Простота развертывания**: один файл конфигурации для всего окружения
- **Быстрый старт**: не нужно настраивать Python и зависимости вручную
- **Легкое масштабирование**: можно запустить несколько экземпляров

### Устранение неполадок Docker

#### Порт уже занят

Если порт 8000 занят, измените его в `docker-compose.yml`:

```yaml
ports:
  - "8001:8000"  # Внешний порт:Внутренний порт
```

#### Ошибка доступа к Docker (Linux)

Добавьте пользователя в группу docker:

```bash
sudo usermod -aG docker $USER
# Выйдите и войдите снова для применения изменений
```

#### Контейнер не запускается

Проверьте логи:

```bash
docker-compose logs
```

## Разработка

### Деактивация виртуального окружения

```bash
deactivate
```

### Обновление зависимостей

```bash
pip install --upgrade -r requirements.txt
```

### Очистка базы данных

Для сброса базы данных удалите файл `crm.db` и перезапустите приложение:

```bash
# Windows
del crm.db

# Linux/macOS
rm crm.db
```

При следующем запуске приложения база данных будет создана заново.

## Устранение неполадок

### Ошибка "Address already in use"

Если порт 8000 уже занят, запустите приложение на другом порту:

```bash
uvicorn app.main:app --reload --port 8001
```

### Ошибка импорта модулей

Убедитесь, что виртуальное окружение активировано и все зависимости установлены:

```bash
# Активация venv
# Windows CMD
venv\Scripts\activate

# Windows PowerShell
venv\Scripts\Activate.ps1

# Linux/macOS
source venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt
```

### База данных не создается

Проверьте права доступа к директории проекта. SQLite должен иметь возможность создать файл `crm.db` в корневой директории проекта.

### Ошибки валидации при создании обращения

Убедитесь, что:
- Источник с указанным `source_external_id` существует в базе данных
- Все обязательные поля заполнены корректно
- JSON в теле запроса валиден

## Производительность

### Рекомендации по масштабированию

Для production использования рекомендуется:

1. **Использовать PostgreSQL** вместо SQLite для лучшей производительности и поддержки конкурентного доступа
2. **Добавить индексы** на часто используемые поля:
   - `Lead.external_id`
   - `Source.external_id`
   - `Request.status`
   - `Request.operator_id`
   - `Request.created_at`
3. **Настроить пул соединений** SQLAlchemy для оптимизации работы с БД
4. **Использовать Redis** для кэширования часто запрашиваемых данных
5. **Запустить несколько worker процессов** uvicorn:
   ```bash
   uvicorn app.main:app --workers 4
   ```

### Мониторинг

Для мониторинга работы системы рекомендуется отслеживать:
- Количество обращений без назначенного оператора
- Среднее время обработки обращений
- Распределение нагрузки между операторами
- Количество активных обращений по операторам

## Безопасность

В production окружении рекомендуется:

1. Добавить аутентификацию и авторизацию (JWT, OAuth2)
2. Настроить CORS для ограничения доступа
3. Использовать HTTPS
4. Добавить rate limiting для защиты от DDoS
5. Валидировать и санитизировать все входные данные
6. Логировать все операции для аудита

## Лицензия

MIT
