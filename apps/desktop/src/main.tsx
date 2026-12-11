import React,{useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import type {Status,Roles,Progress} from './types';
import './style.css';

import brandIcon from './assets/icon-64.png';
import onboardingArt from './assets/onboarding.webp';
import Task from './Task';
import Library from './Library';
const roleNames={planner:'Planner',vision:'Executor · vision',verifier:'Verifier'};
function Setup(){
  const [tab,setTab]=useState("Engine setup");
  const [epoch,setEpoch]=useState(0);
  useEffect(()=>window.pilot?.onEmergency(()=>{setEpoch(i=>i+1);setNotice('Stopped. All pending actions were cancelled.');}),[]);
  const [data,setData]=useState<Status>();
  const [selected,setSelected]=useState<Roles>();
  const [profile,setProfile]=useState('');
  const [busy,setBusy]=useState(false),[notice,setNotice]=useState(''),[error,setError]=useState('');
  const [progress,setProgress]=useState<Progress>();
  async function refresh(){
    setBusy(true);setError('');
    try{const s:Status=await window.pilot.request('status');setData(s);const saved={...s.profiles[s.hardware.recommended],...s.roles};
      setProfile(Object.keys(s.profiles).find(p=>Object.entries(saved).every(([k,v])=>s.profiles[p][k as keyof Roles]===v))||'Custom');
      setSelected({...s.profiles[s.hardware.recommended],...s.roles});}
    catch(e){setError(String(e));}finally{setBusy(false);}
  }
  useEffect(()=>{void refresh();return window.pilot?.progress(setProgress);},[]);
  async function prepare(){
    if(!selected||!data)return;
    setBusy(true);setError('');setNotice('');
    try{for(const name of new Set(Object.values(selected))){
      if(!data.installed.some(m=>m.name===name))await window.pilot.request('pull',{name});
    }await window.pilot.request('configure',{roles:selected});await refresh();setNotice('Local models are ready.');}
    catch(e){setError(String(e));}finally{setBusy(false);setProgress(undefined);}
  }
  return <div className="shell"><aside><div className="brand"><img className="symbol" src={brandIcon} alt=""/> TaskPilot</div>
  <div className="rail-label">WORKSPACE</div>{['Task desk','History','Recipes','Models','Settings','Engine setup'].map(t=><button key={t} className={tab===t?'active nav':'nav'} aria-current={tab===t?'page':undefined} onClick={()=>setTab(t)}>{t}</button>)}<footer>Local workspace</footer></aside>
  <main><header><span>Workspace / {tab}</span><span className="chip"> {data?.online?'Engine connected':'Engine setup'}</span><button className="stop" onClick={()=>window.pilot.emergency()}>Stop · Ctrl Alt F12</button></header>
  {tab==='Task desk'?<Task key={epoch}/>:tab!=='Engine setup'?<Library key={tab} tab={tab} onTask={()=>setTab('Task desk')}/>:<section className="body"><img className="onboarding-art" src={onboardingArt} alt=""/><div className="kicker">LOCAL ENGINE</div><h1>Set up your workspace.</h1><p>Choose the models that will plan, carry out and verify your tasks on this PC.</p>
  <div className="hardware"><div><small>System memory</small><strong>{data?data.hardware.ram+' GiB':'Detecting…'}</strong></div><div><small>Graphics adapter</small><strong>{data?.hardware.gpu||'Detecting…'}</strong></div></div>
  {!!data&&!data.online&&<div className="warning"><strong>Ollama is offline</strong><p>Start Ollama on this PC, then check the connection.</p><button onClick={()=>window.pilot.installer()}>Get Ollama for Windows</button> <button disabled={busy} onClick={refresh}>Check connection</button></div>}
  {data&&selected&&<div className="panel"><h2>Model profile</h2><div className="profiles">{Object.keys(data.profiles).map(p=><button key={p} disabled={busy} aria-pressed={profile===p} onClick={()=>{setProfile(p);setSelected(data.profiles[p]);setNotice('');}}>{p}{data.hardware.recommended===p?' · suggested':''}</button>)}</div>
  <div className="models">{(Object.keys(roleNames) as (keyof Roles)[]).map(k=><label key={k}>{roleNames[k]}<input disabled={busy} value={selected[k]} onChange={e=>{setSelected({...selected,[k]:e.target.value});setProfile('Custom');setNotice('');}}/></label>)}</div>
  <button className="primary" disabled={busy||!data.online} onClick={prepare}>{busy?'Preparing models…':'Prepare local models'}</button></div>}
  {progress&&<label>{progress.name} · {progress.status}<progress value={progress.percent||undefined} max="100"/></label>}
  {error&&<div role="alert" className="warning">{error} <button disabled={busy} onClick={refresh}>Retry connection</button></div>}
  <div role="status">{notice||(!data&&busy?'Checking local engine…':'')}</div></section>}</main></div>
}
createRoot(document.getElementById('root')!).render(<Setup/>);

