import React,{useEffect,useState} from 'react';
import emptyArt from './assets/empty.webp';
import type {Status} from './types';
type Entry={id:number;title:string;created:string;state:string;steps?:{target:string;success:string}[];shots?:string[];trusted?:boolean};
export default function Library({tab,onTask}:{tab:string;onTask:()=>void}){
 const [items,setItems]=useState<Entry[]>([]),[engine,setEngine]=useState<Status>(),[error,setError]=useState(''),[busy,setBusy]=useState(false),[note,setNote]=useState(''),[detail,setDetail]=useState<Entry>();
 const [domains,setDomains]=useState(''),[folders,setFolders]=useState(''),[name,setName]=useState(''),[remove,setRemove]=useState(''),[parameters,setParameters]=useState('{}');
 async function reload(){
   setBusy(true);setError('');setNote('');setDetail(undefined);
   try{if(tab==='Models')setEngine(await window.pilot.request('status'));
   else if(tab==='Settings'){const s=await window.pilot.request('settings');setDomains(s.domains.join('\n'));setFolders(s.folders.join('\n'));}
   else setItems(await window.pilot.request(tab==='History'?'history':'recipes'));}
   catch(e){setError(String(e));}finally{setBusy(false);}
 }
 useEffect(()=>{void reload();},[tab]);
 async function action(op:string,args:object={},message='Saved.'){
   setBusy(true);setError('');setNote('');
   try{const r=await window.pilot.request(op,args);if(op==='replay'){onTask();return;}
   await reload();setNote(message);return r;}catch(e){setError(String(e));}finally{setBusy(false);}
 }
 return <section className="body"><div className="kicker">LOCAL WORKSPACE</div><h1>{tab}.</h1>
 <p>{{Models:'Manage the models installed in Ollama on this computer.',Settings:'Choose the domains and folders your tasks can use.',History:'Inspect the steps and evidence from past runs.',Recipes:'Reuse a verified plan with new values.'}[tab]}</p>
 {tab==='Models'&&<div className="panel"><h2>Installed models</h2>{engine&&!engine.online&&<p>Ollama is offline. Start the local engine to manage models.</p>}
 {engine?.installed.map(m=><div className="modelrow" key={m.name}><span><strong>{m.name}</strong><small>{(m.size/1e9).toFixed(2)} GB</small></span><button disabled={busy} className="stop" onClick={()=>setRemove(m.name)}>Remove</button></div>)}
 {!engine?.installed.length&&!busy&&<p>No local models found.</p>}
 {remove&&<div className="warning"><p>Remove {remove} from this computer?</p><button onClick={()=>{void action('removeModel',{name:remove,confirmed:true},'Model removed.');setRemove('');}}>Confirm removal</button> <button onClick={()=>setRemove('')}>Keep model</button></div>}
 <label>Model tag<input value={name} placeholder="model:tag" onChange={e=>setName(e.target.value)}/></label><button className="primary" disabled={!name.trim()||busy||!engine?.online} onClick={()=>action('pull',{name},'Model downloaded.')}>Download model</button></div>}
 {tab==='Settings'&&<div className="panel"><h2>Allowed locations</h2><label>HTTPS domains · one per line<textarea rows={4} value={domains} onChange={e=>setDomains(e.target.value)}/></label>
 <label>Local folders · one absolute path per line<textarea rows={4} value={folders} onChange={e=>setFolders(e.target.value)}/></label><button className="primary" disabled={busy} onClick={()=>action('saveSettings',{domains:domains.split('\n').filter(Boolean),folders:folders.split('\n').filter(Boolean)},'Allowed locations saved.')}>Save settings</button></div>}
 {['Recipes','History'].includes(tab)&&<div className="panel">{!items.length&&!busy&&!error?<><img className="empty-art" src={emptyArt} alt=""/><h2>{tab==='History'?'Your first run starts here.':'Save a verified plan.'}</h2><p>{tab==='History'?'Completed and stopped runs appear here.':'Open a completed run in History to save it as a recipe.'}</p><button onClick={onTask}>Open task desk</button></>:items.map(i=><button className="entry" key={i.id} onClick={()=>setDetail(i)}><strong>{i.title}</strong><small>{i.created} · {i.state}</small></button>)}
 {tab==='Recipes'&&<label>Import recipe JSON<input type="file" accept=".json" onChange={async e=>{try{const file=e.target.files?.[0];if(file){if(file.size>64000)throw new Error('Recipe is too large.');await action('importRecipe',{recipe:JSON.parse(await file.text())},'Recipe imported for review.');}}catch(err){setError(String(err));}}}/></label>}</div>}
 {detail&&<div className="panel"><h2>{detail.title}</h2>{detail.steps?.map((s,i)=><div key={i}><p>{i+1}. {s.target} · {s.success}</p>{detail.shots?.[i]&&<img className="mirror" alt={'Recorded evidence for step '+(i+1)} src={'data:image/png;base64,'+detail.shots[i]}/>}</div>)}
 {tab==='History'&&detail.state==='done'&&<button className="primary" onClick={()=>action('saveRecipe',{id:detail.id},'Recipe saved.')}>Save as recipe</button>}
 {tab==='Recipes'&&<><label>Parameter values (JSON)<textarea value={parameters} onChange={e=>setParameters(e.target.value)}/></label><button className="primary" onClick={()=>{try{void action('replay',{id:detail.id,parameters:JSON.parse(parameters)});}catch{setError('Enter a JSON object.');}}}>Review recipe</button> <button onClick={()=>action('trustRecipe',{id:detail.id,trusted:!detail.trusted},'Trust setting saved.')}>{detail.trusted?'Remove trust':'Trust this recipe'}</button> <button onClick={async()=>{try{const r=await window.pilot.request('exportRecipe',{id:detail.id});await window.pilot.exportFile(JSON.stringify(r,null,2));}catch(e){setError(String(e));}}}>Export recipe</button></>}</div>}
 {busy&&<p role="status">Working…</p>}{note&&<p role="status">{note}</p>}{error&&<div className="warning" role="alert">{error} <button onClick={reload}>Retry</button></div>}</section>
}
