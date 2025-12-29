from openai import OpenAI
import os

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def enhance_summary(summary: str) -> str:
    """
    Improve wording only. Do NOT change facts.
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Rewrite the complaint summary in a formal, legal tone. "
                        "Do NOT add new facts, do NOT remove facts, do NOT infer details."
                    )
                },
                {
                    "role": "user",
                    "content": summary
                }
            ],
            temperature=0.2
        )

        return response.choices[0].message.content.strip()

    except Exception:
        # Fail-safe: return original summary
        return summary
