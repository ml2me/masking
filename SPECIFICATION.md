# Спецификация проекта: ML2ME_masking

Версия: 0.1 MVP  
Дата: 2026-05-18  
Цель версии: рабочий локальный end-to-end прототип.

## 1. Назначение проекта

ML2ME_masking - локальный privacy-gateway для сокрытия персональных данных в пользовательских промтах перед отправкой в LLM.

Система должна:

1. принять пользовательский текстовый промт;
2. локально обнаружить персональные данные;
3. заменить найденные значения безопасными плейсхолдерами;
4. сохранить соответствия `placeholder -> original` только в памяти локального процесса;
5. выполнить финальную проверку, что в очищенном тексте не осталось персональных данных;
6. если проверка успешна - отправить только очищенный промт в целевую LLM;
7. получить ответ целевой LLM;
8. восстановить замаскированные значения в ответе;
9. вернуть пользователю ответ и отчет о маскировании.

Для MVP целевая LLM, в которую отправляется очищенный промт, крайне желательно должна быть локальной. Базовый рекомендуемый вариант - легкая модель через Ollama или LM Studio с OpenAI-compatible API. Отправка в облачную LLM допускается только как явно включаемый режим разработки и не является основным MVP-сценарием.

Главный инвариант: исходный пользовательский промт с персональными данными не должен уходить в целевую LLM и не должен попадать в обычные логи.

## 2. MVP-принципы

### 2.1 Выбор простого рабочего варианта

MVP должен запускаться локально и проходить тесты без сложной инфраструктуры.

Если есть выбор между:

- простым вариантом, который стабильно работает локально;
- сложным вариантом, который ближе к enterprise, но может не запуститься сегодня;

для MVP выбирается простой рабочий вариант.

### 2.2 Обязательное ядро MVP

Обязательные компоненты первой версии:

- FastAPI backend;
- regex detector;
- dictionary detector, включая одиночные имена;
- rule engine для объединения находок;
- masking engine с HMAC-SHA256;
- in-memory mapping store с TTL;
- restore engine;
- final privacy classifier на CatBoost или Transformer;
- локальный OpenAI-compatible клиент для целевой LLM;
- safe JSONL logger;
- Dockerfile и docker-compose;
- README;
- `THREAT_MODEL_AND_ARCHITECTURE.md`;
- тесты для ключевых сценариев.

### 2.3 Опциональные компоненты MVP

Опционально, если останется время:

- NER detector через локальную LLM;
- final LLM classifier как дополнительный сигнал;
- расширенный human review;
- дополнительные типы сущностей.

Важно: NER через LLM не должен быть обязательным условием запуска MVP. Система должна уметь работать через deterministic detectors + final CatBoost/Transformer classifier.

## 3. Режим работы и ограничения

### 3.1 Режим работы

- Все сервисы проекта запускаются в Docker.
- Основная обработка выполняется локально.
- Локальные LLM запускаются через Ollama или LM Studio.
- Целевая LLM для `/chat` по умолчанию локальная.
- Обрабатывается только текст.
- Файлы, изображения, аудио, OCR, PDF, DOCX, Excel и другие модальности не поддерживаются.
- Фильтруются только пользовательские промты.
- Ответ целевой LLM не классифицируется заново на новые утечки, но в нем выполняется восстановление плейсхолдеров.

### 3.2 Языки

Система должна поддерживать:

- русский текст;
- английский текст;
- смешанный русский + английский текст;
- технический текст с email, телефонами, именами, адресами и идентификаторами.

### 3.3 Уровень безопасности

Целевой уровень проектирования: банковская тайна.

Для MVP это означает:

- fail-closed поведение;
- запрет отправки исходного промта в целевую LLM;
- локальное хранение соответствий плейсхолдеров и оригиналов;
- запрет логирования исходных персональных данных в открытом виде;
- явный отчет о том, что было замаскировано;
- блокировка промта, если финальный классификатор считает, что персональные данные остались незакрытыми;
- блокировка промта, если финальный классификатор недоступен или завершился ошибкой.

### 3.4 Допустимая задержка

- Целевая задержка обработки одного промта: до 5 секунд без учета генерации длинного ответа целевой LLM.
- Таймаут pipeline настраивается через `.env`.
- Если локальная модель или финальный классификтор не отвечают в пределах таймаута, запрос блокируется.

