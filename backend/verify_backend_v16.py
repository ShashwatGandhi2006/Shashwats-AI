import json
import urllib.request
import uuid

BASE = 'http://127.0.0.1:8000'
results = []

def api(path, body=None, method=None, raw=None, headers=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers or {'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=600) as response:
        text = response.read().decode('utf-8')
        return json.loads(text) if 'application/json' in response.headers.get('Content-Type','') else text

def check(name, fn):
    try:
        if not fn():
            raise AssertionError('Unexpected response')
        results.append(True)
        print('[PASS]', name, flush=True)
    except Exception as exc:
        results.append(False)
        print('[FAIL]', name, '-', exc, flush=True)

def execute(lang, code, status='success', expected=None):
    r = api('/execute', {'language':lang,'code':code,'user_input':''})['execution']
    if r['status'] != status or (expected is not None and r['stdout'].strip() != expected):
        raise AssertionError(str(r)[:800])
    return True

check('Backend version', lambda: api('/')['version']=='1.6.0')
check('Ollama health', lambda: api('/health')['ollama']=='online')
check('Six languages', lambda: set(api('/languages')['languages'])=={'python','c','cpp','java','javascript','sql'})
check('Docker online', lambda: api('/execution/status')['docker']=='online')
check('12 tasks', lambda: len(api('/tasks')['tasks'])==12)
for lang, code in {
    'python':'print(10+20)',
    'c':'#include <stdio.h>\nint main(void){printf("%d",10+20);return 0;}',
    'cpp':'#include <iostream>\nint main(){std::cout<<10+20;}',
    'java':'public class Main {public static void main(String[] args){System.out.println(10+20);}}',
    'javascript':'console.log(10+20);'
}.items():
    check(lang+' execution', lambda: execute(lang,code,expected='30'))

def sql():
    r=api('/sql',{'setup_sql':"CREATE TABLE t(name TEXT, marks INT); INSERT INTO t VALUES ('A',95),('B',88),('C',76);",'query':'SELECT name,marks FROM t WHERE marks>=80 ORDER BY marks DESC;'})['execution']
    return r['status']=='success' and any(x.get('rows')==[['A',95],['B',88]] for x in r['results'])
check('SQL query',sql)
check('Compilation error',lambda: execute('c','int main(void){return 0}', 'compile_error'))
check('Runtime error',lambda: execute('python','print(1/0)','runtime_error'))
check('Timeout',lambda: execute('python','while True:\n    pass','timeout'))
cases=[{'input':'10 20\n','expected':'30'},{'input':'5 6\n','expected':'11'},{'input':'-5 5\n','expected':'0'}]
base={'language':'python','user_input':'','task':'','test_cases':cases,'comparison':'whitespace'}
check('Predefined factorial tests',lambda: api('/test',{**base,'task':'factorial','test_cases':[],'code':'import math\nprint(math.factorial(int(input())))'})['summary']['all_passed'])
check('Custom tests',lambda: api('/test',{**base,'code':'a,b=map(int,input().split())\nprint(a+b)'})['summary']['all_passed'])
check('Logical error detection',lambda: api('/test',{**base,'code':'a,b=map(int,input().split())\nprint(a-b)'})['summary']['failed']==3)

def debug():
    r=api('/debug',{**base,'code':'a,b=map(int,input().split())\nprint(a-b)','question':'Read two integers and print their sum only.','auto_correct':True,'model':'qwen2.5-coder:3b'})
    if r['status']!='tests_passed': raise AssertionError(str(r)[:1000])
    return r['original']['summary']['passed']==0 and r['corrected']['summary']['all_passed']
check('AI logical correction',debug)

def debug_c():
    r=api('/debug',{**base,'language':'c','code':'#include <stdio.h>\nint main(void){printf("Hello") return 0;}','question':'Print Hello only.','test_cases':[{'input':'','expected':'Hello'}],'auto_correct':True,'model':'qwen2.5-coder:3b'})
    if r['status']!='tests_passed': raise AssertionError(str(r)[:1000])
    return r['corrected']['summary']['all_passed']
check('AI compilation correction',debug_c)
chat_id=None
doc_id=None
try:
    chat_id=api('/conversations',{})['id']
    def chat(message, **kwargs):
        return api('/chat',{'conversation_id':chat_id,'message':message,'mode':'auto','regenerate':False,'use_documents':False,**kwargs})
    check('Math chat',lambda: '1300' in chat('calculate: 25 * 48 + 100'))
    def runtime_chat():
        answer=chat('test: factorial in cpp')
        print('Chat runtime response (inspect report):\n',answer[-2500:],flush=True)
        return '```cpp' in answer.lower() and '5/5' in answer.replace(' ','')
    check('C++ chat runtime (report format check)',runtime_chat)
    def rag():
        global doc_id
        boundary=uuid.uuid4().hex
        token='NEXUS-'+uuid.uuid4().hex[:8].upper()
        raw=(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="nexus_api_test_{boundary}.txt"\r\nContent-Type: text/plain\r\n\r\nThe verification code for this document is {token}.\r\n--{boundary}--\r\n').encode()
        doc_id=api('/documents/upload',raw=raw,headers={'Content-Type':'multipart/form-data; boundary='+boundary})['document']['id']
        answer=chat('What is the verification code in the document?',use_documents=True,document_ids=[doc_id])
        return token in answer and '[Source 1]' in answer
    check('Document upload and RAG citation',rag)
    check('Chat history saved',lambda: len(api('/conversations/'+chat_id)['messages'])>=2)
finally:
    if doc_id:
        check('Temporary document deletion',lambda: api('/documents/'+doc_id,method='DELETE')['success'])
    if chat_id:
        check('Temporary conversation deletion',lambda: api('/conversations/'+chat_id,method='DELETE')['success'])
print(f'\nPassed: {sum(results)}/{len(results)} automated checks')
print('Manual checks still required: restart persistence, streaming and concurrent resource locking.')
raise SystemExit(0 if all(results) else 1)
