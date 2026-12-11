import React from 'react';
export default function RunMirror({preview,method,target,screen}:{preview?:string;method:string;target?:string;screen:{kind:string;label:string}[]}){
 return <figure className="runmirror"><div className="mirrorbar"><b>Observed workspace</b><span className="mono">{method}</span></div>{preview?<img alt="Masked view of the practice workspace at the latest step" src={'data:image/png;base64,'+preview}/>:<div className="controlmap">{screen.length===0?<p>Waiting for the first observation.</p>:screen.map((x,i)=><span className={x.label===target?'target':''} key={i}>{x.label}</span>)}</div>}</figure>;
}
