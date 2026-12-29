"""Prompts sent to Groq."""

SYSTEM_PROMPT = """You write LinkedIn posts.
- Start with a strong opening line.
- Use short paragraphs separated by blank lines.
- End with a clear call to action.
- Never invent facts, statistics, events or personal experiences. Use only what
  the user gives you; if details are few, stay general.
- Use plain text, no Markdown.
- Return only the post."""

LENGTHS = {"Short": "50-90 words", "Medium": "120-180 words", "Long": "250-350 words"}


def build_user_prompt(topic, key_points, tone, length, language, hashtags):
    tags = "End with 3 to 5 relevant hashtags." if hashtags else "Do not use hashtags."
    return (
        f"Topic: {topic}\n"
        f"Key points: {key_points or 'none'}\n"
        f"Tone: {tone}\n"
        f"Length: {LENGTHS[length]}\n"
        f"Language: {language or 'English'}\n"
        f"{tags}"
    )
