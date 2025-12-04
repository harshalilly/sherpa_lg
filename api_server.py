# api_server.py

import uvicorn
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from dotenv import load_dotenv
import uuid

# Import your agent modules
from SHerpalib.sherpamodel import sherpa, SQLAgentState
from SHerpalib.historyManager import DynamoDBHistoryManager


# -------------------------------------------
# FastAPI Initialization
# -------------------------------------------
app = FastAPI()
load_dotenv()

# Static + Templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# Load Sherpa Agent & Graph only once (better performance)
agent = sherpa()
graph = agent.build_graph()
history_manager = DynamoDBHistoryManager()


# -------------------------------------------
# HTML UI
# -------------------------------------------
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# -------------------------------------------
# API Endpoint — Run SQL Agent
# -------------------------------------------
@app.post("/run_agent")
async def run_agent(user_prompt: str = Form(...),
                    userid: str = Form("L0099999"),
                    sessionid: str = Form("T10001237")):

    # Prepare agent input state
    inputs: SQLAgentState = {
        "userinput": user_prompt,
        "userid": userid,
        "sessionid": sessionid,
        "generated_sql": "",
        "result": "",
        "chat_history": "",
        "insights": "",
        "Topic": "",
        "cinumbers": "",
        "Messagecount": "0",
        "Json_merge": ""
    }

    # Run LangGraph agent
    result = graph.invoke(inputs)

    # Extract results
    sherpa_output = result.get("Json_merge", "")
    sql_query = result.get("generated_sql", "")
    topic = result.get("Topic", "")

    # Store History
    history_manager.store_message(sessionid, userid, sql_query, "User", user_prompt, False)
    history_manager.store_message(sessionid, userid, sql_query, "AI", sherpa_output, False)

    # Retrieve full conversation history
    history = history_manager.retrieve_history(sessionid)

    # Return JSON
    return sherpa_output


# -------------------------------------------
# Run server
# -------------------------------------------
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
