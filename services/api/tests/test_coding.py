import json
import pytest
from app.engine import coding, sandbox

def test_coding_loop_uses_real_tool_feedback_and_stays_in_worktree(tmp_path,monkeypatch):
    (tmp_path/'answer.py').write_text('value=1')
    outputs=iter([{'tool':'read','args':{'path':'answer.py'}},{'tool':'write','args':{'path':'answer.py','content':'value=2'}},{'tool':'run','args':{'cmd':['python3','-c','print(2)']}},{'tool':'finish','args':{'summary':'Changed the value and checked the output'}}])
    histories=[]
    def chat(messages,**_):histories.append(json.dumps(messages));return {'content':json.dumps(next(outputs))}
    monkeypatch.setattr(coding,'chat',chat);monkeypatch.setattr(coding,'enabled',lambda:True)
    records=[]
    result=coding.run('Set value to 2',str(tmp_path),lambda command:(0,'2'),lambda:False,lambda *event:records.append(event))
    assert (tmp_path/'answer.py').read_text()=='value=2'
    assert 'value=1' in histories[1] and 'exit=0' in histories[-1]
    assert len(records)==4 and 'checked' in result

def test_coding_rejects_escape_and_stops_at_limit(tmp_path,monkeypatch):
    monkeypatch.setattr(coding,'enabled',lambda:True)
    monkeypatch.setattr(coding,'chat',lambda *a,**kw:{'content':json.dumps({'tool':'write','args':{'path':'../outside','content':'no'}})})
    with pytest.raises(ValueError):coding.run('task',str(tmp_path),None,lambda:False,lambda *_:None)
    monkeypatch.setattr(coding,'chat',lambda *a,**kw:{'content':json.dumps({'tool':'list','args':{'path':'.'}})})
    with pytest.raises(RuntimeError,match='limit'):coding.run('task',str(tmp_path),None,lambda:False,lambda *_:None,max_steps=1)

def test_sandbox_fails_closed_without_docker(tmp_path,monkeypatch):
    monkeypatch.delenv('FORGE_SANDBOX',raising=False);monkeypatch.setattr(sandbox,'docker_available',lambda:False)
    with pytest.raises(RuntimeError,match='unavailable'):sandbox.run_task(str(tmp_path),['python3','-c','print(1)'])
