import streamlit as st

from groq_client import generate_post
from linkedin_client import current_user, handle_redirect, login_url, publish_post

MAX_CHARS = 3000

st.set_page_config(page_title="LinkedIn Post Generator", page_icon="✍️")

# session_state keeps values between Streamlit reruns
st.session_state.setdefault("post", "")
st.session_state.setdefault("confirmed", False)


def reset_confirmation():
    """A changed post must be confirmed again."""
    st.session_state.confirmed = False


def create_post():
    # Callbacks run before widgets are drawn, so we may set the text area here
    if not st.session_state.topic.strip():
        st.session_state.error = "Enter a topic first."
        return
    try:
        post = generate_post(
            topic=st.session_state.topic,
            key_points=st.session_state.key_points,
            tone=st.session_state.tone,
            length=st.session_state.length,
            language=st.session_state.language,
            hashtags=st.session_state.hashtags,
        )
    except RuntimeError as error:
        st.session_state.error = str(error)
        return
    st.session_state.post = post[:MAX_CHARS]
    reset_confirmation()


def publish():
    user = current_user()
    text = st.session_state.post.strip()
    # An edit made just before the click unticks the box, so check it again
    if not (user and text and st.session_state.confirmed):
        st.session_state.publish_result = ("error", "Review and tick the box first.")
        return
    if text == st.session_state.get("last_posted"):
        st.session_state.publish_result = ("error", "You already posted this text.")
        return
    visibility = "PUBLIC" if st.session_state.audience == "Anyone" else "CONNECTIONS"
    try:
        publish_post(user, text, visibility)
    except RuntimeError as error:
        st.session_state.publish_result = ("error", str(error))
    else:
        st.session_state.last_posted = text
        st.session_state.publish_result = ("success", "Posted! Check your LinkedIn profile.")
    reset_confirmation()


st.title("LinkedIn Post Generator")
handle_redirect()

st.text_input("Topic", key="topic", placeholder="What I learned building my first app")
st.text_area("Key points (optional)", key="key_points")
col1, col2, col3 = st.columns(3)
col1.selectbox("Tone", ["Professional", "Casual", "Storytelling", "Educational"], key="tone")
col2.selectbox("Length", ["Short", "Medium", "Long"], index=1, key="length")
col3.text_input("Language", value="English", key="language")
st.toggle("Add hashtags", value=True, key="hashtags")

st.button("Generate", type="primary", on_click=create_post)
if error := st.session_state.pop("error", None):
    st.error(error)

st.text_area("Your post", key="post", height=300, max_chars=MAX_CHARS,
             on_change=reset_confirmation)
st.caption(f"{len(st.session_state.post)} / {MAX_CHARS} characters")
st.button("Regenerate", on_click=create_post, disabled=not st.session_state.post)

st.divider()
if user := current_user():
    st.success(f"Connected to LinkedIn as {user['name']}")
else:
    try:
        st.link_button("Connect LinkedIn", login_url())
    except (KeyError, FileNotFoundError):
        st.error("LinkedIn settings are missing from Secrets.")
st.radio("Who can see it", ["Connections only", "Anyone"], key="audience",
         on_change=reset_confirmation)
st.checkbox("I have reviewed this post and want to publish it", key="confirmed")
st.button("Post to LinkedIn", on_click=publish,
          disabled=not (user and st.session_state.post.strip()
                        and st.session_state.confirmed))
if result := st.session_state.pop("publish_result", None):
    kind, message = result
    (st.success if kind == "success" else st.error)(message)
