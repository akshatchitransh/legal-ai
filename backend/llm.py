import os

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing from the .env file")

groq_client = Groq(api_key=api_key)


def generate_answer(question: str, context: str) -> str:
    response = groq_client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
           {
             "role": "system",
             "content": (
            "Answer using only the provided document excerpts. "
            "Cite each factual claim using the exact chunk label, "
            "for example [Chunk 1]. "
            "Do not invent facts or citations. "
            "If the answer is not in the excerpts, say you could not find it."
    ),
},
            {
                "role": "user",
                "content": f"Document excerpts:\n{context}\n\nQuestion: {question}",
            },
        ],
    )

    return response.choices[0].message.content or ""