## 4. Документация в корне проекта

В корне репозитория обязательно должен лежать файл:

```text
THREAT_MODEL_AND_ARCHITECTURE.md
```

В нем должны быть описаны:

1. модель угроз;
2. сценарии использования;
3. доверенные и недоверенные зоны;
4. архитектура системы;
5. потоки данных;
6. что считается утечкой;
7. какие данные маскируются;
8. как работает fail-closed;
9. как устроены безопасные логи;
10. ограничения MVP;
11. будущие enterprise-улучшения.

## 5. Архитектура

```text
User / Client
   |
   v
API Gateway / FastAPI Backend
   |
   v
Prompt Sanitization Pipeline
   |-- Text Preprocessor
   |-- Regex Detector
   |-- Dictionary Detector
   |-- Optional Local NER Detector
   |-- Rule Engine
   `-- Human Review Stub
   |
   v
Masking Engine
   |
   v
In-Memory Mapping Store
   |
   v
Final Privacy Classifier
   |-- CatBoost or Transformer classifier
   |-- strict safety features from regex/dictionary
   |
   |-- PASS --> Local Target LLM Client
   `-- FAIL --> Block Response
                 |
                 v
Local Target LLM Response
   |
   v
Restore Engine
   |
   v
User Response + Masking Report
```

## 6. Основные компоненты

### 6.1 FastAPI backend

Backend предоставляет API для:

- обработки промта и отправки очищенного текста в локальную целевую LLM;
- маскирования без отправки в LLM;
- восстановления ответа;
- проверки состояния сервиса.

Минимальный стек:

- Python 3.11+;
- FastAPI;
- Pydantic;
- httpx;
- CatBoost или lightweight Transformer runtime;
- Docker;
- docker-compose.

Endpoint для чтения логов через API в MVP не обязателен. Для MVP достаточно писать безопасные события в `logs/training_events.jsonl`.

### 6.2 Text Preprocessor

Компонент отвечает за подготовку текста.

Функции:

- принимает только строку;
- отклоняет пустой текст;
- отклоняет текст длиннее `MAX_PROMPT_CHARS`;
- нормализует лишние пробелы;
- не меняет смысл пользовательского текста;
- не удаляет данные молча.

Ограничение MVP: сложная offset-логика не обязательна, если восстановление выполняется через плейсхолдеры и span-ы считаются после нормализации.

### 6.3 Regex Detector

Обнаруживает очевидные персональные данные регулярными выражениями.

Обязательные типы:

```text
EMAIL
PHONE
BANK_CARD
IP_ADDRESS
PASSPORT_RU
INN_RU
SNILS_RU
DATE_OF_BIRTH
```

Примеры:

- `ivan@example.com`;
- `+7 999 123-45-67`;
- `4111 1111 1111 1111`;
- `192.168.1.10`;
- `4510 123456`;
- `771234567890`;
- `123-456-789 00`;
- `18.05.1990`.

Для MVP regex должен быть простым, читаемым и расширяемым.

### 6.4 Dictionary Detector

Компонент словарей обнаруживает известные имена и словосочетания.

Минимальные словари:

```text
data/dictionaries/first_names_ru.txt
data/dictionaries/last_names_ru.txt
data/dictionaries/common_names_en.txt
data/dictionaries/bank_terms_ru.txt
```

Обязательное поведение MVP:

- маскировать русское имя + фамилию: `Иван Петров`;
- маскировать английское имя + фамилию: `John Smith`;
- маскировать одиночное русское имя из словаря: `Иван`;
- маскировать одиночное английское имя из словаря: `John`;
- не считать банковские термины PII сами по себе.

`bank_terms_ru.txt` используется как contextual signal для будущих правил, но не должен сам по себе приводить к маскированию фраз вроде `клиент банка` или `номер счета`.

Чтобы снизить false positive, словари одиночных имен должны быть аккуратно подобраны. Высоко неоднозначные английские слова, которые часто встречаются как обычные слова, желательно исключить из MVP-словаря или помечать как низкую уверенность.

### 6.5 Optional NER Detector

NER-компонент работает локально и является опциональным.

Поддерживаемые варианты запуска:

1. локальная модель через Ollama;
2. локальная модель через LM Studio;
3. fallback-режим без NER, только regex + словари + правила.

