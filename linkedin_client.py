"""LinkedIn login (step 3). Publishing is added in step 4."""
import secrets
import time
from urllib.parse import urlencode

import requests
import streamlit as st

AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
USERINFO_URL = "https://api.linkedin.com/v2/userinfo"
STATE_LIFETIME = 600  # seconds


@st.cache_resource
def _states():
    """Server-side store that survives the redirect: {state: expiry time}."""
    return {}


def login_url():
    """Build the LinkedIn sign-in link with a one-time state value."""
    states, now = _states(), time.time()
    for old in [s for s, expires in list(states.items()) if expires < now]:
        states.pop(old, None)
    state = st.session_state.get("oauth_state")
    if state not in states:
        state = st.session_state["oauth_state"] = secrets.token_urlsafe(24)
        states[state] = now + STATE_LIFETIME
    return AUTH_URL + "?" + urlencode({
        "response_type": "code",
        "client_id": st.secrets["LINKEDIN_CLIENT_ID"],
        "redirect_uri": st.secrets["LINKEDIN_REDIRECT_URI"],
        "scope": "openid profile w_member_social",
        "state": state,
    })


def handle_redirect():
    """If LinkedIn sent the user back, finish the login."""
    params = st.query_params.to_dict()
    if "code" not in params and "error" not in params:
        return
    st.query_params.clear()  # remove the code from the URL

    if "error" in params:
        st.error("LinkedIn login was cancelled or refused: "
                 + params.get("error", ""))
        return
    if _states().pop(params.get("state"), 0) < time.time():
        st.error("Login link expired. Click Connect LinkedIn again.")
        return

    try:
        token = requests.post(TOKEN_URL, data={
            "grant_type": "authorization_code",
            "code": params["code"],
            "client_id": st.secrets["LINKEDIN_CLIENT_ID"],
            "client_secret": st.secrets["LINKEDIN_CLIENT_SECRET"],
            "redirect_uri": st.secrets["LINKEDIN_REDIRECT_URI"],
        }, timeout=20)
        token.raise_for_status()
        data = token.json()
        user = requests.get(
            USERINFO_URL,
            headers={"Authorization": f"Bearer {data['access_token']}"},
            timeout=20,
        )
        user.raise_for_status()
        profile = user.json()
        st.session_state.linkedin = {
            "token": data["access_token"],
            "expires_at": time.time() + data["expires_in"],
            "author": f"urn:li:person:{profile['sub']}",
            "name": profile.get("name", "your account"),
        }
    except (requests.RequestException, KeyError, ValueError):
        st.error("LinkedIn login failed. Check the client ID, secret and "
                 "redirect URL, then try again.")


def current_user():
    """The logged-in user of this session, or None."""
    user = st.session_state.get("linkedin")
    if user and user["expires_at"] < time.time():
        del st.session_state["linkedin"]
        return None
    return user


def publish_post(user, text, visibility):
    """Publish a text post, or raise RuntimeError with a readable message."""
    body = {
        "author": user["author"],
        "lifecycleState": "PUBLISHED",
        "specificContent": {"com.linkedin.ugc.ShareContent": {
            "shareCommentary": {"text": text},
            "shareMediaCategory": "NONE",
        }},
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": visibility},
    }
    try:
        response = requests.post(
            "https://api.linkedin.com/v2/ugcPosts",
            json=body,
            headers={"Authorization": f"Bearer {user['token']}",
                     "X-Restli-Protocol-Version": "2.0.0"},
            timeout=20,
        )
    except requests.RequestException:
        raise RuntimeError("No reply from LinkedIn. Check your profile before "
                           "trying again, as the post may have gone through.")
    if response.status_code == 401:
        st.session_state.pop("linkedin", None)
        raise RuntimeError("LinkedIn login expired. Connect again.")
    if response.status_code != 201:
        raise RuntimeError(f"LinkedIn refused the post ({response.status_code}): "
                           f"{response.text[:200]}")
