from openai import AsyncOpenAI, AuthenticationError

from config import OPENAI_API_KEY, OPENAI_MODEL, INSTRUCTIONS, HISTORY_LIMIT
from database.db import get_channel_history, save_message, get_conversation_id_by_channel_id

class KimikoOpenAI:
    def __init__(self):
        self.client = AsyncOpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

    async def verify_credentials(self):
        if not OPENAI_API_KEY:
            return False
        if not OPENAI_MODEL:
            raise ValueError("OPENAI_MODEL not set on .env")

        try:
            await AsyncOpenAI(api_key=OPENAI_API_KEY).responses.create(model=OPENAI_MODEL, input="Say: Working!")
            return True
        except AuthenticationError:
            print("AI responses are not available: Incorrect OPENAI_API_KEY provided.")
            return False

    async def ask_kimiko(self, message, reply = ""):
        message_ = message.content.strip() if reply else message.content.split(" ", 1)[1].strip()
        if reply != "": save_message(message, "assistant", reply)

        async with message.channel.typing():
            user_message = [{
                "role": "user",
                "content": f"[User: {message.author.name}] (message: {message_})"
            }]

            input_moderation = await self.client.moderations.create(
                model="omni-moderation-latest",
                input=message_
            )
            if input_moderation.results[0].flagged:
                return "Your message has been blocked by auto-moderation."

            response = await self.client.responses.create(
                model=OPENAI_MODEL,
                instructions=INSTRUCTIONS,
                input=get_channel_history(get_conversation_id_by_channel_id(message.channel.id), HISTORY_LIMIT*2) + user_message,
            )

            output_moderation = await self.client.moderations.create(
                model="omni-moderation-latest",
                input=response.output_text
            )
            if output_moderation.results[0].flagged:
                return "Kimiko's message has been blocked by auto-moderation."
            
            save_message(message, "user", message_.strip(), message.author.name)
            save_message(message, "assistant", response.output_text)

        return response.output_text
