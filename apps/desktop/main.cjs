const {app, BrowserWindow, ipcMain, shell, globalShortcut, dialog} = require('electron');
const {spawn} = require('node:child_process');
const path = require('node:path');
const readline = require('node:readline');
const {pathToFileURL} = require('node:url');
const WebSocket = require('ws');
const root = path.resolve(__dirname, '../..');
const page = pathToFileURL(path.join(root,'dist','index.html')).href;
let child, win;
let ready, armed=false;
let epoch=0;
function emergencyStop(){
  epoch++;child?.kill();
  ready=launch();ready.catch(()=>{});
  if(win&&!win.isDestroyed())win.webContents.send("emergency");
}
ipcMain.handle("emergency",e=>{trusted(e);emergencyStop();});
function launch() {
  return new Promise((resolve,reject) => {
    let settled = false;
    const python = app.isPackaged ? path.join(process.resourcesPath,'agent','taskpilot-agent.exe') : 'python';
    child = spawn(python, app.isPackaged ? [] : ['-u','-m','sidecar.server'], {
      cwd: app.isPackaged ? process.resourcesPath : root, windowsHide:true, stdio:['ignore','pipe','ignore'],
      env:{...process.env,TASKPILOT_DATA:app.getPath('userData')}
    });
    const timer = setTimeout(()=>reject(new Error('Agent startup timed out')),20000);
    child.once('error',()=>{clearTimeout(timer);reject(new Error('Python sidecar unavailable'));});
    child.once('exit',()=>{clearTimeout(timer);if (!settled) reject(new Error('Install the Python dependencies and restart TaskPilot.'));});
    readline.createInterface({input:child.stdout}).once('line',line=>{
      clearTimeout(timer);
      try {const address=JSON.parse(line);settled=true;resolve(address);} catch {reject(new Error('Invalid sidecar handshake'));}
    });
  });
}
function trusted(e) {
  if (e.senderFrame !== win.webContents.mainFrame || e.senderFrame.url !== page) throw new Error('Unknown sender');
}
ipcMain.handle('request',async(e,op,args={})=>{
  trusted(e);
  const expected=epoch;
  const address=await ready;
  if(expected!==epoch)throw new Error("Run stopped");
  if(!armed&&["approve","step","resume"].includes(op))throw new Error("Global stop is unavailable. Close conflicting shortcuts and restart TaskPilot.");
  return new Promise((resolve,reject)=>{
    const socket=new WebSocket('ws://127.0.0.1:'+address.port,{perMessageDeflate:false});
    const timeout=setTimeout(()=>socket.terminate(), 12*60*1000);
    socket.once('open',()=>{socket.send(JSON.stringify({token:address.token}));socket.send(JSON.stringify({id:1,op,args}));});
    socket.on('message',data=>{
      try {
        const message=JSON.parse(data.toString());
        if(message.progress){timeout.refresh();if(!win.isDestroyed())win.webContents.send('progress',message.progress);return;}
        message.error ? reject(new Error(message.error)) : resolve(message.result);
        socket.close();
      }catch {socket.terminate();}
    });
    socket.once('error',()=>reject(new Error('Local agent disconnected')));
    socket.once('close',()=>{clearTimeout(timeout);reject(new Error('Local agent disconnected'));});
  });
});
ipcMain.handle('installer',e=>{trusted(e);return shell.openExternal('https://ollama.com/download/windows');});
ipcMain.handle('exportFile',async(e,text)=>{
  trusted(e);
  if(typeof text!=='string'||text.length>64000)throw new Error('Invalid recipe');
  const result=await dialog.showSaveDialog(win,{defaultPath:'taskpilot-recipe.json',filters:[{name:'TaskPilot recipe',extensions:['json']}]});
  if(!result.canceled)await require('node:fs/promises').writeFile(result.filePath,text,{encoding:'utf8',flag:'wx'});
});
app.whenReady().then(()=>{
  armed=globalShortcut.register('CommandOrControl+Alt+F12',emergencyStop);
  ready=launch();ready.catch(()=>{});
  win=new BrowserWindow({width:1220,height:840,minWidth:900,minHeight:650,webPreferences:{preload:path.join(__dirname,'preload.cjs'),contextIsolation:true,nodeIntegration:false,sandbox:true}});
  win.webContents.setWindowOpenHandler(()=>({action:'deny'}));
  win.webContents.on('will-navigate',e=>e.preventDefault());
  win.removeMenu();win.loadFile(path.join(root,'dist','index.html'));
});
app.on('window-all-closed',()=>app.quit());
app.on('will-quit',()=>{globalShortcut.unregisterAll();child?.kill();});

