from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from murf import Murf
from dotenv import load_dotenv
import os
from fastapi import UploadFile, File
from pathlib import Path
import assemblyai as aai 
import google.generativeai as genai
from fastapi import Form
from typing import Optional
from fastapi import Request
from typing import Optional
import tempfile
from fastapi.responses import FileResponse
from gtts import gTTS
from fastapi import WebSocket, WebSocketDisconnect

FALLBACK_AUDIO = "aathadu-auidio.mp3"

# Pre-generate fallback.mp3 if it doesn't exist
if not os.path.exists(FALLBACK_AUDIO):
    tts = gTTS("I'm having trouble connecting right now")
    tts.save(FALLBACK_AUDIO)


load_dotenv()
MURF_API_KEY = os.getenv("MURF_API_KEY")

# Load AssemblyAI key
ASSEMBLYAI_API_KEY = os.getenv("ASSEMBLYAI_API_KEY")

# Setup the transcriber
aai.settings.api_key = ASSEMBLYAI_API_KEY
transcriber = aai.Transcriber()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)
class LLMQueryRequest(BaseModel):
    text: str


app = FastAPI()
# Simple in-memory datastore for chat history
chat_histories = {}  # { session_id: [{"role": "user"/"assistant", "content": "..."}, ...]}

def get_chat_history(session_id):
    return chat_histories.get(session_id, [])

def append_to_history(session_id, role, content):
    if session_id not in chat_histories:
        chat_histories[session_id] = []
    chat_histories[session_id].append({"role": role, "content": content})


# Serve index.html manually at root
@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/frontend/index.html")

# Serve static files (like CSS, JS)
app.mount("/frontend", StaticFiles(directory="frontend",html=True), name="static")

@app.get("/ping")
def ping():
    return {"message": "Server is running!"}

class TTSRequest(BaseModel):
    text: str
    voiceId: str = "en-UK-peter"
    style: str = "Conversational"

@app.post("/tts")
def generate_tts(request: TTSRequest):
    try:
        client = Murf(api_key=MURF_API_KEY)
        response = client.text_to_speech.generate(
            text=request.text,
            voice_id=request.voiceId
        )
        return {"audio_url": response.audio_file}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {str(e)}")

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

