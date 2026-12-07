from pathlib import Path
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from currency_project.agent import convert, AgentError

# SEEMA
BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="Currency Converter Agent", description="AI-powered natural language currency converter")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request=request,name="index.html",context={"result":None,"error":None,"query":""})

@app.post("/", response_class=HTMLResponse)
def submit(request: Request, query: str = Form(...)):
    if not query.strip():
        return templates.TemplateResponse(request=request,name="index.html",context={"error":"Please enter a currency conversion request.","result":None,"query":query})
    try:
        result = convert(query)
        return templates.TemplateResponse(request=request,name="index.html",context={"result":result,"error":None,"query":query})
    except AgentError as e:
        return templates.TemplateResponse(request=request,name="index.html",context={"result":None,"error":str(e),"query":query})
    except Exception:
        return templates.TemplateResponse(request=request,name="index.html",context={"result":None,"error":"An unexpected error occurred. Please try again.","query":query})