MVP-требования:

- создать интерфейс `NERDetector`;
- реализовать HTTP-клиент к OpenAI-compatible endpoint;
- endpoint настраивается через `.env`;
- модель должна возвращать JSON со списком сущностей;
- если модель недоступна и `ENABLE_NER_LLM=false`, система продолжает работу без NER;
- если модель недоступна и `STRICT_LOCAL_NER=true`, запрос блокируется.

Пример промта к локальной модели:

```text
Найди в тексте персональные данные. Верни только JSON.
Типы: PERSON, EMAIL, PHONE, ADDRESS, PASSPORT_RU, INN_RU, SNILS_RU, BANK_CARD, DATE_OF_BIRTH, IP_ADDRESS.
```

Ожидаемый JSON:

```json
{
  "entities": [
    {
      "type": "PERSON",
      "value": "Иван Петров",
      "confidence": 0.91,
      "reason": "Похоже на ФИО"
    }
  ]
}
```

Если локальная модель вернула невалидный JSON:

- компонент не должен падать;
- техническая ошибка пишется без исходного текста;
- если NER не является строгим, работа продолжается с regex + dictionary;
- в отчете выставляется warning.

### 6.6 Rule Engine

Rule Engine объединяет результаты детекторов.

Задачи:

- объединить пересекающиеся span-ы;
- убрать дубликаты;
- приоритетно доверять regex для строгих форматов;
- учитывать confidence;
- назначать действие: `MASK`, `BLOCK`, `REVIEW`, `ALLOW`.

MVP-поведение:

- все найденные персональные данные получают действие `MASK`;
- спорные случаи получают `REVIEW`;
- human review реализуется как stub;
- если есть `REVIEW`, запрос может быть заблокирован или возвращен с `requires_review`, в зависимости от `REVIEW_MODE`.

Рекомендуемый MVP-режим:

```text
REVIEW_MODE=warn
```

Это позволяет не ломать демо из-за спорных одиночных имен, но явно показать предупреждение.

### 6.7 Masking Engine

Компонент заменяет оригинальные значения на плейсхолдеры.

Формат плейсхолдера:

```text
<TYPE_hash>
```

Примеры:

```text
<EMAIL_9f3a>
<PHONE_a81c>
<PERSON_12ab>
<PASSPORT_RU_ff09>
```

Требования:

- hash не должен быть простым порядковым номером;
- hash строится через HMAC-SHA256;
- секрет HMAC хранится в `.env`;
- отображаемая длина hash в MVP: 4-8 символов;
- одинаковое значение в рамках одной сессии получает одинаковый placeholder;
- разные значения должны получать разные placeholders;
- оригинальные значения не должны попадать в целевую LLM.

Рекомендуемый payload для HMAC:

```text
session_id + "|" + entity_type + "|" + normalized_original_value
```

Это снижает связность между разными сессиями.

Пример:

Исходный текст:

```text
Напиши письмо Ивану Петрову на ivan@company.ru
```

После маскирования:

```text
Напиши письмо <PERSON_7a1f> на <EMAIL_9f3a>
```

Mapping:

```json
{
  "<PERSON_7a1f>": "Ивану Петрову",
  "<EMAIL_9f3a>": "ivan@company.ru"
}
```

### 6.8 In-Memory Mapping Store

Соответствие плейсхолдеров и оригиналов хранится локально в памяти.

Требования:

- хранение только внутри процесса;
- ключ - `session_id`;
- значение - словарь `placeholder -> original_value`;
- TTL для сессии настраивается, по умолчанию 1 час;
- при рестарте сервиса mapping теряется;
- оригиналы нельзя писать в обычные логи.

Структура:

```python
{
    "session_id": {
        "created_at": "...",
        "expires_at": "...",
        "items": {
            "<EMAIL_9f3a>": {
                "original": "ivan@company.ru",
                "type": "EMAIL"
            }
        }
    }
}
```

### 6.9 Final Privacy Classifier

После маскирования обязательно запускается финальный классификатор.

Задача:

- определить, остались ли в тексте персональные данные;
- вернуть verdict: `PASS` или `FAIL`;
- если `FAIL`, объяснить причину без раскрытия полного значения.

MVP-требование:

Если финальный классификатор реализуется без LLM, он обязательно должен быть ML-классификатором:

- CatBoost binary classifier; или
- локальный Transformer classifier.

Простой повторный regex/dictionary сам по себе не считается достаточным final classifier, но может использоваться как источник признаков и как hard safety guard.

Рекомендуемый MVP-вариант:

```text
FINAL_CLASSIFIER_MODE=catboost
```

CatBoost classifier должен:

- работать локально;
- не требовать сетевого доступа при runtime;
- принимать признаки из sanitized text;
- учитывать результаты повторного regex/dictionary scan;
- возвращать вероятность `contains_unmasked_pii`;
- блокировать запрос при вероятности выше порога.

Минимальные признаки для CatBoost:

- количество regex-находок по типам;
- количество dictionary PERSON-находок;
- количество плейсхолдеров;
- длина текста;
- доля плейсхолдеров в тексте;
- наличие email-like, phone-like, card-like, passport-like паттернов;
- наличие одиночных имен из словарей.

Hard safety guard:

- если после маскирования regex находит явный email, телефон, карту, паспорт, ИНН или СНИЛС, verdict должен быть `FAIL` независимо от ML score;
- если classifier недоступен, verdict должен быть `FAIL`;
- если classifier timeout, verdict должен быть `FAIL`.

Формат результата:

```json
{
  "verdict": "FAIL",
  "reason": "В тексте после маскирования найдены признаки незакрытых персональных данных",
  "score": 0.97,
  "findings": [
    {
      "type": "EMAIL",
      "value_preview": "i***@company.ru",
      "source": "regex_guard"
    }
  ]
}
```

`value_preview` не должен раскрывать полное значение.

### 6.10 Local Target LLM Client

Компонент отправляет только очищенный промт в целевую LLM.

MVP-предпочтение:

- целевая LLM локальная;
- доступ через OpenAI-compatible API;
- провайдер: Ollama или LM Studio;
- модель выбирается через `.env`;
- для MVP можно использовать легкую instruct-модель.

Рекомендуемые сценарии:

```text
TARGET_LLM_PROVIDER=ollama
TARGET_LLM_BASE_URL=http://ollama:11434/v1
TARGET_LLM_MODEL=qwen2.5:1.5b
TARGET_LLM_API_KEY=local
```

или:

```text
TARGET_LLM_PROVIDER=lmstudio
TARGET_LLM_BASE_URL=http://host.docker.internal:1234/v1
TARGET_LLM_MODEL=local-model
TARGET_LLM_API_KEY=lm-studio
```

Mock-режим разрешен для автотестов и разработки без модели:

```text
TARGET_LLM_PROVIDER=mock
```

Но mock-режим не является основным демонстрационным сценарием MVP.

### 6.11 Human Review Stub

В MVP human review не реализуется как UI.

Нужно предусмотреть интерфейс:

```python
class HumanReviewService:
    def required(self, findings) -> bool:
        ...

    def create_review_item(self, prompt_id, findings) -> ReviewItem:
        ...
```

Поведение MVP:

- если review нужен, запрос блокируется или помечается как `requires_review`;
- пользователю возвращается объяснение;
- в лог для дообучения пишется обезличенный пример.

## 7. API

### 7.1 Healthcheck

```http
GET /health
```

Ответ:

```json
{
  "status": "ok",
  "version": "0.1.0"
}
```

### 7.2 Маскирование без отправки в LLM

```http
POST /sanitize
```

Request:

```json
{
  "session_id": "demo-session",
  "text": "Напиши письмо Ивану Петрову на ivan@company.ru"
}
```

Response:

```json
{
  "session_id": "demo-session",
  "status": "masked",
  "original_text_received": true,
  "sanitized_text": "Напиши письмо <PERSON_7a1f> на <EMAIL_9f3a>",
  "masked_entities": [
    {
      "type": "PERSON",
      "placeholder": "<PERSON_7a1f>",
      "source": "dictionary",
      "confidence": 0.85
    },
    {
      "type": "EMAIL",
      "placeholder": "<EMAIL_9f3a>",
      "source": "regex",
      "confidence": 1.0
    }
  ],
  "final_classifier": {
    "verdict": "PASS",
    "reason": "Персональные данные после маскирования не обнаружены",
    "mode": "catboost",
    "score": 0.02
  },
  "summary": "Текст очищен. Замаскированы: PERSON - 1, EMAIL - 1. Финальная проверка пройдена."
}
```

