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

            CREATE TABLE IF NOT EXISTS user_preferences (
                user_id INTEGER PRIMARY KEY,
                profile TEXT NOT NULL DEFAULT 'general'
            );

            CREATE TABLE IF NOT EXISTS profile_books (
                user_id INTEGER NOT NULL,
                profile TEXT NOT NULL,
                book_id INTEGER NOT NULL,
                PRIMARY KEY (user_id, profile)
            );

            CREATE TABLE IF NOT EXISTS selected_books (
                user_id INTEGER PRIMARY KEY,
                book_id INTEGER NOT NULL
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
    """List every book in the shared library."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, title FROM books ORDER BY title COLLATE NOCASE"
        )
        return await cursor.fetchall()


async def select_book(user_id, book_id):
    """Set the shared-library book selected by one Telegram user."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT id FROM books WHERE id = ?", (book_id,))
        if not await cursor.fetchone():
            return False
        await db.execute(
            """INSERT INTO selected_books (user_id, book_id) VALUES (?, ?)
               ON CONFLICT(user_id) DO UPDATE SET book_id = excluded.book_id""",
            (user_id, book_id),
        )
        await db.commit()
        return True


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



async def get_profile(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT profile FROM user_preferences WHERE user_id = ?",
            (user_id,)
        )
        row = await cursor.fetchone()
        return row[0] if row else "general"


async def set_profile(user_id, profile):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO user_preferences (user_id, profile) VALUES (?, ?)
               ON CONFLICT(user_id) DO UPDATE SET profile = excluded.profile""",
            (user_id, profile)
        )
        await db.commit()


async def assign_profile_book(user_id, profile, book_id):
    # Backwards-compatible function name: book selection is now shared-library based.
    await select_book(user_id, book_id)


async def get_profile_book(user_id, profile):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """SELECT b.id, b.title FROM books b
               JOIN selected_books s ON s.book_id = b.id
               WHERE s.user_id = ?""",
            (user_id,)
        )
        row = await cursor.fetchone()
        if row:
            return row
        # Migrate gracefully for users who had a book selected before this update.
        cursor = await db.execute(
            """SELECT b.id, b.title FROM books b
               JOIN profile_books p ON p.book_id = b.id
               WHERE p.user_id = ? AND p.profile = ?""",
            (user_id, profile)
        )
        row = await cursor.fetchone()
        if row:
            await db.execute(
                "INSERT OR REPLACE INTO selected_books (user_id, book_id) VALUES (?, ?)",
                (user_id, row[0])
            )
            await db.commit()
        return row
