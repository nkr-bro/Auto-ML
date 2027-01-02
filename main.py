from urllib import request

import numpy as np
from fastapi import Form
from fastapi import FastAPI
from fastapi import Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi import UploadFile,File
from fastapi import HTTPException
import pandas as pd
import joblib
import psutil
from database import get_last
from sklearn.metrics._plot import regression

from database  import init_db
from fastapi.responses import FileResponse
from scipy.cluster.hierarchy import average
from sklearn.metrics import accuracy_score
from sklearn.metrics import precision_score
from sklearn.metrics import recall_score
from sklearn.metrics import f1_score
from sklearn.metrics import mean_squared_error
from sklearn.metrics import mean_absolute_error
from sklearn.metrics import r2_score
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
import os
from database import save_history
from starlette.middleware.sessions import SessionMiddleware
from sklearn.base import clone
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
from database import get_history
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
init_db()
app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ["SESSION_SECRET"],
    same_site = "lax",
    https_only=False,

)
from database import get_model
import json
templates = Jinja2Templates(directory="templates")
def get_s_id(request: Request):
    if "session_id" in request.session:
        return request.session["session_id"]
    else:
        request.session["session_id"] = str(uuid.uuid4())
        return request.session["session_id"]
@app.get("/")
async def index(request: Request):
    get_s_id(request)
    print(get_s_id(request))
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
    request.session["current_data_id"] = data_id
    df.to_csv(f"uploads/{data_id}.csv", index=False)
    data =  {"rows" : df.shape[0],"colums" : df.shape[1] , "colum_name" : df.columns.tolist() , "data_type" : df.dtypes.astype(str).to_dict() , "mis_value" : df.isnull().sum().to_dict(),"duplicat" : int(df.duplicated().sum()),"statistic" : statistic,"preview" : df.head(10).values.tolist(),"data_id" : data_id}
    return templates.TemplateResponse(
        request=request,
        name="analysis.html",
        context=data,
    )

@app.post("/train")
async def train(request: Request,target:str = Form(...),train_name:str = Form(...),data_id : str = Form(...)):
    ses_id = get_s_id(request)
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
    if train_name == "regression":
        x_train,x_test,y_train,y_test = train_test_split(x,y,test_size=0.2,random_state=42)
    else:
        test_count = np.ceil(len(y) * 0.2)
        train_count = len(y) - test_count
        class_count = y.nunique()
        if test_count < class_count or train_count < class_count:
            raise HTTPException(status_code=400, detail="train count not valid")
        x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.2, random_state=42,stratify=y)
    if train_name == "regression":
        if not pd.api.types.is_numeric_dtype(y):
            raise HTTPException(status_code=400, detail="y is not numeric")
    else:
        if y.nunique() < 2:
            raise HTTPException(status_code=400, detail="y_train must have at least 2 classes")
        if y.value_counts().min() < 2:
            raise HTTPException(status_code=400, detail="y_train must have at least 2 classes")
    if train_name == "regression":
        models = {
            "Linear Regression" : LinearRegression(),
            "Ridge" : Ridge(),
            "Decision Tree" : DecisionTreeRegressor(random_state=42),
            "Random Forest" : RandomForestRegressor(random_state=42),
            "Gradient Boosting" : GradientBoostingRegressor(random_state=42),
        }
    else:
        models = {
            "Logistic Regression" : LogisticRegression(),
            "KNN" : KNeighborsClassifier(),
            "Decision Tree" : DecisionTreeClassifier(random_state=42),
            "Random Forest" : RandomForestClassifier(random_state=42),
            "Gradient Boosting" : GradientBoostingClassifier(random_state=42),
        }
    l = []
    model = {}
    for i,m in models.items():
        model_p = Pipeline([
            ("preprocessor" ,clone(preprocessor)),
            ("model" , m )
        ])
        model_p.fit(x_train,y_train)
        model[i] = model_p
        if train_name == "regression":
            y_pred = model_p.predict(x_test)
            print(y_pred)
            print(i)
            mae = mean_absolute_error(y_test,y_pred)
            mse = mean_squared_error(y_test,y_pred)
            rmse = np.sqrt(mean_squared_error(y_test,y_pred))
            r2 = r2_score(y_test,y_pred)

            print(mae)
            print(mse)
            print(rmse)
            print(r2)
            l.append({"name" : i,
                      "mse" : mse,
                      "rmse" : rmse,
                      "r2" : r2,
                      "mae" : mae,
                      })


        else:
            y_pred = model_p.predict(x_test)
            accuracy = accuracy_score(y_test,y_pred)
            precision = precision_score(y_test,y_pred,average = "weighted",zero_division = 0)
            recall = recall_score(y_test,y_pred,average = "weighted",zero_division = 0)
            f1 = f1_score(y_test,y_pred,average = "weighted",zero_division = 0)
            l.append({"name" : i,
                      "accuracy" : accuracy,
                      "precision" : precision,
                      "recall" : recall,
                      "f1" : f1,})


    print(l)


    if train_name == "regression":
        l.sort(key=lambda x: x["rmse"])
    else:
        l.sort(key=lambda x: x["f1"] ,reverse=True)
    best_m = l[0]
    b_n = best_m["name"]
    b_m = model[b_n]
    model_id = str(uuid.uuid4())

    joblib.dump(b_m, f"models/{model_id}.joblib")
    r_df = pd.DataFrame(l)
    r_df.to_csv(f"models/{model_id}.csv" , index = False)
    save_history(
        model_id = model_id,
        data_id = data_id,
        train_name = train_name,
        target = target,
        rows = df.shape[0],
        features = x.shape[1],
        best_model= b_n,
        results=l,
        session_id=ses_id
    )
    if train_name == "regression":
        max_rmse = max([x["rmse"] for x in l])
    else:
        max_rmse = 0
    print(best_m)
    print(l)
    data = {
        "result" : l,
        "best_m" : best_m,
        "train_name" : train_name,
        "target" : target,
        "rows" : df.shape[0],
        "features" : x.shape[1],
        "max_rmse" : max_rmse,
        "model_id" : model_id,
    }

    return templates.TemplateResponse(request,name="result.html", context= data)



