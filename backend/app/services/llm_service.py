from fastapi import HTTPException
from groq import Groq
from app.config import get_settings


def complete(system: str, user: str, max_tokens: int = 700) -> str:
    key = get_settings().groq_api_key
    if not key:
        raise HTTPException(503, "AI generation is not configured. Set GROQ_API_KEY.")
    try:
        response = Groq(api_key=key).chat.completions.create(
            model="llama-3.1-8b-instant",
            temperature=0.2,
            max_tokens=max_tokens,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        )
        return response.choices[0].message.content or "No answer was generated."
    except Exception as exc:
        raise HTTPException(502, "The AI provider could not generate a response.") from exc
