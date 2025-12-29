from validators import parse_time

tests = [
    "It happened around midnight",
    "early morning phishing mail",
    "late night scam email",
    "yesterday evening",
    "afternoon fraud"
]

for t in tests:
    print(t, "→", parse_time(t))
