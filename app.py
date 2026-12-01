from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from database.db import Base, engine
from routes.api import router as api_router
import gradio as gr

# Automatically create database tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Investor Intelligence Platform")
templates = Jinja2Templates(directory="templates")
app.include_router(api_router)

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})



Base.metadata.create_all(bind=engine)

fastapi_app = FastAPI(title="AI Investor Intelligence Platform")
fastapi_app.include_router(web_router)
fastapi_app.include_router(api_router)

# Dummy Gradio Blocks required by Hugging Face Gradio SDK runner, mounted at /gradio
with gr.Blocks() as dummy_blocks:
    gr.Markdown("API Running")

# Mount Gradio at /gradio and keep your custom FastAPI dashboard at /
app = gr.mount_gradio_app(fastapi_app, dummy_blocks, path="/gradio")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860,reload=False)