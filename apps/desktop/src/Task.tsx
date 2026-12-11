import React,{useState,useEffect} from 'react';
import Recording,{type Attachment} from './Recording';
import RunMirror from './RunMirror';
type Step={action:string;target:string;value:string;success:string;source:string};
type View={state:string;steps:Step[];index:number;log:string[];ticket:string;method:string;goal:string;preview?:string;screen:{kind:string;label:string}[]};
export default function Task(){
 const [goal,setGoal]=useState(''),[url,setUrl]=useState('https://practice.taskpilot.invalid/'),[question,setQuestion]=useState(''),[answer,setAnswer]=useState(''),[complex,setComplex]=useState(false),[view,setView]=useState<View>(),[steps,setSteps]=useState<Step[]>([]),[error,setError]=useState(''),[busy,setBusy]=useState('');
 const [attachment,setAttachment]=useState<Attachment>();
 const [checked,setChecked]=useState(false);
 function update(v:View){setView(v);setSteps(v.steps);}
 useEffect(()=>{window.pilot.request('runState').then(update).catch(e=>setError(String(e)));},[]);
 async function invoke(op:string,args:object={}){
   setBusy(op);setError('');
   try{if(attachment&&op==='plan'){setError('Recording analysis arrives in M5. Remove the attachment to plan from the description alone.');return;}
   const v=await window.pilot.request(op,args);
     if(op==='assess'){setQuestion(v.question);setComplex(v.complex);setChecked(true);}
     else update(v);
   }catch(e){setError(String(e));}finally{setBusy('');}
 }
 const active=view&&['opening','awaiting','paused','running','done','needs review'].includes(view.state);
 return <section className="body"><div className="kicker">{active?'RUN MONITOR':view?.state==='review'?'PLAN REVIEW':'TASK DESK'}</div>
 <h1>{active?(view.state==='done'?'Run complete.':'Follow the run.'):view?.state==='review'?'Review the plan.':'What needs doing?'}</h1>
 {active?<><p>{view.goal}</p><div className="panel run-state" key={view.state}><strong role="status">{view.state} · {view.method}</strong><h2>{view.steps[view.index]?.target||'All steps verified'}</h2>
 <p>{view.steps[view.index]?view.steps[view.index].action+' · '+view.steps[view.index].success:'Every success criterion passed.'}</p>
 {view.state==='awaiting'&&<button className="primary" disabled={!!busy} onClick={()=>invoke('step',{ticket:view.ticket})}>Confirm and step once</button>}
 {view.state==='paused'&&<button onClick={()=>invoke('resume')}>Resume</button>}
 {view.steps[view.index]?.action==='fill'&&<p>Value to enter · {view.steps[view.index].value}</p>}
 <button disabled={view.state==='done'} onClick={()=>invoke('pause')}>Pause</button> <button className="stop" onClick={()=>invoke('stop')}>{['done','needs review'].includes(view.state)?'Return to task desk':'Stop'}</button></div>
 <RunMirror preview={view.preview} method={view.method} target={view.steps[view.index]?.target} screen={view.screen}/><div className="panel"><h2>Step timeline</h2>{view.steps.map((s,i)=><p className={i<view.index?"verified":""} key={i}>{i+1}. {s.action} {s.target} · {i<view.index?'Verified':i===view.index?'Current':'Next'}</p>)}</div>
 <details><summary>Observed controls and activity</summary>{view.screen.map((c,i)=><span className="observation" key={i}>{c.kind} · {c.label}</span>)}{view.log.map((m,i)=><p key={i}>{m}</p>)}</details></>:
 view?.state==='review'?<><p>{view.goal}</p>{steps.map((s,i)=><fieldset key={i} data-plan-step className="panel"><legend>Step {i+1} · {s.source}</legend>
 <label>Action<select value={s.action} onChange={e=>setSteps(steps.map((x,j)=>i===j?{...x,action:e.target.value}:x))}>{['click','fill','observe'].map(a=><option key={a}>{a}</option>)}</select></label>
 {(['target',...(s.action==='fill'?['value']:[]),'success'] as ('target'|'success'|'value')[]).map(k=><label key={k}>{k==='success'?'Success criterion':k==='target'?'Target label':'Value'}<input value={s[k]} onChange={e=>setSteps(steps.map((x,j)=>i===j?{...x,[k]:e.target.value}:x))}/></label>)}
 <button disabled={i===0} onClick={()=>{const reordered=[...steps];[reordered[i-1],reordered[i]]=[reordered[i],reordered[i-1]];setSteps(reordered);}}>Move up</button> <button onClick={()=>setSteps(steps.filter((_,j)=>j!==i))}>Delete step</button></fieldset>)}
 <button className="primary" disabled={!!busy||!steps.length} onClick={()=>invoke('approve',{steps})}>Approve plan</button> <button onClick={()=>invoke('stop')}>Discard</button></>:
 <><p>Describe the goal and the result you want to see.</p><div className="panel"><label>Task description<textarea rows={4} value={goal} placeholder="Open Attendance in the practice desk." onChange={e=>{setGoal(e.target.value);setChecked(false);setQuestion('');setAnswer('');}}/></label>
 <Recording attachment={attachment} onChange={a=>{setAttachment(a);setChecked(false);}}/>
 <label>Workspace<select value={url==="desktop:practice"?"desktop":"browser"} onChange={e=>{setUrl(e.target.value==="desktop"?"desktop:practice":"https://practice.taskpilot.invalid/");setChecked(false);}}><option value="browser">Isolated browser</option><option value="desktop">Native practice desk</option></select></label>
 <label>Starting location<input value={url} onChange={e=>{setUrl(e.target.value);setChecked(false);}}/></label>
 {question&&<label>{question}<input value={answer} onChange={e=>setAnswer(e.target.value)}/></label>}
 {complex&&<p>This looks complex. Add a screen recording for better accuracy.</p>}
 <button className="primary" disabled={!!busy||!goal.trim()||Boolean(checked&&question&&!answer.trim())} onClick={()=>invoke(checked?'plan':'assess',{goal:goal+(answer?'\n'+question+' '+answer:''),url})}>{checked?'Create plan':'Check task'}</button></div></>}
 {busy&&<p role="status">Working on {busy}…</p>}{error&&<p className="warning" role="alert">{error}</p>}</section>
}
