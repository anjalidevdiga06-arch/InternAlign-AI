
import json

from cryptography.fernet import Fernet
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request


SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly"
]


def create_oauth_flow(client_id, client_secret, redirect_uri, state=None):

    client_config = {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [redirect_uri]
        }
    }

    flow = Flow.from_client_config(
        client_config,
        scopes=SCOPES,
        state=state
    )

    flow.redirect_uri = redirect_uri

    return flow


def encrypt_token(token_json, encryption_key):

    cipher = Fernet(encryption_key.encode())

    encrypted = cipher.encrypt(
        token_json.encode()
    )

    return encrypted.decode()


def decrypt_token(encrypted_token, encryption_key):

    cipher = Fernet(encryption_key.encode())

    decrypted = cipher.decrypt(
        encrypted_token.encode()
    )

    return decrypted.decode()


def get_user_credentials(encrypted_token, encryption_key):

    token_json = decrypt_token(
        encrypted_token,
        encryption_key
    )

    token_data = json.loads(token_json)

    credentials = Credentials.from_authorized_user_info(
        token_data,
        SCOPES
    )

    if credentials.expired and credentials.refresh_token:

        credentials.refresh(Request())

    return credentials

def get_google_authorization_url(client_id, client_secret, redirect_uri):

    flow = create_oauth_flow(
        client_id,
        client_secret,
        redirect_uri
    )

    authorization_url, state = flow.authorization_url(
        access_type="offline",
        prompt="consent",
        include_granted_scopes="true"
    )

    return authorization_url, state


def exchange_authorization_code(
    client_id,
    client_secret,
    redirect_uri,
    state,
    authorization_code
):

    flow = create_oauth_flow(
        client_id,
        client_secret,
        redirect_uri,
        state
    )

    flow.fetch_token(code=authorization_code)

    credentials = flow.credentials

    return credentials.to_json()