@app.post("/upload-audio")
async def upload_audio(file: UploadFile = File(...)):
    try:
        file_location = UPLOAD_DIR / file.filename
        with open(file_location, "wb") as f:
            f.write(await file.read())

        return {
            "filename": file.filename,
            "content_type": file.content_type,
            "size": file_location.stat().st_size
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@app.post("/transcribe/file")
async def transcribe_audio(file: UploadFile = File(...)):
    try:
        audio_bytes = await file.read()
        transcript = transcriber.transcribe(audio_bytes)

        return {
            "transcription": transcript.text
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")
    


from fastapi import Request



@app.post("/llm/query")
async def query_llm(request: Request):
    try:
        content_type = request.headers.get("content-type", "")
        file_bytes = None
        input_text = None

        # Handle multipart/form-data
        if content_type.startswith("multipart/form-data"):
            form = await request.form()
            if "file" in form and form["file"].filename:
                try:
                    upload_file: UploadFile = form["file"]
                    file_bytes = await upload_file.read()
                    transcript = transcriber.transcribe(file_bytes)
                    input_text = transcript.text
                except Exception as e:
                    print("STT error:", e)
                    return FileResponse(FALLBACK_AUDIO, media_type="audio/mpeg")

            if "text" in form:
                input_text = form["text"]

        elif content_type.startswith("application/json"):
            body = await request.json()
            input_text = body.get("text", "").strip()

        else:
            raise HTTPException(status_code=400, detail="Unsupported content type")

        if not input_text:
            raise HTTPException(status_code=400, detail="No input text found")

        # LLM
        try:
            prompt = f"You are a friendly AI assistant. User said: '{input_text}'"
            model = genai.GenerativeModel("gemini-1.5-flash")
            llm_response = model.generate_content(prompt)
            gemini_text = getattr(llm_response, "text", "No response from Gemini.")
        except Exception as e:
            print("LLM error:", e)
            return FileResponse(FALLBACK_AUDIO, media_type="audio/mpeg")

        # TTS
        try:
            def chunk_text(text, max_len=3000):
                return [text[i:i+max_len] for i in range(0, len(text), max_len)]

            text_chunks = chunk_text(gemini_text)
            client = Murf(api_key=MURF_API_KEY)
            audio_urls = []

            for chunk in text_chunks:
                tts_response = client.text_to_speech.generate(
                    text=chunk,
                    voice_id="en-UK-peter"
                )
                audio_urls.append(tts_response.audio_file)
        except Exception as e:
            print("TTS error:", e)
            return FileResponse(FALLBACK_AUDIO, media_type="audio/mpeg")

        return {"gemini_text": gemini_text, "audio_urls": audio_urls}

    except Exception as e:
        print("Unexpected error:", e)
        return FileResponse(FALLBACK_AUDIO, media_type="audio/mpeg")
    # try:
    #     content_type = request.headers.get("content-type", "")

    #     file_bytes = None
    #     input_text = None

    #     # Handle multipart/form-data
    #     if content_type.startswith("multipart/form-data"):
    #         form = await request.form()
    #         if "file" in form and form["file"].filename:
    #             upload_file: UploadFile = form["file"]
    #             file_bytes = await upload_file.read()
    #         if "text" in form:
    #             input_text = form["text"]

    #     # Handle application/json
    #     elif content_type.startswith("application/json"):
    #         body = await request.json()
    #         input_text = body.get("text", "").strip()
    #         if not input_text:
    #             raise HTTPException(status_code=400, detail="Text input is empty")


    #     else:
    #         raise HTTPException(status_code=400, detail="Unsupported content type")

    #     # Step 1: Transcribe if audio provided
    #     if file_bytes:
    #         transcript = transcriber.transcribe(file_bytes)
    #         input_text = transcript.text

    #     if not input_text:
    #         raise HTTPException(status_code=400, detail="No input text found")

    #     # Step 2: LLM
    #     prompt = f"""
    #     You are a friendly AI voice assistant. 
    #     Respond naturally and conversationally to the following user message. 
    #     Keep your answer clear and concise, under 200 words if possible.

    #     User said: "{input_text}"
    #     """
    #     model = genai.GenerativeModel("gemini-1.5-flash")
    #     llm_response = model.generate_content(prompt)

    #     if hasattr(llm_response, "text"):
    #         gemini_text = llm_response.text
    #     elif hasattr(llm_response, "candidates"):
    #         gemini_text = llm_response.candidates[0].content.parts[0].text
    #     else:
    #         gemini_text = "No response from Gemini."

    #     # Step 3: Murf chunking
    #     def chunk_text(text, max_len=3000):
    #         return [text[i:i+max_len] for i in range(0, len(text), max_len)]

    #     text_chunks = chunk_text(gemini_text)
    #     client = Murf(api_key=MURF_API_KEY)
    #     audio_urls = []

    #     for chunk in text_chunks:
    #         tts_response = client.text_to_speech.generate(
    #             text=chunk,
    #             voice_id="en-UK-peter"
    #         )
    #         audio_urls.append(tts_response.audio_file)

    #     return {
    #         "gemini_text": gemini_text,
    #         "audio_urls": audio_urls
    #     }

    # except Exception as e:
    #     raise HTTPException(status_code=500, detail=f"LLM query failed: {str(e)}")



    




# @app.post("/agent/chat/{session_id}")
# async def agent_chat(session_id: str, request: Request):
#     try:
#         content_type = request.headers.get("content-type", "")
#         file_bytes = None
#         input_text = None

#         # Handle multipart/form-data
#         if content_type.startswith("multipart/form-data"):
#             form = await request.form()
#             if "file" in form and hasattr(form["file"], "filename"):
#                 upload_file: UploadFile = form["file"]
#                 file_bytes = await upload_file.read()
#             if "text" in form:
#                 input_text = form["text"].strip()

#         # Handle application/json
#         elif content_type.startswith("application/json"):
#             body = await request.json()
#             input_text = body.get("text", "").strip()

#         else:
#             raise HTTPException(status_code=400, detail="Unsupported content type")

#         # Step 1: Transcribe if audio provided
#         if file_bytes:
#             transcript = transcriber.transcribe(file_bytes)
#             input_text = transcript.text

#         if not input_text:
#             raise HTTPException(status_code=400, detail="No input text found")

#         # Step 2: Append user message to history
#         append_to_history(session_id, "user", input_text)

#         # Step 3: Combine history into a prompt
#         history_text = ""
#         for msg in get_chat_history(session_id):
#             role = "User" if msg["role"] == "user" else "Assistant"
#             history_text += f"{role}: {msg['content']}\n"

#         prompt = f"""
# You are a friendly AI voice assistant.
# Continue the conversation naturally based on the following history:

# {history_text}

# Assistant:
# """

#         # Step 4: Call Gemini
#         model = genai.GenerativeModel("gemini-1.5-flash")
#         llm_response = model.generate_content(prompt)

#         if hasattr(llm_response, "text"):
#             gemini_text = llm_response.text
#         elif hasattr(llm_response, "candidates"):
#             gemini_text = llm_response.candidates[0].content.parts[0].text
#         else:
#             gemini_text = "No response from Gemini."

#         # Step 5: Append assistant reply to history
#         append_to_history(session_id, "assistant", gemini_text)

#         # Step 6: Murf TTS with chunking
#         def chunk_text(text, max_len=3000):
#             return [text[i:i+max_len] for i in range(0, len(text), max_len)]

#         text_chunks = chunk_text(gemini_text)
#         client = Murf(api_key=MURF_API_KEY)
#         audio_urls = []

#         for chunk in text_chunks:
#             tts_response = client.text_to_speech.generate(
#                 text=chunk,
#                 voice_id="en-UK-peter"
#             )
#             audio_urls.append(tts_response.audio_file)

#         return {
#             "gemini_text": gemini_text,
#             "audio_urls": audio_urls,
#             "history": get_chat_history(session_id)
#         }

#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Agent chat failed: {str(e)}")

@app.post("/agent/chat/{session_id}")
async def agent_chat(session_id: str, request: Request):
    try:
        content_type = request.headers.get("content-type", "")
        file_bytes = None
        input_text = None

        if content_type.startswith("multipart/form-data"):
            form = await request.form()
            if "file" in form and hasattr(form["file"], "filename"):
                try:
                    upload_file: UploadFile = form["file"]
                    file_bytes = await upload_file.read()
                    transcript = transcriber.transcribe(file_bytes)
                    input_text = transcript.text
                except Exception as e:
                    print("STT error:", e)
                    return FileResponse(FALLBACK_AUDIO, media_type="audio/mpeg")

            if "text" in form:
                input_text = form["text"].strip()

        elif content_type.startswith("application/json"):
            body = await request.json()
            input_text = body.get("text", "").strip()

        else:
            raise HTTPException(status_code=400, detail="Unsupported content type")

        if not input_text:
            raise HTTPException(status_code=400, detail="No input text found")

        append_to_history(session_id, "user", input_text)

        history_text = ""
        for msg in get_chat_history(session_id):
            role = "User" if msg["role"] == "user" else "Assistant"
            history_text += f"{role}: {msg['content']}\n"

        try:
            prompt = f"You are a friendly AI assistant. Continue the conversation naturally based on the following history:\n{history_text}\nAssistant:"
            model = genai.GenerativeModel("gemini-1.5-flash")
            llm_response = model.generate_content(prompt)
            gemini_text = getattr(llm_response, "text", "No response from Gemini.")
        except Exception as e:
            print("LLM error:", e)
            return FileResponse(FALLBACK_AUDIO, media_type="audio/mpeg")

        append_to_history(session_id, "assistant", gemini_text)

        try:
            def chunk_text(text, max_len=3000):
                return [text[i:i+max_len] for i in range(0, len(text), max_len)]

            text_chunks = chunk_text(gemini_text)
            client = Murf(api_key=MURF_API_KEY)
            audio_urls = []

            for chunk in text_chunks:
                tts_response = client.text_to_speech.generate(
                    text=chunk,
                    voice_id="en-UK-peter"
                )
                audio_urls.append(tts_response.audio_file)
        except Exception as e:
            print("TTS error:", e)
            return FileResponse(FALLBACK_AUDIO, media_type="audio/mpeg")

        return {
            "gemini_text": gemini_text,
            "audio_urls": audio_urls,
            "history": get_chat_history(session_id)
        }

    except Exception as e:
        print("Unexpected error:", e)
        return FileResponse(FALLBACK_AUDIO, media_type="audio/mpeg")


from fastapi import WebSocket, WebSocketDisconnect

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()   # receive message from client
            print(f"Received: {data}")
            await websocket.send_text(f"Echo: {data}")  # echo back
    except WebSocketDisconnect:
        print("Client disconnected")