@app.get("/download/{model_id}")
async def download_file(model_id: str):
    try:
        uuid.UUID(model_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="invalid model id")


    file_path = f"models/{model_id}.joblib"
    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="model not found")


    return FileResponse(path = file_path, media_type="application/octet-stream" ,filename=f"{model_id}.joblib")

@app.get("/download_result/{model_id}")
async def download_result(model_id: str):
    try:
        uuid.UUID(model_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="invalid model id")

    file_p = f"models/{model_id}.csv"

    if not os.path.isfile(file_p):
        raise HTTPException(status_code=404, detail="model not found")

    return FileResponse(path = file_p, media_type="text/csv", filename=f"{model_id}.csv")


@app.get("/history")
async def history(request: Request):
    ses_id = get_s_id(request)
    h = get_history(ses_id)

    return templates.TemplateResponse(request = request,name = "history.html", context= {"history" : h})


@app.get("/history/{model_id}")
async def history_model(request: Request, model_id: str):
    ses_id = get_s_id(request)
    h = get_model(model_id  , ses_id)
    if h is None:
        raise HTTPException(status_code=404, detail="model not found")

    results = json.loads(h["results"])

    best_m = results[0]


    if h["train_name"] == "regression":
        max_rmse = max([x["rmse"] for x in results])
    else:
        max_rmse = 0

    data = {
        "result" : results,
        "best_m" : best_m,
        "train_name" : h["train_name"],
        "target" : h["target"],
        "rows" : h["rows"],
        "features" : h["features"],
        "max_rmse" : max_rmse,
        "model_id" : model_id,

    }

    return templates.TemplateResponse(request = request,name = "result.html", context= data)



@app.get("/dashboard")
async def dashboard(request: Request):
    ses_id = get_s_id(request)

    d = request.session.get("current_data_id")
    h = get_last(ses_id, d)

    if h is None:
        return templates.TemplateResponse(
            request=request,
            name = "no_dashboard.html",
        )

    results = json.loads(h["results"])
    best_m = results[0]

    if h["train_name"] == "regression":
        max_rmse = max([x["rmse"] for x in results])
    else:
        max_rmse = 0
    data = {
        "result": results,
        "best_m": best_m,
        "train_name": h["train_name"],
        "target": h["target"],
        "rows": h["rows"],
        "features": h["features"],
        "max_rmse": max_rmse,
        "model_id": h["model_id"],
    }

    return templates.TemplateResponse(request=request,name = "result.html", context= data)

@app.get("/status")
async def status():
    return {
        "cpu" : psutil.cpu_percent(),
        "ram" : psutil.virtual_memory().percent,
    }
