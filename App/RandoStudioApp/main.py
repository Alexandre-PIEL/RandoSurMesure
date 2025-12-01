from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import networkx
import requests
import uvicorn

STATIC_PATH = "static"

app = FastAPI()

app.mount("/static", StaticFiles(directory=STATIC_PATH), name="static")

@app.get("/", response_class=HTMLResponse)
def home():
    return FileResponse("static/index.html")

def create_graph():
    graph = networkx.Graph()

@app.get("/hiking-route/{hiking_route_ref}")
def get_hiking_route(hiking_route_ref):
    url = "http://127.0.0.1:8080/hiking-route/" + hiking_route_ref
    response = requests.get(url)
    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail=response.text)
    return response.json() 

if __name__ == "__main__":
    uvicorn.run("main:app", port=8000, reload=True)
