import numpy as np
from fastapi import Form
from fastapi import FastAPI
from fastapi import Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi import UploadFile,File
from fastapi import HTTPException
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
import os
from sklearn.linear_model import LinearRegression
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler
import uuid
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.linear_model import Ridge
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.ensemble import GradientBoostingRegressor, GradientBoostingClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.model_selection import  train_test_split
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
    file_path = f"uploads/{data_id}.csv"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not exist")


    df = pd.read_csv(file_path)
    if target not in df.columns:
        raise HTTPException(status_code=400, detail="Target not exist")

    y = df[target]
    f = df.drop(columns=[target])
    x = f

    if x.shape[1] == 0:
        raise HTTPException(status_code=400, detail="X not valid")
    if df.shape[0] < 10:
        raise HTTPException(status_code=400, detail="X too small")
    if y.isnull().any():
        raise HTTPException(status_code=400, detail="Y not valid")

    if train_name not in ["regression" , "classification"]:
        raise HTTPException(status_code=400, detail="train name not valid")

    num_col = x.select_dtypes(include="number").columns.tolist()
    cat_col = x.select_dtypes(exclude="number").columns.tolist()
    print(num_col)
    print(cat_col)

    num_imputer = SimpleImputer(strategy="median")
    cat_imputer = SimpleImputer(strategy="constant", fill_value="missing")
    encoder = OneHotEncoder(handle_unknown="ignore")
    scaler = StandardScaler()
    num_pipeline = Pipeline([
        ("imputer" , num_imputer ),
        ("scaler" , scaler)
    ])

    cat_pipeline = Pipeline([
        ("imputer" , cat_imputer ),
        ("onehot" , encoder ),
    ])

    preprocessor = ColumnTransformer(
        [
            (
                "num",num_pipeline,num_col
            ),
            (
                "cat",cat_pipeline,cat_col
            )
        ]
    )

    x_train,x_test,y_train,y_test = train_test_split(x,y,test_size=0.2,random_state=42)

    if train_name == "regression":
        models = {
            "Linear Regression" : LinearRegression(),
            "Ridge" : Ridge(),
        }
    else:
        models = {
            "Logistic Regression" : LogisticRegression(),
            "KNN" : KNeighborsClassifier(),
        }
    for i,m in models.items():
        model_p = Pipeline([
            ("preprocessor" ,preprocessor),
            ("model" , m )
        ])
        model_p.fit(x_train,y_train)
        y_pred = model_p.predict(x_test)
        print(y_pred)
        print(i)

