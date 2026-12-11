const fs=require('node:fs'); const path=require('node:path'); const {execFileSync}=require('node:child_process');
if(process.platform==='win32'){
  const dir=path.resolve(__dirname,'../sidecar');
  const compiler=path.join(process.env.SystemRoot,'Microsoft.NET','Framework64','v4.0.30319','csc.exe');
  if(!fs.existsSync(compiler))throw new Error('Install .NET Framework 4.x to compile the native practice desk.');
  execFileSync(compiler,['/nologo','/target:winexe','/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll','/out:'+path.join(dir,'PracticeDesk.exe'),path.join(dir,'PracticeDesk.cs')],{stdio:'inherit'});
}

