# Project Map — OnlyFunPay

**Профиль FunPay:** `Artiba4548` (ID `20869116`) — старые 57 лотов удалены, рейтинг `4.2` (3 негативных отзыва к возврату на `80 ₽`: `1★` Roblox `30 ₽`, `1★` Discord `40 ₽`, `4★` Minecraft `10 ₽`).

## Активные лоты
- **Набор Telegram-ботов 3-в-1 (Python):** `https://funpay.com/lots/offer?id=83723280`
  - Раздел: `Telegram → Прочее` (`node_id=1392`, `game_id=224`)
  - Цена: `1.75 €` (`2.22 €` для покупателя), автовыдача `50` шт., архив: `https://files.catbox.moe/e4iq6m.zip`

## Структура файлов (`d:\OnlyFunPay`)
- `GEMINI.md` — обязательные правила проекта.
- `PROJECT_MAP.md` — текущая карта проекта (обновляется в конце каждой задачи).
- `api/bump.py`, `vercel.json`, `requirements.txt` — HTTP-эндпоинт для бесплатного деплоя на **Vercel** (+ триггер через `cron-job.org` каждые 4 часа, без карты).
- `telegram-bots-pack/` — исходники 3 ботов (`1_request_bot`, `2_sub_gate_bot`, `3_shop_faq_bot`), `start.bat`, `requirements.txt`, `INSTALL_GUIDE.md`, `FUNPAY_LOT.md`, `cover.jpg`.
- `telegram-bots-pack-ready.zip` — чистый архив для выдачи покупателям.
- `autobump/` — автоподнятие лотов:
  - `autobump.py` + `.github/workflows/funpay_autobump.yml` — логика автобампа + workflow (репо `ArtibaI2/funpay-autobump`).
  - `autobump_local.ps1` + `autobump_local.bat` — локальный автобамп (работает в фоне на ПК каждые 4 часа; ключ в `autobump/key.txt`, в `.gitignore`).
