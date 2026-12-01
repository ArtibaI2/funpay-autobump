# Project Map — OnlyFunPay

**Профиль FunPay:** `Artiba4548` (ID `20869116`) — старые 57 лотов удалены, рейтинг `4.2` (3 негативных отзыва к возврату на `80 ₽`: `1★` Roblox `30 ₽`, `1★` Discord `40 ₽`, `4★` Minecraft `10 ₽`).

## Активные лоты (5 шт.)
1. **Набор Telegram-ботов 3-в-1 (Python):** `https://funpay.com/lots/offer?id=83723280`
   - Раздел: `Telegram → Прочее` (`node_id=1392`, `game_id=224`)
   - Цена: `198.33 ₽` для покупателя, автовыдача `50` шт., архив: `https://files.catbox.moe/e4iq6m.zip`
2. **Мега-пак 120+ промптов (ChatGPT / Claude / Midjourney / Flux) + гайд:** `https://funpay.com/lots/offer?id=83729330`
   - Раздел: `ChatGPT → Прочее` (`node_id=1356`, `game_id=334`)
   - Цена: `152.75 ₽` для покупателя, автовыдача `50` шт., архив: `https://files.catbox.moe/xhf5sk.zip`
3. **1 запрос к нейросети Gemini (ответ в чат):** `https://funpay.com/lots/offer?id=83745691` (`17.41 ₽`, `Gemini → Услуги`, `node_id=4093`)
4. **5 запросов к нейросети Gemini (ответ в чат):** `https://funpay.com/lots/offer?id=83745702` (`52.24 ₽`, `Gemini → Услуги`, `node_id=4093`)
5. **10 запросов к нейросети Gemini (ответ в чат):** `https://funpay.com/lots/offer?id=83745712` (`87.07 ₽`, `Gemini → Услуги`, `node_id=4093`)

## Автоподнятие и ИИ-автоответчик
- **Vercel + cron-job.org (облачный автобамп 24/7):**
  - Эндпоинт: `https://funpay-autobump.vercel.app/api/bump?secret=artiba_bump_2026` (охватывает `node_id` `1356`, `1392`, `4093`).
  - Планировщик: `cron-job.org` — задача `FunPay Auto-Bump` (`0 * * * *`, статус **Active**).
- **Локальный автобамп:** `autobump/autobump_local.ps1` + `autobump/autobump_local.bat` (ключ в `autobump/key.txt`, в `.gitignore`).
- **ИИ-автоответчик в чат FunPay:** `ai_responder/responder.ps1` + `ai_responder/responder.bat` (запущен в фоне; использует `gemini-3.8-flash` / `gemini-flash-lite-latest` / `gemma-4-31b-it`; ключ в `ai_responder/gemini_key.txt`, в `.gitignore`).

## Структура файлов (`d:\OnlyFunPay`)
- `GEMINI.md` — обязательные правила проекта (включая соблюдение правил FunPay).
- `PROJECT_MAP.md` — текущая карта проекта (обновляется в конце каждой задачи).
- `api/bump.py`, `vercel.json`, `requirements.txt` — HTTP-эндпоинт автоподнятия на Vercel.
- `telegram-bots-pack/` и `telegram-bots-pack-ready.zip` — набор Telegram-ботов 3-в-1 + обложка и описание.
- `ai-prompts-pack/` и `ai-prompts-pack-ready.zip` — 120 промптов + гайд по промпт-инжинирингу.
- `ai_responder/` — автоответчик в чат FunPay через Gemini API.
- `autobump/` — `autobump.py`, `autobump_local.ps1`, `autobump_local.bat`, `README.md`, `requirements.txt`.