### 7.3 Полный цикл обращения к локальной LLM

```http
POST /chat
```

Request:

```json
{
  "session_id": "demo-session",
  "text": "Напиши письмо Ивану Петрову на ivan@company.ru",
  "target_model": "qwen2.5:1.5b"
}
```

Response при успехе:

```json
{
  "session_id": "demo-session",
  "status": "completed",
  "target_llm_provider": "ollama",
  "sanitized_prompt": "Напиши письмо <PERSON_7a1f> на <EMAIL_9f3a>",
  "restored_response": "Иван Петров, вот черновик письма для ivan@company.ru ...",
  "masked_entities": [
    {
      "type": "PERSON",
      "placeholder": "<PERSON_7a1f>",
      "source": "dictionary",
      "confidence": 0.85
    },
    {
      "type": "EMAIL",
      "placeholder": "<EMAIL_9f3a>",
      "source": "regex",
      "confidence": 1.0
    }
  ],
  "final_classifier": {
    "verdict": "PASS",
    "reason": "Персональные данные после маскирования не обнаружены",
    "mode": "catboost",
    "score": 0.02
  },
  "summary": "Текст очищен и отправлен в локальную LLM. Замаскированы: PERSON - 1, EMAIL - 1."
}
```

Response при блокировке:

```json
{
  "session_id": "demo-session",
  "status": "blocked",
  "sanitized_prompt": "...",
  "blocked_reason": "После маскирования в тексте остались признаки персональных данных",
  "final_classifier": {
    "verdict": "FAIL",
    "reason": "Найден незамаскированный телефон",
    "mode": "catboost",
    "score": 0.98,
    "findings": [
      {
        "type": "PHONE",
        "value_preview": "+7 *** ***-**-67",
        "source": "regex_guard"
      }
    ]
  },
  "summary": "Запрос заблокирован. После маскирования обнаружен незакрытый PHONE. Отправка в LLM не выполнялась."
}
```

### 7.4 Восстановление ответа

```http
POST /restore
```

Request:

```json
{
  "session_id": "demo-session",
  "text": "Письмо для <EMAIL_9f3a> готово"
}
```

Response:

```json
{
  "session_id": "demo-session",
  "restored_text": "Письмо для ivan@company.ru готово",
  "warnings": []
}
```

Если найден неизвестный placeholder:

```json
{
  "session_id": "demo-session",
  "restored_text": "Письмо для <EMAIL_unknown> готово",
  "warnings": [
    "Unknown placeholder was left unchanged"
  ]
}
```

## 8. Логи для дообучения

### 8.1 Что логировать

Разрешено логировать:

- timestamp;
- prompt_id;
- hash session_id;
- sanitized_text;
- типы найденных сущностей;
- источники детекции;
- confidence;
- итог финального классификатора;
- score финального классификатора;
- факт блокировки;
- причины блокировки без раскрытия оригинальных данных;
- технические ошибки моделей;
- target LLM provider без исходного текста.

### 8.2 Что запрещено логировать

Запрещено логировать:

- исходный промт в открытом виде;
- оригинальные email;
- телефоны;
- ФИО;
- паспорта;
- ИНН;
- СНИЛС;
- банковские данные;
- mapping `placeholder -> original`.

### 8.3 Формат логов

Для MVP использовать JSONL:

```text
logs/training_events.jsonl
```

Пример:

```json
{
  "timestamp": "2026-05-18T12:00:00Z",
  "prompt_id": "p_123",
  "session_hash": "a91c...",
  "sanitized_text": "Напиши письмо <PERSON_7a1f> на <EMAIL_9f3a>",
  "masked_entity_types": ["PERSON", "EMAIL"],
  "detectors": ["dictionary", "regex"],
  "final_classifier_mode": "catboost",
  "final_score": 0.02,
  "final_verdict": "PASS",
  "blocked": false,
  "target_llm_provider": "ollama"
}
```

## 9. Конфигурация

Все настройки задаются через `.env`.

Пример `.env.example`:

