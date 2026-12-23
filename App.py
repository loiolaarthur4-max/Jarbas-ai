import streamlit as st
from google import genai
from google.genai import errors, types

st.set_page_config(page_title="Agente", page_icon="🤖")

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    api_key = st.text_input("Gemini API Key", type="password").strip()
    model_name = st.selectbox(
        "Modelo",
        ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
        index=0,
    )
    instruction = st.text_area(
        "Instrução",
        value="Você é um agente útil e direto. Responda em português.",
    )
    if st.button("Limpar"):
        st.session_state.messages = []
        st.rerun()

st.title("Agente")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Digite algo...")

if prompt:
    if not api_key:
        st.error("Cole sua Gemini API Key na barra lateral.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            with genai.Client(api_key=api_key) as client:
                contents = [
                    types.Content(
                        role="user" if m["role"] == "user" else "model",
                        parts=[types.Part.from_text(text=m["content"])],
                    )
                    for m in st.session_state.messages
                ]
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(system_instruction=instruction),
                )
                reply = response.text or "(Sem resposta.)"
            st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
        except errors.APIError as e:
            st.error(f"Erro da API ({e.code}): {e.message}")
            st.session_state.messages.pop()
        except Exception as e:
            st.error(f"Erro: {e}")
            st.session_state.messages.pop()
