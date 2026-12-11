import React,{useRef,useState} from 'react';
export type Attachment={name:string;path:string};
export default function Recording({attachment,onChange}:{attachment?:Attachment;onChange:(a?:Attachment)=>void}){
 const fileRef=useRef<HTMLInputElement>(null);
 const [record,setRecord]=useState(false),[drag,setDrag]=useState(false),[error,setError]=useState('');
 function attach(file?:File){if(!file)return;setError('');
   if(!/\.(mp4|webm)$/i.test(file.name)){setError('Choose an MP4 or WebM recording.');return;}
   onChange({name:file.name,path:window.pilot.filePath(file)});}
 return <div className={'recording'+(drag?' dragging':'')} onDragOver={e=>{e.preventDefault();setDrag(true);}} onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false);attach(e.dataTransfer.files[0]);}}>
 <div><strong>Screen recording</strong><small>Optional · MP4 or WebM</small></div>
 {attachment?<span>{attachment.name} <button onClick={()=>{onChange();if(fileRef.current)fileRef.current.value='';}}>Remove</button></span>:<div className="tools"><button onClick={()=>fileRef.current?.click()}>Attach file</button><button onClick={()=>setRecord(!record)} aria-expanded={record}>Record now</button></div>}
 <input ref={fileRef} type="file" hidden accept="video/mp4,video/webm" onChange={e=>attach(e.target.files?.[0])}/>
 {record&&<div className="record-note"><b>Record a demonstration</b><p>Recording capture is scheduled for M5. You can attach a file for this session or continue with a description.</p><button onClick={()=>setRecord(false)}>Close</button></div>}
 {error&&<p role="alert">{error}</p>}</div>
}
