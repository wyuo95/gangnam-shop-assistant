import asyncio
import io
import json
import os
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from core import llm
from core.history import decode
from core.data import query_period
from app import app


def response(parts):
    return io.BytesIO(json.dumps({'candidates':[{'content':{'role':'model','parts':parts}}]}).encode())


async def request(path, method='GET', body=None):
    messages=[]
    payload=json.dumps(body).encode() if body is not None else b''
    async def receive():
        return {'type':'http.request','body':payload,'more_body':False}
    async def send(message): messages.append(message)
    await app({'type':'http','asgi':{'version':'3.0','spec_version':'2.4'},'http_version':'1.1',
               'method':method,'scheme':'http','path':path,'raw_path':path.encode(),
               'query_string':b'','headers':[(b'content-type',b'application/json')],
               'server':('localhost',80),'client':('127.0.0.1',1234),'root_path':''}, receive, send)
    return messages[0]['status'], b''.join(m.get('body',b'') for m in messages)


class ChatTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ, {'GEMINI_API_KEY':'test-only-not-a-real-key','GEMINI_MODEL':'test-model'})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_followup_preserves_function_and_signature(self):
        call={'functionCall':{'name':'query_period','args':{'start':'2026-03-01','end':'2026-03-07'},'id':'call-1'},'thoughtSignature':'test-signature'}
        with patch.object(llm,'urlopen',side_effect=[response([call]),response([{'text':'합계'}])]):
            first=llm.chat('3월 1~7일',[], 'session1')
        self.assertEqual(first['tools'][0]['result']['sum'],1017418)
        state=decode(first['state'],'session1','test-model')
        self.assertEqual(state[0][1]['parts'][0]['thoughtSignature'],'test-signature')
        self.assertEqual(state[0][2]['parts'][0]['functionResponse']['id'],'call-1')
        with patch.object(llm,'urlopen',return_value=response([{'text':'후속 답변'}])) as mocked:
            llm.chat('하루 평균도 알려줘',[], 'session1',first['state'])
            sent=json.loads(mocked.call_args.args[0].data)
        self.assertEqual(sent['contents'][2]['parts'][0]['functionResponse']['response']['sum'],1017418)
        self.assertIn('46429896',sent['systemInstruction']['parts'][0]['text'])

    def test_modified_or_other_session_state_rejected(self):
        with patch.object(llm,'urlopen',return_value=response([{'text':'답변'}])):
            state=llm.chat('질문',[],'a')['state']
        for token,session in [(state+'x','a'),(state,'b')]:
            with self.assertRaises(RuntimeError): decode(token,session,'test-model')

    def test_unknown_period_returns_tool_error(self):
        call={'functionCall':{'name':'query_period','args':{'start':'2026-11-01','end':'2026-11-07'}}}
        with patch.object(llm,'urlopen',side_effect=[response([call]),response([{'text':'자료 없음'}])]):
            result=llm.chat('11월',[],'a')
        self.assertIn('error',result['tools'][0]['result'])

    def test_provider_failure_is_explicit(self):
        with patch.object(llm,'urlopen',side_effect=HTTPError('test',429,'quota',{},None)):
            with self.assertRaisesRegex(RuntimeError,'한도'): llm.chat('질문',[],'a')

    def test_noncanonical_dates_rejected(self):
        with self.assertRaises(ValueError): query_period('20260301','20260307')

    def test_same_app_serves_home_and_api(self):
        for path in ['/', '/api/health', '/api/status']:
            status, body=asyncio.run(request(path))
            self.assertEqual(status,200,path)
            self.assertTrue(body)

    def test_no_key_chat_returns_503(self):
        with patch.dict(os.environ, {'GEMINI_API_KEY':''}):
            status,body=asyncio.run(request('/api/chat','POST',{'question':'질문','conversation_id':'a'}))
        self.assertEqual(status,503)

    def test_api_returns_tool_trace_and_state(self):
        with patch.object(llm,'urlopen',return_value=response([{'text':'요약 답변'}])):
            status,body=asyncio.run(request('/api/chat','POST',{'question':'질문','conversation_id':'a'}))
        result=json.loads(body)
        self.assertEqual(status,200)
        self.assertEqual(result['tools'],[])
        self.assertTrue(result['state'])


if __name__=='__main__': unittest.main()

