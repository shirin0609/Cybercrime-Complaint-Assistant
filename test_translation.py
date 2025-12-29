from translator import normalize_text
from fields import extract_fields

texts = [
    "कल रात 8 बजे मुझे fraud@gmail.com से ईमेल आया",
    "Kal raat 9 baje phishing mail scam@gmail.com se aaya",
    "నిన్న రాత్రి 8 గంటలకు scam@gmail.com నుండి మెయిల్ వచ్చింది"
]

for t in texts:
    normalized, lang = normalize_text(t)
    print("Original:", t)
    print("Detected:", lang)
    print("Normalized:", normalized)
    print("Extracted:", extract_fields(normalized))
    print("-" * 40)