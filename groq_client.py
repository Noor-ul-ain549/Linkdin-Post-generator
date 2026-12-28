"""Talks to Groq. Step 1 returns sample text; step 2 adds the real API call."""


def generate_post(topic, key_points, tone, length, language, hashtags):
    post = f"Sample {tone.lower()} post about {topic}.\n\n{key_points}".strip()
    if hashtags:
        post += "\n\n#sample"
    return post
