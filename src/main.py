import asyncio
import logging
import os
import re
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from src.database import (
    add_book,
    add_chunks,
    get_chunks,
    get_history,
    init_db,
    list_books,
    save_history,
    get_profile,
    set_profile,
    assign_profile_book,
    get_profile_book,
    select_book,
)
from src.pdf_ingest import process_pdf
from src.tutor import ask_tutor, create_summary, generate_quiz

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = "".join(os.getenv("TELEGRAM_BOT_TOKEN", "").split())
BOOKS_DIR = Path("books")
BOOKS_DIR.mkdir(parents=True, exist_ok=True)

if not BOT_TOKEN:
    raise RuntimeError("TELEGRAM_BOT_TOKEN is missing from the environment.")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def format_book_context(rows, max_chars=24000):
    parts = []
    used = 0
    for page_number, content in rows:
        section = f"[Page {page_number}]\n{content}\n"
        if used + len(section) > max_chars:
            break
        parts.append(section)
        used += len(section)
    return "\n".join(parts)


async def get_latest_book(user_id, profile):
    selected = await get_profile_book(user_id, profile)
    if not selected:
        return None
    book_id, title = selected
    rows = await get_chunks(book_id)
    return book_id, title, format_book_context(rows)


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "👋 Welcome to PranavsMentor!\n\n"
        "I am your AI Book Tutor. Upload a PDF book to begin.\n\n"
        "Commands:\n"
        "/books - Browse the shared textbook library\n"
        "/use BOOK_ID - Select a book from the library\n"
        "/parsons - Switch to Parsons Ophthalmology Coach\n"
        "/general - Switch to General Book Tutor\n"
        "/ask your question - Ask about the selected profile's book\n"
        "/summary - Summarise the latest uploaded book\n"
        "/quiz - Create a quiz from the latest uploaded book\n"
        "/help - Show these instructions"
    )


@dp.message(Command("help"))
async def help_command(message: Message):
    await start(message)


@dp.message(Command("parsons"))
async def parsons_command(message: Message):
    await set_profile(message.from_user.id, "parsons")
    await message.answer(
        "Parsons Ophthalmology Coach selected. Upload your Parsons' Diseases of the Eye PDF now. "
        "This profile will use Parsons-specific teaching, British terminology, and strict page citations."
    )


@dp.message(Command("general"))
async def general_command(message: Message):
    await set_profile(message.from_user.id, "general")
    await message.answer("General Book Tutor selected. Upload a book for this profile.")


@dp.message(Command("books"))
async def books_command(message: Message):
    books = await list_books()
    if not books:
        await message.answer("The shared library is empty. Upload a permitted PDF to add the first textbook.")
        return
    lines = [f"{book_id}. {title}" for book_id, title in books]
    await message.answer(
        "📚 Shared textbook library (available to everyone using this bot):\n"
        + "\n".join(lines)
        + "\n\nChoose one with /use BOOK_ID"
    )


@dp.message(Command("use"))
async def use_book_command(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2 or not parts[1].strip().isdigit():
        await message.answer("Use this format: /use 3\nReplace 3 with the book ID shown in /books.")
        return
    book_id = int(parts[1].strip())
    if await select_book(message.from_user.id, book_id):
        await message.answer(f"✅ Book {book_id} selected. You can now ask questions, use /summary, or /quiz.")
    else:
        await message.answer("I couldn't find that book ID. Please check /books.")


@dp.message(Command("summary"))
async def summary_command(message: Message):
    profile = await get_profile(message.from_user.id)
    book = await get_latest_book(message.from_user.id, profile)
    if not book or not book[2]:
        await message.answer("Please upload a text-based PDF book first.")
        return
    book_id, title, context = book
    await message.answer(f"Preparing a summary of {title}...")
    try:
        summary = await create_summary(context, profile)
        await message.answer(summary[:4000])
    except Exception:
        logger.exception("Summary generation failed")
        await message.answer("I couldn't create the summary. Please try again.")


@dp.message(Command("quiz"))
async def quiz_command(message: Message):
    profile = await get_profile(message.from_user.id)
    book = await get_latest_book(message.from_user.id, profile)
    if not book or not book[2]:
        await message.answer("Please upload a text-based PDF book first.")
        return
    book_id, title, context = book
    await message.answer(f"Creating a quiz from {title}...")
    try:
        quiz = await generate_quiz(context, profile)
        await message.answer(quiz[:4000])
    except Exception:
        logger.exception("Quiz generation failed")
        await message.answer("I couldn't create the quiz. Please try again.")


@dp.message(Command("ask"))
async def ask_command(message: Message):
    question = (message.text or "").partition(" ")[2].strip()
    if not question:
        await message.answer("Use this format: /ask What is photosynthesis?")
        return
    await answer_question(message, question)


async def answer_question(message: Message, question: str):
    profile = await get_profile(message.from_user.id)
    book = await get_latest_book(message.from_user.id, profile)
    if not book or not book[2]:
        await message.answer("Please upload a PDF book first, then ask your question.")
        return

    book_id, title, context = book
    await message.answer(f"📖 Searching your book: {title}...")
    try:
        previous = await get_history(message.from_user.id, limit=8)
        history = []
        for old_question, old_answer in reversed(previous):
            history.append({"role": "user", "content": old_question})
            history.append({"role": "assistant", "content": old_answer})

        answer = await ask_tutor(question, context, history, profile)
        await save_history(message.from_user.id, book_id, question, answer)
        await message.answer(answer[:4000])
    except Exception:
        logger.exception("Question answering failed")
        await message.answer("I couldn't answer that right now. Please try again.")


@dp.message(lambda message: message.document is not None)
async def receive_pdf(message: Message):
    document = message.document
    filename = document.file_name or "uploaded_book.pdf"
    if not filename.lower().endswith(".pdf"):
        await message.answer("Please upload a PDF file.")
        return
    if document.file_size and document.file_size > 20 * 1024 * 1024:
        await message.answer("This PDF is over 20 MB. Please upload a smaller file.")
        return

    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", filename)
    destination = BOOKS_DIR / f"{message.from_user.id}_{safe_name}"
    await message.answer("📚 I received your PDF. Reading it now...")
    try:
        await bot.download(document, destination=destination)
        chunks = process_pdf(str(destination))
        if not chunks:
            await message.answer(
                "I couldn't extract selectable text from this PDF. "
                "It may be a scanned image-only book."
            )
            return

        title = Path(filename).stem
        book_id = await add_book(title, str(destination))
        await add_chunks(
            book_id,
            [(chunk["page"], chunk["text"]) for chunk in chunks],
        )
        profile = await get_profile(message.from_user.id)
        if profile == "parsons" and "parsons" not in title.lower():
            await message.answer(
                "You're in Parsons mode, but this file name does not identify it as Parsons. "
                "Please upload Parsons' Diseases of the Eye, or use /general for another book."
            )
            return
        await assign_profile_book(message.from_user.id, profile, book_id)
        await message.answer(
            f"✅ Added **{title}** successfully!\n"
            f"Extracted {len(chunks)} text sections.\n\n"
            "Now ask a question, or use /summary or /quiz.",
        )
    except Exception:
        logger.exception("PDF processing failed")
        await message.answer("I couldn't process that PDF. Please try another PDF.")


@dp.message()
async def handle_message(message: Message):
    if message.text and not message.text.startswith("/"):
        await answer_question(message, message.text.strip())


async def main():
    await init_db()
    logger.info("PranavsMentor is starting...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
