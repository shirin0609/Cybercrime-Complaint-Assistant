from dotenv import load_dotenv
load_dotenv()

from fields import extract_fields

text = "It happened yesterday at 8 pm. The phishing email came from scammer123@gmail.com"

result = extract_fields(text)
print(result)