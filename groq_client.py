"""Talks to the Groq API."""
import groq
import streamlit as st

from prompts import SYSTEM_PROMPT, build_user_prompt


def generate_post(**inputs):
    """Return the post text, or raise RuntimeError with a readable message."""
    try:
        api_key = st.secrets["GROQ_API_KEY"]
        model = st.secrets.get("GROQ_MODEL", "openai/gpt-oss-120b")
    except (KeyError, FileNotFoundError):
        raise RuntimeError("GROQ_API_KEY is missing. Add it to your app's Secrets.")

    try:
        response = groq.Groq(api_key=api_key).chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(**inputs)},
            ],
            reasoning_effort="low",
            include_reasoning=False,  # show the post only
            max_completion_tokens=2048,  # includes the hidden reasoning
        )
    except groq.AuthenticationError:
        raise RuntimeError("Groq rejected the API key. Check it in Secrets.")
    except groq.RateLimitError:
        raise RuntimeError("Groq rate limit reached. Wait a minute and try again.")
    except groq.APIConnectionError:
        raise RuntimeError("Could not reach Groq. Try again.")
    except groq.APIStatusError as error:
        raise RuntimeError(f"Groq error {error.status_code}. Check GROQ_MODEL and try again.")

    post = (response.choices[0].message.content or "").strip()
    if not post:
        raise RuntimeError("Groq returned an empty post. Try again.")
    return post
