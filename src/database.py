import aiosqlite
import os

DB_PATH = os.getenv("DATABASE_PATH", "data/tutor.db")


async def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)

    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                filename TEXT,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL,
                page_number INTEGER NOT NULL,
                content TEXT NOT NULL,
                FOREIGN KEY(book_id) REFERENCES books(id)
            );

            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                book_id INTEGER,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        await db.commit()


async def add_book(title, filename):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO books (title, filename) VALUES (?, ?)",
            (title, filename)
        )
        await db.commit()
        return cursor.lastrowid


async def add_chunks(book_id, chunks):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executemany(
            "INSERT INTO chunks (book_id, page_number, content) VALUES (?, ?, ?)",
            [(book_id, page, content) for page, content in chunks]
        )
        await db.commit()


async def list_books():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, title FROM books ORDER BY id"
        )
        return await cursor.fetchall()


async def get_chunks(book_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT page_number, content FROM chunks WHERE book_id = ?",
            (book_id,)
        )
        return await cursor.fetchall()


async def save_history(user_id, book_id, question, answer):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO history (user_id, book_id, question, answer)
               VALUES (?, ?, ?, ?)""",
            (user_id, book_id, question, answer)
        )
        await db.commit()


async def get_history(user_id, limit=10):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """SELECT question, answer FROM history
               WHERE user_id = ?
               ORDER BY id DESC LIMIT ?""",
            (user_id, limit)
        )
        return await cursor.fetchall()
