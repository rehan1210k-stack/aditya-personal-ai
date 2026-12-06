import json
import os
from datetime import datetime
from pathlib import Path

import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="Aditya Personal AI",
    page_icon="🚀",
    layout="wide",
)

MEMORY_FILE = Path("aditya_chats.json")
OWNER_PIN = os.environ.get("ADITYA_PIN", "1234")
MODEL_NAME = "gemini-3.5-flash-lite"

SYSTEM_INSTRUCTION = """
You are Aditya's private personal AI assistant, built exclusively for Aditya.
Never act as a public bot for anyone else.
Give clear, sharp, practical answers in the same language Aditya uses (Hindi or English).
When Aditya asks for 3D models or projects (rockets, satellites, robots, drones), generate clean, ready-to-run Python (Blender bpy), Three.js, or OpenSCAD scripts with brief setup steps.
"""


def load_all_chats() -> dict:
    if MEMORY_FILE.exists():
        try:
            data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "sessions" in data:
                return data
        except Exception:
            pass
    first_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    return {
        "active_id": first_id,
        "sessions": {
            first_id: {
                "title": "New Chat",
                "messages": [],
            }
        },
    }


def save_all_chats(store: dict) -> None:
    try:
        MEMORY_FILE.write_text(
            json.dumps(store, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def build_contents(messages: list[dict], prompt: str) -> list[types.Content]:
    contents: list[types.Content] = []
    for msg in messages[-20:]:
        role = msg.get("role")
        text = msg.get("text", "")
        if role in ("user", "model") and text:
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=text)],
                )
            )
    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=prompt)],
        )
    )
    return contents


def unlock_screen() -> bool:
    if st.session_state.get("unlocked"):
        return True
    st.title("🔒 Aditya Personal AI")
    pin = st.text_input("PIN दर्ज करें", type="password")
    if st.button("Unlock"):
        if pin == OWNER_PIN:
            st.session_state["unlocked"] = True
            st.rerun()
        else:
            st.error("गलत PIN")
    return False


def get_api_key() -> str | None:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY")


def main() -> None:
    if not unlock_screen():
        return

    api_key = get_api_key()
    if not api_key:
        st.error("Streamlit Secrets में GEMINI_API_KEY सेट नहीं है।")
        return

    if "store" not in st.session_state:
        st.session_state.store = load_all_chats()

    store = st.session_state.store
    active_id = store.get("active_id")
    if active_id not in store.get("sessions", {}):
        active_id = next(iter(store["sessions"]))
        store["active_id"] = active_id

    with st.sidebar:
        st.title("💬 Chats")
        if st.button("➕ New Chat", use_container_width=True):
            new_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            store["sessions"][new_id] = {"title": "New Chat", "messages": []}
            store["active_id"] = new_id
            save_all_chats(store)
            st.rerun()

        for sid, sdata in reversed(list(store["sessions"].items())):
            label = sdata.get("title") or "New Chat"
            if st.button(label, key=f"chat_{sid}", use_container_width=True):
                store["active_id"] = sid
                save_all_chats(store)
                st.rerun()

    current_session = store["sessions"][active_id]
    messages = current_session["messages"]

    st.title("🚀 आपका निजी असिस्टेंट")
    st.caption("3D प्रोजेक्ट्स (रॉकेट, सैटेलाइट, रोबोट, ड्रोन) और कोडिंग के लिए")

    for msg in messages:
        with st.chat_message(msg.get("role", "assistant")):
            st.markdown(msg.get("text", ""))

    prompt = st.chat_input("यहाँ लिखें या कोई 3D / कोडिंग कमांड दें...")
    if prompt:
        messages.append({"role": "user", "text": prompt})
        if current_session["title"] == "New Chat":
            current_session["title"] = prompt[:28]
        save_all_chats(store)

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("सोच रहा हूँ..."):
                try:
                    client = genai.Client(api_key=api_key)
                    response = client.models.generate_content(
                        model=MODEL_NAME,
                        contents=build_contents(messages[:-1], prompt),
                        config=types.GenerateContentConfig(
                            system_instruction=SYSTEM_INSTRUCTION,
                        ),
                    )
                    reply = response.text or "कोई जवाब नहीं मिला।"
                except Exception as e:
                    reply = f"Error: {e}"

                st.markdown(reply)
                messages.append({"role": "model", "text": reply})
                save_all_chats(store)


if __name__ == "__main__":
    main()
