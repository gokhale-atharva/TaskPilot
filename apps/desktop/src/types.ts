export type Roles = Record<'planner'|'vision'|'verifier',string>;
export type Status = {online:boolean;hardware:{ram:number;available:number;gpu:string;vram:number|null;recommended:string};profiles:Record<string,Roles>;installed:{name:string;size:number}[];roles:Partial<Roles>};
export type Progress = {name:string;percent:number;status:string};
declare global {interface Window {pilot:{filePath:(f:File)=>string;exportFile:(text:string)=>Promise<void>;emergency:()=>Promise<void>;onEmergency:(f:()=>void)=>()=>void;request:(op:string,args?:unknown)=>Promise<any>;installer:()=>Promise<void>;progress:(f:(p:Progress)=>void)=>()=>void}}}
