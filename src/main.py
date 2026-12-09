
import os
import asyncio
import logging

from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from src.tutor import ask_tutor, create_summary, generate_quiz

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Temporary conversation memory for each Telegram user
user_history = {}


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
            "👋 Welcome to PranavsMentor!\n\n"
                    "I am your AI Book Tutor.\n\n"
                            "Commands:\n"
                                    "/ask - Ask a question\n"
                                            "/summary - Summarise your book\n"
                                                    "/quiz - Generate a practice quiz\n\n"
                                                            "Send your question to begin!"
                                                                )


                                                                @dp.message(Command("help"))
                                                                async def help_command(message: Message):
                                                                    await start(message)


                                                                    @dp.message(Command("ask"))
                                                                    async def ask_command(message: Message):
                                                                        await message.answer(
                                                                                "Send your question in this format:\n"
                                                                                        "/ask Your question here"
                                                                                            )


                                                                                            @dp.message(Command("summary"))
                                                                                            async def summary_command(message: Message):
                                                                                                await message.answer(
                                                                                                        "Book summary will be available after we connect your PDF library."
                                                                                                            )


                                                                                                            @dp.message(Command("quiz"))
                                                                                                            async def quiz_command(message: Message):
                                                                                                                await message.answer(
                                                                                                                        "Practice quizzes will be available after we connect your PDF library."
                                                                                                                            )


                                                                                                                            @dp.message()
                                                                                                                            async def handle_message(message: Message):
                                                                                                                                question = message.text

                                                                                                                                    if not question:
                                                                                                                                            return

                                                                                                                                                await message.answer(
                                                                                                                                                        "📚 I received your question!\n\n"
                                                                                                                                                                "The next step is connecting your PDF books so I can answer "
                                                                                                                                                                        "using your actual study material."
                                                                                                                                                                            )


                                                                                                                                                                            async def main():
                                                                                                                                                                                if not BOT_TOKEN:
                                                                                                                                                                                        raise ValueError("TELEGRAM_BOT_TOKEN is missing.")

                                                                                                                                                                                            await dp.start_polling(bot)


                                                                                                                                                                                            if __name__ == "__main__":
                                                                                                                                                                                                asyncio.run(main())
                                                                                                                                                                                                