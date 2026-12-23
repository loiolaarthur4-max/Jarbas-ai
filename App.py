import hashlib
import streamlit as st
from google import genai
from google.genai import errors, types

st.set_page_config(page_title="Agente", page_icon="🤖")

st.session_state.setdefault("messages", [])
st.session_state.setdefault("transcript", "")
st.session_state.setdefault("last_audio_hash", "")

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
        st.session_state.transcript = ""
        st.session_state.last_audio_hash = ""
        st.rerun()

st.title("Agente")

with st.expander("🎙️ Microfone (transcrever)", expanded=True):
    audio = st.audio_input("Grave sua voz")
    audio_bytes = audio.getvalue() if audio is not None else b""
    audio_hash = hashlib.sha256(audio_bytes).hexdigest() if audio_bytes else ""

    col_t1, col_t2 = st.columns(2)
    with col_t1:
        transcrever_btn = st.button(
            "Transcrever áudio",
            disabled=(not audio_bytes),
            use_container_width=True,
        )
    with col_t2:
        enviar_voz_btn = st.button(
            "Enviar transcrição ao chat",
            disabled=(not st.session_state.transcript.strip()),
            use_container_width=True,
        )

    if transcrever_btn and audio_bytes:
        if not api_key:
            st.error("Cole sua Gemini API Key na barra lateral.")
        elif audio_hash == st.session_state.last_audio_hash and st.session_state.transcript:
            st.info("Esse áudio já foi transcrito.")
        else:
            with st.spinner("Transcrevendo..."):
                try:
                    with genai.Client(api_key=api_key) as client:
                        audio_part = types.Part.from_bytes(
                            data=audio_bytes,
                            mime_type=audio.type or "audio/wav",
                        )
                        resp = client.models.generate_content(
                            model=model_name,
                            contents=[
                                audio_part,
                                "Output ONLY the verbatim spoken words from the audio in Portuguese. No quotes, no explanations.",
                            ],
                            config=types.GenerateContentConfig(temperature=0),
                        )
                    st.session_state.transcript = (resp.text or "").strip().strip('"')
                    st.session_state.last_audio_hash = audio_hash
                    st.rerun()
                except errors.APIError as e:
                    st.error(f"Erro da API ({e.code}): {e.message}")
                except Exception as e:
                    st.error(f"Erro ao transcrever: {e}")

    st.session_state.transcript = st.text_area(
        "Transcrição",
        value=st.session_state.transcript,
        height=75,
        placeholder="O texto transcrito aparece aqui...",
    )

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt_texto = st.chat_input("Digite algo...")
prompt = None
if enviar_voz_btn and st.session_state.transcript.strip():
    prompt = st.session_state.transcript.strip()
    st.session_state.transcript = ""
elif prompt_texto:
    prompt = prompt_texto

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
