import os
import requests # <--- Added this to make real internet calls
from typing import Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# LangChain Imports
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY") 

app = FastAPI(title="SanchAI Analytics Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 1. Define the REAL Tool ---
# This function no longer uses if/else. It actually goes to the internet.
@tool
def get_weather(city: str):
    """Get the current real-time weather for a specific city."""
    try:
        # We use wttr.in, a free weather API. 
        # format=3 gives a simple string like "Pune: 24°C"
        url = f"https://wttr.in/{city}?format=3" 
        response = requests.get(url)
        
        if response.status_code == 200:
            return response.text.strip()
        else:
            return f"Could not fetch weather for {city}."
    except Exception as e:
        return f"Error connecting to weather service: {str(e)}"

# --- 2. Setup LangChain Agent ---
llm = ChatOpenAI(
    openai_api_key=OPENROUTER_API_KEY,
    openai_api_base="https://openrouter.ai/api/v1",
    model_name="openai/gpt-3.5-turbo", 
    temperature=0
)

# Bind the tool to the LLM
tools = [get_weather]
llm_with_tools = llm.bind_tools(tools)

class QueryRequest(BaseModel):
    text: str

# --- 3. API Endpoint ---
@app.post("/chat")
async def chat_endpoint(request: QueryRequest):
    messages = [
        SystemMessage(content="You are a helpful assistant. If the user asks for weather, use the tool provided."),
        HumanMessage(content=request.text)
    ]

    # 1. Ask LLM what to do
    ai_msg = llm_with_tools.invoke(messages)
    messages.append(ai_msg)

    # 2. If LLM wants to use the tool (Action Flow)
    if ai_msg.tool_calls:
        for tool_call in ai_msg.tool_calls:
            print(f"Calling Tool: {tool_call['name']} with args: {tool_call['args']}")
            
            # Execute the Real Tool
            selected_tool = {"get_weather": get_weather}[tool_call["name"].lower()] 
            tool_output = selected_tool.invoke(tool_call["args"])
            
            # Add the real weather data to the chat history
            messages.append(ToolMessage(tool_output, tool_call_id=tool_call["id"]))
        
        # 3. Ask LLM to formulate the final answer based on the real data
        final_response = llm_with_tools.invoke(messages)
        return {"response": final_response.content}
    
    # If no tool was needed (e.g., user said "Hi")
    return {"response": ai_msg.content}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)