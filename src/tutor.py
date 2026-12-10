import os
from openai import AsyncOpenAI

_client = None


def get_client():
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is not configured.")
        _client = AsyncOpenAI(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )
    return _client


SYSTEM_PROMPT = (
    "You are PranavsMentor, a friendly and patient AI book tutor. "
    "Use the supplied book excerpts as your primary source. "
    "Cite page numbers exactly as provided. Never invent facts or page numbers. "
    "If the excerpts do not contain the answer, say so clearly and ask the student "
    "to upload the relevant book or share more context. Explain concepts simply."
)


async def ask_tutor(question, book_context, history=None):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for item in (history or [])[-10:]:
        if isinstance(item, dict) and item.get("role") in ("user", "assistant"):
            messages.append({"role": item["role"], "content": str(item.get("content", ""))})
    messages.append({
        "role": "user",
        "content": (
            f"BOOK EXCERPTS:\n{book_context or 'No book content is available yet.'}\n\n"
            f"STUDENT QUESTION:\n{question}\n\n"
            "Answer clearly and include the supplied page references."
        ),
    })
    response = await get_client().chat.completions.create(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        messages=messages,
        temperature=0.3,
    )
    return response.choices[0].message.content or "I couldn't create an answer. Please try again."


async def create_summary(book_context):
    response = await get_client().chat.completions.create(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        messages=[
            {"role": "system", "content": "Create accurate study notes using only the supplied book excerpts. Do not add unsupported facts."},
            {"role": "user", "content": "Summarise these excerpts with headings, key points, definitions, and page references:\n\n" + book_context},
        ],
        temperature=0.3,
    )
    return response.choices[0].message.content or "I couldn't create a summary."


async def generate_quiz(book_context):
    response = await get_client().chat.completions.create(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        messages=[
            {"role": "system", "content": "You are an educational quiz creator. Use only the supplied book excerpts."},
            {"role": "user", "content": "Create 5 multiple-choice questions. Give four options, mark the correct answer, explain it briefly, and include page references where possible:\n\n" + book_context},
        ],
        temperature=0.4,
    )
    return response.choices[0].message.content or "I couldn't create a quiz."