```env
APP_ENV=local
APP_PORT=8000

HMAC_SECRET=change-me-local-secret
SESSION_TTL_SECONDS=3600
MAX_PROMPT_CHARS=8000
PIPELINE_TIMEOUT_SECONDS=5

ENABLE_NER_LLM=false
STRICT_LOCAL_NER=false
LOCAL_NER_BASE_URL=http://ollama:11434/v1
LOCAL_NER_MODEL=qwen2.5:1.5b
LOCAL_NER_API_KEY=local

FINAL_CLASSIFIER_MODE=catboost
FINAL_CLASSIFIER_MODEL_PATH=/app/models/final_privacy_catboost.cbm
FINAL_CLASSIFIER_THRESHOLD=0.5
FINAL_CLASSIFIER_TIMEOUT_SECONDS=2
ENABLE_FINAL_LLM_CLASSIFIER=false

TARGET_LLM_PROVIDER=ollama
TARGET_LLM_BASE_URL=http://ollama:11434/v1
TARGET_LLM_API_KEY=local
TARGET_LLM_MODEL=qwen2.5:1.5b
TARGET_LLM_TIMEOUT_SECONDS=30

ENABLE_TRAINING_LOGS=true
LOG_DIR=/app/logs
REVIEW_MODE=warn
```

Для LM Studio:

```env
TARGET_LLM_PROVIDER=lmstudio
TARGET_LLM_BASE_URL=http://host.docker.internal:1234/v1
TARGET_LLM_MODEL=local-model
TARGET_LLM_API_KEY=lm-studio
```

Для тестов без LLM:

```env
TARGET_LLM_PROVIDER=mock
```

## 10. Docker

Проект должен запускаться командой:

```bash
docker compose up --build
```

Минимальный `docker-compose.yml`:

```yaml
services:
  app:
    build: .
    ports:
      - "8000:8000"
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
      - ./data:/app/data
      - ./models:/app/models
    depends_on:
      - ollama

  ollama:
    image: ollama/ollama:latest
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama

volumes:
  ollama_data:
```

Примечание для MVP:

- `docker compose up --build` поднимает backend и Ollama server;
- модель может требовать отдельной загрузки командой `ollama pull ...`;
- если используется LM Studio на хосте, можно запустить только `app` и указать `host.docker.internal`;
- в README нужно явно описать оба сценария.

Допустимый альтернативный compose для LM Studio:

```yaml
services:
  app:
    build: .
    ports:
      - "8000:8000"
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
      - ./data:/app/data
      - ./models:/app/models
```

## 11. Предлагаемая структура репозитория

```text
ML2ME_masking/
  README.md
  SPECIFICATION.md
  THREAT_MODEL_AND_ARCHITECTURE.md
  docker-compose.yml
  Dockerfile
  .env.example
  requirements.txt

  app/
    main.py
    config.py

    api/
      routes.py
      schemas.py

    pipeline/
      sanitizer.py
      preprocessor.py
      final_classifier.py
      rule_engine.py

    detectors/
      base.py
      regex_detector.py
      dictionary_detector.py
      ner_detector.py
      local_llm_client.py

    masking/
      masking_engine.py
      mapping_store.py
      restore_engine.py

    llm/
      target_llm_client.py

    review/
      human_review.py

    logging/
      training_logger.py
      safe_logger.py

    security/
      hashing.py
      redaction.py

    models/
      final_classifier_features.py
      catboost_classifier.py
      transformer_classifier.py

  data/
    dictionaries/
      first_names_ru.txt
      last_names_ru.txt
      common_names_en.txt
      bank_terms_ru.txt
    final_classifier/
      synthetic_train.jsonl

  models/
    .gitkeep

  logs/
    .gitkeep

  scripts/
    train_final_classifier.py

  tests/
    test_regex_detector.py
    test_dictionary_detector.py
    test_masking_engine.py
    test_restore_engine.py
    test_final_classifier.py
    test_api_sanitize.py
    test_api_chat.py
    test_safe_logging.py
```

## 12. Алгоритм обработки `/chat`

```text
1. Принять session_id и text.
2. Проверить, что text не пустой и не превышает MAX_PROMPT_CHARS.
3. Запустить preprocessor.
4. Запустить regex detector.
5. Запустить dictionary detector, включая одиночные имена.
6. Запустить optional NER detector, если включен.
7. Объединить findings через rule engine.
8. Замаскировать найденные значения.
9. Сохранить mapping в in-memory store.
10. Запустить final privacy classifier:
    - CatBoost или Transformer classifier;
    - regex/dictionary hard safety guards как признаки и объяснения.
11. Если verdict = FAIL:
    - не отправлять текст в LLM;
    - записать безопасный лог;
    - вернуть status = blocked и объяснение.
12. Если verdict = PASS:
    - отправить sanitized_text в локальную целевую LLM;
    - получить response;
    - восстановить placeholders в response;
    - записать безопасный лог;
    - вернуть restored_response и отчет о маскировании.
```

