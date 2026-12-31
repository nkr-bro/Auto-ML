from fastapi import FastAPI
from fastapi import Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi import UploadFile,File
from fastapi import HTTPException
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Not a CSV file")

    if file.size > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large")

    if file.size == 0:
        raise HTTPException(status_code=400, detail="File empty")

    else:
        return file.filename,file.size,file.content_type

