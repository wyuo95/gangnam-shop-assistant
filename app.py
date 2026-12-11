from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
from core.data import query_period
from core.llm import ready, chat

app=FastAPI(title='강남역 장사 도우미')

class HistoryMessage(BaseModel):
    role: Literal['user','assistant']
    text: str = Field(max_length=12000)

class ChatRequest(BaseModel):
    question: str = Field(min_length=1,max_length=1000)
    conversation_id: str = Field(min_length=1,max_length=100)
    state: str | None = Field(default=None,max_length=140000)
    history: list[HistoryMessage] = Field(default_factory=list,max_length=12)

@app.get('/api/health')
def health(): return {'status':'ok','service':'강남역 장사 도우미'}

@app.get('/api/status')
def status(): return {'ai_ready':ready(),'mode':'ai' if ready() else 'data_lookup','data_year':2026}

@app.get('/api/period')
def period(start:str,end:str):
    try: return query_period(start,end)
    except (ValueError,TypeError) as exc: raise HTTPException(status_code=422,detail=str(exc))

@app.post('/api/chat')
def answer(body:ChatRequest):
    if not ready(): raise HTTPException(status_code=503,detail='AI 연결 전입니다. 현재는 데이터 조회 기능을 이용해 주세요.')
    try: return chat(body.question,body.history,body.conversation_id,body.state)
    except RuntimeError as exc: raise HTTPException(status_code=502,detail=str(exc))

app.mount('/',StaticFiles(directory=Path(__file__).resolve().parent/'dist',html=True),name='frontend')
