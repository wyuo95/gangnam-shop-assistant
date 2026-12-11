"""Signed, bounded conversation state; never trusts client-supplied tool results."""
import base64
import hashlib
import hmac
import json
import os
import time


def _signature(payload):
    secret = os.environ['GEMINI_API_KEY'].encode()
    return hmac.new(secret, b'gangnam-history-v1:' + payload, hashlib.sha256).hexdigest()


def encode(turns, conversation_id, model):
    # Retain whole turns so a tool response never loses its corresponding call.
    turns = turns[-4:]
    while True:
        payload = json.dumps(dict(turns=turns, conversation_id=conversation_id,
                                  model=model, expires=int(time.time())+86400),
                             ensure_ascii=False, separators=(',', ':')).encode()
        if len(payload) < 100000:
            break
        turns = turns[1:]
    return base64.urlsafe_b64encode(payload).decode() + '.' + _signature(payload)


def decode(token, conversation_id, model):
    if not token:
        return []
    try:
        encoded, signature = token.split('.')
        payload = base64.b64decode(encoded, altchars=b'-_', validate=True)
        if not hmac.compare_digest(signature, _signature(payload)):
            raise ValueError()
        state = json.loads(payload)
        if (state['conversation_id'] != conversation_id or state['model'] != model
                or state['expires'] < time.time()):
            raise ValueError()
        return state['turns']
    except (ValueError, KeyError, TypeError):
        raise RuntimeError('대화 연결 정보가 만료되었거나 변경되었습니다. 대화 지우기를 누른 뒤 다시 질문해 주세요.') from None
