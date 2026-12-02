from database.connection import SessionLocal
from database.models import Messages, Conversations


def save_message(message, role: str, content: str, username: str = None):
  with SessionLocal() as db:
    conversation = db.query(Conversations).filter(Conversations.channel_id == message.channel.id).first()

    if not conversation:
      conversation = Conversations(
        server_id = message.guild.id,
        channel_id = message.channel.id
      )
      db.add(conversation)
      db.flush()

    last_message = get_channel_history(conversation.id, 1)
    if last_message:
      if isinstance(last_message, list) and len(last_message) > 0:
        last_message = last_message[0]
      if content == last_message.get("content"):
        return conversation.id

    message = Messages(
      conversation_id = conversation.id,
      role = role,
      content = content,
      username = username
    )

    db.add(message)
    db.commit()

    return conversation.id

def get_channel_history(conversation_id: int, history_limit: int):
  history = []
  with SessionLocal() as db:
    for message in db.query(Messages).filter(Messages.conversation_id == conversation_id).order_by(Messages.id.desc()).limit(history_limit).all():
      history.append({
        "role": message.role,
        "content": f"[User: {message.username}] (message: {message.content})" if message.role == "user" and message.username != None else message.content
      })
  return history[::-1]

def get_conversation_id_by_channel_id(channel_id: int):
  with SessionLocal() as db:
    conversation = db.query(Conversations).filter(Conversations.channel_id == channel_id).first()
    if conversation: return conversation.id
    else: return None

