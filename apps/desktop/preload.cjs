const {contextBridge, ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('pilot',{request:(op,args)=>ipcRenderer.invoke('request',op,args),installer:()=>ipcRenderer.invoke('installer'),progress:(fn)=>{const f=(_,x)=>fn(x);ipcRenderer.on('progress',f);return ()=>ipcRenderer.removeListener('progress',f);}});
