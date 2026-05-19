# Threat Model and Architecture

## Цель

ML2ME_masking снижает риск отправки персональных данных в LLM за счет локального обнаружения, маскирования, финальной проверки и восстановления ответа.

## Модель угроз

Основные угрозы:

- исходный промт с PII отправлен в LLM;
- исходный промт или mapping попал в логи;
- часть PII не была замаскирована;
- ошибка локальной модели привела к продолжению обработки;
- неизвестный placeholder был восстановлен некорректно;
- session mapping сохранился дольше ожидаемого.

## Сценарии использования

1. Пользователь отправляет текст в `/sanitize` и получает очищенный текст.
2. Пользователь отправляет текст в `/chat`; система отправляет в локальную LLM только очищенный текст.
3. Пользователь передает ответ с placeholders в `/restore` и получает восстановленный текст.

## Доверенные зоны

Доверенные:

- FastAPI backend;
- deterministic detectors;
- final classifier;
- in-memory mapping store;
- локальная файловая система логов при соблюдении safe logging.

Условно доверенные:

- LM Studio/Ollama на локальной машине;
- локальная целевая LLM.

Недоверенные:

- любые внешние LLM endpoints;
- обычные application logs;
- пользовательский ввод.

## Архитектура

```text
User
  -> FastAPI
  -> Preprocessor
  -> Regex Detector
  -> Dictionary Detector
  -> Rule Engine
  -> Masking Engine
  -> In-Memory Mapping Store
  -> Final Privacy Classifier
  -> Local Target LLM
  -> Restore Engine
  -> User
```

## Потоки данных

- Исходный текст существует только в памяти процесса во время обработки.
- После detection создается `sanitized_text`.
- В LLM отправляется только `sanitized_text`.
- Mapping хранится в памяти по `session_id`.
- В JSONL лог пишется только sanitized text и метаданные.

## Что считается утечкой

Утечкой считается:

- отправка исходного email, телефона, ФИО, паспорта, ИНН, СНИЛС, карты или другого PII в LLM;
- запись исходного промта в лог;
- запись mapping `placeholder -> original` в лог;
- раскрытие полного PII в preview или ошибке.

## Какие данные маскируются

MVP маскирует:

- PERSON, включая одиночные имена;
- EMAIL;
- PHONE;
- BANK_CARD;
- IP_ADDRESS;
- PASSPORT_RU;
- INN_RU;
- SNILS_RU;
- DATE_OF_BIRTH;
- ADDRESS best-effort.

## Fail-Closed

Система блокирует отправку в LLM, если:

- preprocessor отклонил текст;
- final classifier вернул `FAIL`;
- final classifier недоступен;
- final classifier превысил таймаут;
- строгий NER включен, но локальная NER-модель недоступна.

## Логи

Разрешено логировать:

- timestamp;
- prompt_id;
- hash session_id;
- sanitized_text;
- типы сущностей;
- detector sources;
- final verdict и score;
- технические ошибки без исходного текста.

Запрещено логировать:

- исходный промт;
- оригинальные PII;
- mapping.

## Ограничения MVP

- Только текст.
- Нет файлов, OCR, PDF, DOCX, Excel.
- Нет постоянного хранилища mapping.
- Нет SIEM/RBAC/SSO.
- Ответ LLM не классифицируется на новые утечки.

## Будущие enterprise-улучшения

- Vault/KMS/HSM для секретов.
- Redis/PostgreSQL controlled storage.
- Дообученный NER.
- Human review UI.
- SIEM-аудит.
- RBAC.
- DLP-интеграция.
- Policy-as-code.
- Проверка ответов LLM на новые утечки.
