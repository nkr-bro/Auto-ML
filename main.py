from fastapi import Form
from fastapi import FastAPI
from fastapi import Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi import UploadFile,File
from fastapi import HTTPException
import pandas as pd
import uuid
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.post("/upload")
async def upload(request: Request,file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Not a CSV file")

    if file.size > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large")

    if file.size == 0:
        raise HTTPException(status_code=400, detail="File empty")
    try:
        df = pd.read_csv(file.file)
    except pd.errors.EmptyDataError:
        raise HTTPException(status_code=400, detail="File empty")
    except pd.errors.ParserError:
        raise HTTPException(status_code=400, detail="File empty")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File empty")
    statistic = df.describe().to_dict()
    print(statistic)
    data_id = str(uuid.uuid4())
    df.to_csv(f"uploads/{data_id}.csv", index=False)
    data =  {"rows" : df.shape[0],"colums" : df.shape[1] , "colum_name" : df.columns.tolist() , "data_type" : df.dtypes.astype(str).to_dict() , "mis_value" : df.isnull().sum().to_dict(),"duplicat" : int(df.duplicated().sum()),"statistic" : statistic,"preview" : df.head(5).values.tolist(),"data_id" : data_id}
    return templates.TemplateResponse(
        request=request,
        name="analysis.html",
        context=data,
    )

@app.post("/train")
async def train(target:str = Form(...),train_name:str = Form(...),data_id : str = Form(...)):
    print(target)
    print(train_name)
    print(data_id)

    try:
        uuid.UUID(data_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Data id not valid")
