# 🎙️ Voice Agent – 30 Days Challenge

A **full-stack AI-powered voice conversational agent** built for the *30 Days of AI Voice Agents* challenge.  
This project guides you from a basic HTML page to a fully functional **LLM-powered, voice-interactive AI assistant** featuring speech-to-text (STT), text-to-speech (TTS), chat history, error handling, and a polished UI.

---

## 📌 Overview

The **Voice Agent** enables real-time voice conversations with an AI assistant.  
Key features:
- Voice recording in the browser
- Speech-to-Text transcription (AssemblyAI)
- LLM-powered responses (Google Gemini API)
- Text-to-Speech conversion (Murf API)
- Persistent chat history per session
- Robust error handling
- Responsive, minimal UI

---

## 🛠️ Tech Stack

**Backend:**
- Python 3.x
- FastAPI (REST API)
- AssemblyAI SDK (STT)
- Murf API (TTS)
- Google Gemini API (LLM)

**Frontend:**
- HTML, CSS, JavaScript
- MediaRecorder API (voice recording)
- Fetch API (server communication)

---

## 📅 Progress Timeline

| Day      | Task Summary                                                        |
|----------|---------------------------------------------------------------------|
| **Day 1**  | Project setup – FastAPI backend, basic HTML + JS frontend           |
| **Day 2**  | `/tts/generate` endpoint for Murf API TTS                          |
| **Day 3**  | Frontend text field & audio playback from TTS                      |
| **Day 4**  | Echo Bot v1 – Record & local playback                              |
| **Day 5**  | Upload recorded audio to server (`/upload`)                        |
| **Day 6**  | `/transcribe/file` – Server-side transcription (AssemblyAI)        |
| **Day 7**  | Echo Bot v2 – STT → TTS (Murf playback)                           |
| **Day 8**  | `/llm/query` – Text input to LLM API (Gemini)                      |
| **Day 9**  | Full pipeline: Audio → STT → LLM → TTS                             |
| **Day 10** | Chat history per `session_id` – `/agent/chat/{session_id}`         |
| **Day 11** | Error handling for STT, LLM, and TTS failures                      |
| **Day 12** | UI revamp – single record button, auto-play audio                  |

---

## 📂 Project Structure

```
voice-agent/
├── backend/
│   ├── main.py           # FastAPI app
│   ├── requirements.txt  # Backend dependencies
│   ├── .env.example      # API keys template
│   ├── uploads/          # Temporary audio storage
├── frontend/
│   ├── index.html        # Main UI
│   ├── styles.css        # UI styles
│   ├── script.js         # Frontend logic
└── README.md
```

---

## ⚙️ Getting Started

**1️⃣ Set up backend**
```bash
cd backend
python -m venv venv
source venv/bin/activate   # macOS/Linux
venv\Scripts\activate      # Windows
pip install -r requirements.txt
```

**2️⃣ Configure API keys**  
Create a `.env` file in the backend directory:
```
MURF_API_KEY=your_murf_key
ASSEMBLYAI_API_KEY=your_assemblyai_key
GEMINI_API_KEY=your_gemini_key
```

**3️⃣ Run the backend**
```bash
uvicorn main:app --reload
```
Backend runs at: [http://localhost:8000](http://localhost:8000)

---

## 🚀 How to Use

1. Click 🎤 **Record** to start recording your question.
2. Click ⏹ **Stop** to send your audio to the agent.
3. The system will:
    - Transcribe your voice to text
    - Pass it to the LLM for a response
    - Convert the response to speech
    - Play the AI's spoken reply automatically
4. Continue the conversation; context is remembered per session.

---

## 🔐 API Keys & Security

- **Never commit `.env` files to GitHub.**
- Use `.env.example` to share the format without secrets.
- Store API keys securely; avoid exposing them in frontend code.

---

## 💡 Features

- 🎙️ **Voice Recording** – Browser-based audio capture
- 🗣️ **Speech-to-Text** – Accurate transcription (AssemblyAI)
- 🤖 **LLM Responses** – Context-aware replies (Gemini)
- 🔊 **Text-to-Speech** – Natural voices (Murf)
- 📝 **Chat History** – Session-based memory
- ⚠️ **Error Handling** – Fallback responses for API failures
- 🎨 **Responsive UI** – Minimal, interactive design

