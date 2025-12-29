from engine import handle_message
from states import BotState

session = {
    "state": BotState.START,
    "data": {}
}

print("Bot:", handle_message(session, ""))

while session["state"] != BotState.DONE:
    user = input("You: ")
    reply = handle_message(session, user)
    print("Bot:", reply)

print("\nFinal collected data:")
print(session["data"])