## 13. Типы сущностей MVP

Обязательные:

```text
PERSON
EMAIL
PHONE
ADDRESS
PASSPORT_RU
INN_RU
SNILS_RU
BANK_CARD
DATE_OF_BIRTH
IP_ADDRESS
```

Уточнение по `PERSON`:

- одиночное имя считается персональными данными и должно маскироваться;
- имя + фамилия также должны маскироваться;
- отчества и сложные ФИО добавляются best-effort.

Уточнение по `ADDRESS`:

- в MVP поддерживается best-effort;
- основной надежный вариант - через optional local NER;
- простые rule-based шаблоны допустимы, но отсутствие полноценного address detector не блокирует MVP, если это явно описано в README.

Опциональные типы:

```text
ACCOUNT_NUMBER
CONTRACT_NUMBER
MEDICAL_ID
EMPLOYEE_ID
LOGIN
```

## 14. Поведение при ошибках

### 14.1 Ошибка NER-модели

Если NER-модель недоступна:

- при `ENABLE_NER_LLM=false` система работает без NER;
- при `ENABLE_NER_LLM=true` и `STRICT_LOCAL_NER=false` система продолжает regex + dictionary + rules и добавляет warning;
- при `STRICT_LOCAL_NER=true` запрос блокируется.

### 14.2 Ошибка final classifier

Если финальный CatBoost/Transformer classifier недоступен:

- не отправлять текст в LLM;
- вернуть `status=blocked`;
- безопасно залогировать техническую ошибку;
- не раскрывать исходный промт.

Рекомендуемое MVP-поведение:

```text
Если final classifier недоступен -> BLOCK.
```

### 14.3 Ошибка целевой LLM

Если локальная целевая LLM недоступна:

- исходный текст не раскрывать;
- sanitized prompt уже не содержит исходные PII, но логировать его можно только как sanitized_text;
- вернуть техническую ошибку;
- mapping оставить до TTL;
- безопасно залогировать ошибку.

### 14.4 Ошибка восстановления

Если в ответе есть placeholder, которого нет в mapping:

- не заменять его произвольно;
- оставить placeholder без изменения;
- вернуть warning;
- залогировать безопасное событие.

## 15. Критерии приемки MVP

### 15.1 Функциональные критерии

Проект считается рабочим, если:

1. `docker compose up --build` запускает backend.
2. `GET /health` возвращает `ok`.
3. `POST /sanitize` маскирует email, телефон, ФИО, одиночное имя, паспорт, ИНН, СНИЛС и банковскую карту.
4. `POST /sanitize` возвращает список замаскированных сущностей.
5. `POST /restore` восстанавливает плейсхолдеры в исходные значения.
6. `POST /chat` отправляет в целевую LLM только sanitized prompt.
7. Целевая LLM для основного демо развернута локально через Ollama или LM Studio.
8. Если final classifier находит PII после маскирования, `/chat` возвращает `blocked`.
9. Если final classifier недоступен, `/chat` возвращает `blocked`.
10. В логах нет исходных персональных данных.
11. В корне есть `THREAT_MODEL_AND_ARCHITECTURE.md`.
12. Есть README с инструкцией запуска для Ollama, LM Studio и mock-режима.
13. Есть CatBoost или Transformer final classifier.

### 15.2 Тестовые примеры

Codex должен добавить тесты минимум для следующих строк:

```text
Напиши письмо Ивану Петрову на ivan@company.ru
Напиши Ивану на ivan@company.ru
Позвони клиенту +7 999 123-45-67 завтра
Паспорт клиента: 4510 123456
ИНН: 771234567890
СНИЛС: 123-456-789 00
Card number: 4111 1111 1111 1111
John Smith asked to email john.smith@example.com
John asked to email john.smith@example.com
```

Ожидаемое поведение:

