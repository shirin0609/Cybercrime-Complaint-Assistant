from openai import OpenAI
import os

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def ai_category_inference(text: str):
    """
    Advisory only. Returns suggestion + confidence.
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Classify the cybercrime described below into a category "
                        "and subcategory. Respond ONLY in JSON with keys: "
                        "category, subcategory, confidence (0 to 1). "
                        "Do not add explanations."
                    )
                },
                {"role": "user", "content": text}
            ],
            temperature=0
        )

        return eval(response.choices[0].message.content)

    except Exception:
        return {
            "category": None,
            "subcategory": None,
            "confidence": 0.0
        }
