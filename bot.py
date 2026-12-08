import asyncio
import logging
import os
import re
from aiohttp import web
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "8677729489"))
PORT = int(os.getenv("PORT", "10000"))

logging.basicConfig(level=logging.INFO)
dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: types.Message) -> None:
    if message.from_user.id == ADMIN_ID:
        await message.answer(
            "Привіт! Ви адміністратор бота.\n"
            "Коли люди писатимуть у бота, я пересилатиму їхні повідомлення вам. "
            "Щоб відповісти — зробіть Reply (Відповісти) на повідомлення з ID."
        )
        return

    await message.answer(
        "Вітаю! Напишіть ваше запитання або пропозицію сюди — "
        "я передам повідомлення, і ви отримаєте відповідь у цьому чаті."
    )


@dp.message(F.from_user.id != ADMIN_ID)
async def forward_to_admin(message: types.Message, bot: Bot) -> None:
    user = message.from_user
    username = f"@{user.username}" if user.username else "немає username"
    header = (
        f"📩 Нове повідомлення від: {user.full_name} ({username})\n"
        f"ID: {user.id}"
    )
    await bot.send_message(chat_id=ADMIN_ID, text=header)
    await message.copy_to(chat_id=ADMIN_ID)
    await message.answer("✅ Повідомлення надіслано! Очікуйте на відповідь.")


@dp.message(F.from_user.id == ADMIN_ID, F.reply_to_message)
async def reply_to_user(message: types.Message) -> None:
    replied = message.reply_to_message
    source_text = replied.text or replied.caption or ""
    match = re.search(r"ID:\s*(\d+)", source_text)
    if not match:
        await message.answer(
            "⚠️ Зробіть «Відповісти» (Reply) саме на повідомлення, де написано «ID: ...»."
        )
        return

    target_user_id = int(match.group(1))
    try:
        await message.copy_to(chat_id=target_user_id)
        await message.answer("✅ Відповідь надіслано.")
    except Exception as e:
        await message.answer(f"❌ Помилка відправки: {e}")


async def health_check(request: web.Request) -> web.Response:
    return web.Response(text="Bot is alive")


async def start_web_server() -> None:
    app = web.Application()
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()


async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("Не задано змінну оточення BOT_TOKEN")

    bot = Bot(token=BOT_TOKEN)
    await start_web_server()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