- персональные данные заменены на placeholders;
- одиночные имена заменены на `PERSON` placeholders;
- исходные значения сохранены только в памяти;
- final classifier возвращает `PASS` после успешной маскировки;
- restore возвращает исходные значения;
- safe logs не содержат исходные PII.

## 16. Безопасность

### 16.1 Запрещено

- отправлять исходный промт в целевую LLM;
- писать исходный промт в лог;
- писать mapping в лог;
- использовать простой SHA256 без секрета для placeholder ID;
- при ошибке final classifier продолжать отправку в LLM;
- молча пропускать ошибку финального классификатора;
- считать cloud LLM основным MVP-режимом.

### 16.2 Обязательно

- HMAC для placeholder ID;
- fail-closed для final classifier;
- CatBoost или Transformer final classifier, если final check без LLM;
- безопасные preview-значения в объяснениях;
- TTL для mapping;
- `.env.example` без реальных ключей;
- тесты на отсутствие исходных PII в логах;
- локальная целевая LLM для основного MVP-демо.

## 17. Пользовательские объяснения

Система должна объяснять пользователю:

1. какие типы данных были замаскированы;
2. сколько сущностей было найдено;
3. какие детекторы сработали;
4. прошел ли текст финальную проверку;
5. какой final classifier использован;
6. если заблокирован - почему;
7. отправлялся ли запрос в LLM.

Пример успешного объяснения:

```json
{
  "summary": "Текст очищен. Замаскированы: PERSON - 1, EMAIL - 1. Финальная проверка CatBoost пройдена."
}
```

Пример блокировки:

```json
{
  "summary": "Запрос заблокирован. После маскирования обнаружен незакрытый PHONE. Отправка в LLM не выполнялась."
}
```

## 18. Производительность

Целевые значения MVP:

```text
p95 preprocessing + masking + final classifier <= 5 секунд
max prompt length <= 8000 символов
одновременных запросов для MVP: 1-5
```

Для достижения latency:

- regex и словари выполняются первыми;
- optional NER вызывается с таймаутом;
- final classifier имеет строгий timeout;
- при превышении timeout запрос блокируется;
- локальная целевая LLM может отвечать дольше 5 секунд при генерации, но это должно быть отдельно отражено в ответе или логах.

## 19. Что не входит в MVP

Не реализовывать в первой версии:

- обработку файлов;
- OCR;
- PDF/DOCX/Excel;
- полноценный UI human review;
- постоянное хранилище mapping;
- distributed cache;
- Kubernetes;
- SSO/RBAC;
- SIEM-интеграцию;
- полноценное дообучение модели;
- комплексную сертификацию под банковские стандарты;
- streaming support;
- классификацию ответа LLM на новые утечки.

Архитектура должна оставлять место для этих расширений.

## 20. Будущие улучшения

После MVP добавить:

1. полноценный UI для human review;
2. PostgreSQL/Redis/Vault для controlled storage;
3. KMS/HSM для ключей;
4. NER-модель, дообученную на корпоративных данных;
5. synthetic data generation для обучения;
6. adversarial test suite;
7. multilingual NER benchmark;
8. DLP-интеграцию;
9. SIEM-аудит;
10. RBAC;
11. policy-as-code;
12. streaming support;
13. поддержку RAG-документов;
14. проверку ответов LLM на новые утечки;
15. cloud LLM mode с отдельными политиками и аудитом.

## 21. Инструкция для Codex

Реализовать проект по этой спецификации.

Приоритет реализации:

1. структура проекта;
2. FastAPI endpoints;
3. regex detector;
4. dictionary detector, включая одиночные имена;
5. rule engine;
6. masking engine;
7. in-memory mapping store;
8. restore engine;
9. final classifier на CatBoost или Transformer;
10. local target LLM client для Ollama/LM Studio;
11. mock target LLM client для тестов;
12. safe JSONL logger;
13. Dockerfile и docker-compose;
14. README;
15. `THREAT_MODEL_AND_ARCHITECTURE.md`;
16. tests;
17. optional NER через локальную LLM.

Если времени недостаточно, сначала сделать полностью рабочий deterministic masking pipeline + CatBoost final classifier + mock LLM tests. Затем подключить локальную целевую LLM через Ollama или LM Studio.

Главное требование: исходный пользовательский промт с персональными данными не должен уходить в целевую LLM и не должен попадать в обычные логи.
