import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, Play, Bug, FlaskConical, Plus, Trash2, Copy } from 'lucide-react';
import './CodePlayground.css';
const API = 'http://127.0.0.1:8000';
const templates = {
 python: 'a, b = map(int, input().split())\nprint(a + b)',
 c: '#include <stdio.h>\nint main(void) {\n    int a, b;\n    scanf("%d %d", &a, &b);\n    printf("%d\\n", a + b);\n    return 0;\n}',
 cpp: '#include <iostream>\nint main() {\n    int a, b;\n    std::cin >> a >> b;\n    std::cout << a + b;\n}',
 java: 'import java.util.Scanner;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner s = new Scanner(System.in);\n        System.out.println(s.nextInt() + s.nextInt());\n    }\n}',
 javascript: 'const [a,b] = require("fs").readFileSync(0,"utf8").trim().split(/\\s+/).map(Number);\nconsole.log(a+b);',
 sql: 'SELECT name, marks FROM students ORDER BY marks DESC;'
};
const names = {python:'Python',c:'C',cpp:'C++',java:'Java',javascript:'JavaScript',sql:'SQL (SQLite)'};
const initialCases = () => [{input:'10 20\n',expected:'30'}];
export default function CodePlayground({theme='dark',onBack}) {
 const [language,setLanguage]=useState('python');
 const [code,setCode]=useState(templates.python);
 const [input,setInput]=useState('10 20\n');
 const [setup,setSetup]=useState("CREATE TABLE students(name TEXT, marks INTEGER);\nINSERT INTO students VALUES ('Shashwat',95),('Amit',88);");
 const [tasks,setTasks]=useState([]), [task,setTask]=useState('');
 const [cases,setCases]=useState(initialCases), [comparison,setComparison]=useState('whitespace');
 const [question,setQuestion]=useState(''), [model,setModel]=useState('qwen2.5-coder:3b');
 const [debugTests,setDebugTests]=useState(true), [busy,setBusy]=useState(''), [error,setError]=useState('');
 const [result,setResult]=useState(null), [notice,setNotice]=useState('');
 const lock=useRef(false);
 useEffect(()=>{let active=true; fetch(`${API}/tasks`).then(r=>{if(!r.ok) throw Error('Task list unavailable');return r.json();}).then(d=>{if(active)setTasks(d.tasks||[]);}).catch(e=>{if(active)setNotice(e.message+'; custom tests remain available.');});return()=>{active=false;};},[]);
 const sql=language==='sql';
 function changeLanguage(next){if(lock.current)return; if(code!==templates[language]&&!window.confirm('Replace the current editor with the selected language template?'))return;setLanguage(next);setCode(templates[next]);setTask('');setResult(null);setError('');}
 function updateCase(i,key,value){setCases(old=>old.map((c,j)=>i===j?{...c,[key]:value}:c));}
 async function request(kind){
  if(lock.current)return;
  if(!code.trim()){setError('Enter code first.');return;}
  lock.current=true;setBusy(kind);setError('');setResult(null);setNotice('');
  const base={language,code,user_input:input};
  const testing={...base,task,test_cases:task?[]:cases,comparison};
  let endpoint=kind, body=base;
  if(kind==='execute'&&sql){endpoint='sql';body={query:code,setup_sql:setup};}
  if(kind==='test')body=testing;
  if(kind==='debug')body={...(debugTests?testing:{...base,task:'',test_cases:[],comparison}),question,model,auto_correct:true};
  try{const r=await fetch(`${API}/${endpoint}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const d=await r.json();if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:JSON.stringify(d.detail||d));setResult(d);}catch(e){setError(e.message);}finally{lock.current=false;setBusy('');}
 }
 const evaluation=result?.corrected||result?.original||result;
 const execution=evaluation?.execution;
 const tests=evaluation?.results||[];
 const summary=evaluation?.summary;
 const copy=async()=>{try{await navigator.clipboard.writeText(code);setNotice('Code copied.');}catch{setNotice('Clipboard unavailable.');}};
 return <div className={`nexus-studio ${theme}`}>
  <header className="ns-header"><button disabled={!!busy} onClick={onBack}><ArrowLeft size={17}/> Back to chat</button><div className="ns-brand"><img className="personal-logo" src="/logo.webp" alt="Shashwat's AI" /><div><strong>Shashwat's AI · Code Studio</strong><small>Local programming workspace · v1.6</small></div></div><span className="ns-local">Local execution</span></header>
  <div className="ns-toolbar"><label>Language <select disabled={!!busy} value={language} onChange={e=>changeLanguage(e.target.value)}>{Object.keys(names).map(l=><option key={l} value={l}>{names[l]}</option>)}</select></label><button className="ns-primary" disabled={!!busy} onClick={()=>request('execute')}><Play size={16}/> {sql?'Run SQL':'Run code'}</button><button disabled={!!busy||sql} onClick={()=>request('test')}><FlaskConical size={16}/> Run tests</button><button disabled={!!busy||sql} onClick={()=>request('debug')}><Bug size={16}/> AI Debug</button><button onClick={copy}><Copy size={16}/> Copy code</button></div>
  {busy&&<div className="ns-notice" role="status">Processing {busy}… Please wait. Local AI correction can take a few minutes.</div>}{error&&<div className="ns-error" role="alert">{error}</div>}{notice&&<div className="ns-notice">{notice}</div>}
  <div className="ns-grid"><section className="ns-column"><div className="ns-panel"><h2>Source editor <small>{names[language]}</small></h2><textarea aria-label="Source code" className="ns-editor" spellCheck={false} disabled={!!busy} value={code} onChange={e=>setCode(e.target.value)} maxLength={sql?4000:20000}/></div><div className="ns-panel"><h2>{sql?'Database setup':'Standard input'}</h2><textarea aria-label={sql?'Database setup SQL':'Standard input'} spellCheck={false} disabled={!!busy} value={sql?setup:input} onChange={e=>sql?setSetup(e.target.value):setInput(e.target.value)} maxLength={sql?4000:4096}/>{sql&&<small>Each run starts a fresh SQLite database. Combined input limits apply.</small>}</div>
  <div className="ns-panel"><h2>Execution output</h2>{!result?<p className="ns-muted">Run a program to see its results.</p>:<><div className="ns-status">{result.status||execution?.status|| (summary?.all_passed?'tests passed':'tests completed')}{execution?.execution_time_ms!=null&&` · ${execution.execution_time_ms} ms`}</div>{execution&&<><pre>{execution.stdout||'(no standard output)'}</pre>{execution.stderr&&<pre className="ns-error">{execution.stderr}</pre>}</>}{result.diagnosis?.suggestion&&<p>{result.diagnosis.suggestion}</p>}{execution?.results?.map((r,i)=><div key={i} className="ns-table">{r.type==='query'?<table><thead><tr>{r.columns.map((c,j)=><th key={j}>{c}</th>)}</tr></thead><tbody>{r.rows.map((row,k)=><tr key={k}>{row.map((v,j)=><td key={j}>{v===null?'NULL':String(v)}</td>)}</tr>)}</tbody></table>:<p>{r.message||'Statement completed'}</p>}{r.truncated&&<small>Results truncated.</small>}</div>)}</>}</div></section>
  <section className="ns-column">{!sql&&<><div className="ns-panel"><h2>Test cases</h2><label>Predefined task<select disabled={!!busy} value={task} onChange={e=>setTask(e.target.value)}><option value="">Custom tests</option>{tasks.map(t=><option key={t.id} value={t.id}>{t.id.replaceAll('_',' ')}</option>)}</select></label>{task?<p>{tasks.find(t=>t.id===task)?.specification}</p>:<>{cases.map((c,i)=><div className="ns-case" key={i}><div className="ns-case-title">Case {i+1}<button aria-label={`Delete case ${i+1}`} disabled={!!busy||cases.length===1} onClick={()=>setCases(old=>old.filter((_,j)=>j!==i))}><Trash2 size={14}/></button></div><label>Input<textarea disabled={!!busy} value={c.input} maxLength={4096} onChange={e=>updateCase(i,'input',e.target.value)}/></label><label>Expected output<textarea disabled={!!busy} value={c.expected} maxLength={4096} onChange={e=>updateCase(i,'expected',e.target.value)}/></label></div>)}<button disabled={!!busy||cases.length>=5} onClick={()=>setCases(old=>[...old,{input:'',expected:''}])}><Plus size={15}/> Add case</button><label>Comparison<select disabled={!!busy} value={comparison} onChange={e=>setComparison(e.target.value)}>{['whitespace','exact','case_insensitive','numeric'].map(c=><option key={c}>{c}</option>)}</select></label></>}</div>
  <div className="ns-panel"><h2>AI debugging</h2><label>Problem requirements<textarea disabled={!!busy} value={question} maxLength={3000} onChange={e=>setQuestion(e.target.value)} placeholder="Describe what the program should do"/></label><label>Correction model<select disabled={!!busy} value={model} onChange={e=>setModel(e.target.value)}><option value="qwen2.5-coder:3b">Fast coding · 3B</option><option value="qwen2.5-coder:7b-instruct">Advanced coding · 7B</option></select></label><label className="ns-check"><input type="checkbox" disabled={!!busy} checked={debugTests} onChange={e=>setDebugTests(e.target.checked)}/> Use test cases when debugging</label><small>AI Debug executes your code and may execute one corrected version. Review before applying.</small></div></>}
  {result&&<div className="ns-panel"><h2>Verification report</h2>{result.original?.summary&&<p>Original: {result.original.summary.passed}/{result.original.summary.total} passed</p>}{summary&&<p>Current: {summary.passed}/{summary.total} passed</p>}{tests.length>0&&<div className="ns-table"><table><thead><tr><th>Input</th><th>Expected</th><th>Actual</th><th>Status</th></tr></thead><tbody>{tests.map((t,i)=><tr key={i}><td>{t.input}</td><td>{t.expected}</td><td>{t.actual}{t.error&&`\n${t.error}`}</td><td className={t.status==='passed'?'ns-pass':'ns-fail'}>{t.status}</td></tr>)}</tbody></table></div>}{result.report&&<pre>{result.report}</pre>}{result.explanation&&<pre>{result.explanation}</pre>}{result.corrected_code&&<><h3>Suggested correction</h3><pre>{result.corrected_code}</pre><button disabled={!!busy} onClick={()=>{setCode(result.corrected_code);setNotice('Correction applied to editor.');}}>Apply correction</button></>}</div>}</section></div>
  <footer>Developed by Shashwat Gandhi · Tests do not prove correctness for every input.</footer>
 </div>;
}
