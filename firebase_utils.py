import json
import os
from datetime import datetime, timezone

import firebase_admin
import streamlit as st
from firebase_admin import credentials, firestore


DEFAULT_PROJECT_ID = "medisync-ai-8f366"
DEFAULT_COLLECTION = "chat_messages"


def _load_credentials():
    service_account_path = os.getenv("FIREBASE_SERVICE_ACCOUNT_PATH") or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if service_account_path and os.path.exists(service_account_path):
        return credentials.Certificate(service_account_path)

    service_account_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON")
    if service_account_json:
        return credentials.Certificate(json.loads(service_account_json))

    return credentials.ApplicationDefault()


@st.cache_resource
def get_firestore_client():
    try:
        try:
            firebase_admin.get_app()
        except ValueError:
            project_id = os.getenv("FIREBASE_PROJECT_ID", DEFAULT_PROJECT_ID)
            firebase_admin.initialize_app(_load_credentials(), {"projectId": project_id})

        return firestore.client()
    except Exception:
        return None


def save_message(session_id, role, content, source=None, has_image=False):
    client = get_firestore_client()
    if client is None:
        return False

    payload = {
        "session_id": session_id,
        "role": role,
        "content": content,
        "source": source,
        "has_image": has_image,
        "project_id": os.getenv("FIREBASE_PROJECT_ID", DEFAULT_PROJECT_ID),
        "created_at_iso": datetime.now(timezone.utc).isoformat(),
    }
    client.collection(os.getenv("FIREBASE_CHAT_COLLECTION", DEFAULT_COLLECTION)).add(payload)
    return True


def load_session_messages(session_id):
    client = get_firestore_client()
    if client is None:
        return []

    snapshot = client.collection(os.getenv("FIREBASE_CHAT_COLLECTION", DEFAULT_COLLECTION)).where(
        "session_id", "==", session_id
    ).stream()

    messages = [document.to_dict() for document in snapshot]
    messages.sort(key=lambda message: message.get("created_at_iso", ""))

    restored_messages = []
    for message in messages:
        restored_message = {
            "role": message.get("role", "assistant"),
            "content": message.get("content", ""),
        }
        if message.get("source"):
            restored_message["source"] = message["source"]
        restored_messages.append(restored_message)

    return restored_messages