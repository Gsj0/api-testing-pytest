"""Authentication: the happy path, the two ways it should fail, and what the token unlocks."""
import pytest
import requests

from conftest import DEMO_USER, TIMEOUT


def test_login_returns_a_token_and_the_user_it_belongs_to(api, base_url, validate):
    response = api.post(f"{base_url}/auth/login", json=DEMO_USER, timeout=TIMEOUT)
    assert response.status_code == 200

    body = response.json()
    validate(body, "login")
    assert body["username"] == DEMO_USER["username"]
    assert body["accessToken"] != body["refreshToken"]


def test_token_unlocks_the_profile_and_the_identity_matches(api, base_url, auth_token):
    response = api.get(
        f"{base_url}/auth/me",
        headers={"Authorization": f"Bearer {auth_token}"},
        timeout=TIMEOUT,
    )
    assert response.status_code == 200

    body = response.json()
    assert body["username"] == DEMO_USER["username"]
    assert body["email"], "profile came back without an email"


def test_wrong_password_is_refused_with_a_message_that_does_not_leak(api, base_url):
    response = api.post(
        f"{base_url}/auth/login",
        json={"username": DEMO_USER["username"], "password": "definitely-wrong"},
        timeout=TIMEOUT,
    )
    assert response.status_code == 400

    message = response.json()["message"]
    assert message == "Invalid credentials"
    assert "token" not in message.lower(), "a failed login must not return a token"


def test_profile_without_a_token_is_refused(base_url):
    """A client that never signed in: no header and no cookies."""
    anonymous = requests.Session()
    response = anonymous.get(f"{base_url}/auth/me", timeout=TIMEOUT)
    assert response.status_code == 401
    assert response.json()["message"] == "Access Token is required"
    anonymous.close()


def test_login_also_sets_session_cookies(base_url):
    """The API accepts the token as a cookie as well as a header, so a signed-in
    session reads the profile without an Authorization header. Worth knowing
    before assuming a 200 here proves the header was checked."""
    signed_in = requests.Session()
    login = signed_in.post(f"{base_url}/auth/login", json=DEMO_USER, timeout=TIMEOUT)
    assert login.status_code == 200
    assert "accessToken" in signed_in.cookies, "login did not set the accessToken cookie"

    response = signed_in.get(f"{base_url}/auth/me", timeout=TIMEOUT)
    assert response.status_code == 200
    assert response.json()["username"] == DEMO_USER["username"]
    signed_in.close()


def test_profile_with_a_made_up_token_is_refused(api, base_url):
    response = api.get(
        f"{base_url}/auth/me",
        headers={"Authorization": "Bearer not-a-real-token"},
        timeout=TIMEOUT,
    )
    assert response.status_code == 401
    assert response.json()["message"] == "Invalid/Expired Token!"
