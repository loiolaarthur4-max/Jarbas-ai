import streamlit as st
from google import genai
from google.genai import errors, types

st.set_page_config(page_title="Agente", page_icon="🤖")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "transcript" not in st.session_state:
    st.session_state.transcript = ""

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
        st.rerun()

st.title("Agente")

# --- Interface de microfone e transcrição ---
with st.expander("🎙️ Microfone (transcrever)", expanded=True):
    audio = st.audio_input("Grave sua voz")
    col_t1, col_t2 = st.columns(2)
    with col_t1:
        transcrever_btn = st.button(
            "Transcrever áudio",
            disabled=(audio is None),
            use_container_width=True,
        )
    with col_t2:
        enviar_voz_btn = st.button(
            "Enviar transcrição ao chat",
            disabled=(not st.session_state.transcript.strip()),
            use_container_width=True,
        )

    if transcrever_btn and audio is not None:
        if not api_key:
            st.error("Cole sua Gemini API Key na barra lateral.")
        else:
            with st.spinner("Transcrevendo..."):
                try:
                    with genai.Client(api_key=api_key) as client:
                        audio_part = types.Part.from_bytes(
                            data=audio.getvalue(),
                            mime_type=audio.type or "audio/wav",
                        )
                        resp = client.models.generate_content(
                            model=model_name,
                            contents=[
                                "Transcreva exatamente o que foi dito neste áudio em português. Retorne apenas o texto transcrito.",
                                audio_part,
                            ],
                        )
                    st.session_state.transcript = (resp.text or "").strip()
                    st.rerun()
                except errors.APIError as e:
                    st.error(f"Erro da API ({e.code}): {e.message}")
                except Exception as e:
                    st.error(f"Erro ao transcrever: {e}")

    transcript_edit = st.text_area(
        "Transcrição",
        value=st.session_state.transcript,
        height=75,
        placeholder="O texto transcrito aparece aqui...",
    )
    st.session_state.transcript = transcript_edit

# --- Histórico ---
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
