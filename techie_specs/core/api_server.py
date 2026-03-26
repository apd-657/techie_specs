# core/api_server.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
import uvicorn, cv2, numpy as np
from core.config import CONFIG, load_contacts, save_contacts

app = FastAPI(title="TECHIE SPECS API")

# These are set by main.py after pipeline is initialized
pipeline = None

@app.get("/status")
def status():
    return {
        "night_mode": pipeline.night.night_mode if pipeline else False,
        "navigation_active": pipeline.navigator.active if pipeline else False,
        "language": CONFIG["LANGUAGE"],
    }

@app.post("/add_face")
async def add_face(name: str, file: UploadFile = File(...)):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    tmp = f"/tmp/{name}.jpg"
    cv2.imwrite(tmp, img)
    ok, msg = pipeline.faces.add_face(name, tmp)
    return {"success": ok, "message": msg}

@app.post("/navigate")
def navigate(dest_lat: float, dest_lon: float):
    if not pipeline:
        raise HTTPException(503, "Pipeline not ready")
    ok = pipeline.navigator.start_navigation(dest_lat, dest_lon)
    return {"success": ok}

@app.post("/emergency")
def trigger_emergency(reason: str = "API trigger"):
    if pipeline:
        pipeline.emergency.trigger_sos(reason)
    return {"status": "triggered"}

@app.get("/contacts")
def get_contacts():
    return load_contacts()

@app.post("/contacts")
def update_contacts(contacts: dict):
    save_contacts(contacts)
    return {"status": "saved"}

@app.post("/speak")
def speak(text: str):
    if pipeline:
        pipeline.voice.speak(text)
    return {"status": "speaking"}

def start_api(pipe_instance):
    global pipeline
    pipeline = pipe_instance
    uvicorn.run(app, host=CONFIG["API_HOST"], port=CONFIG["API_PORT"], log_level="warning")