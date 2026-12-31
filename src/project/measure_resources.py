"""Ensayo adicional de recursos en Windows. No sobrescribe la evaluación E02."""
import argparse,csv,ctypes,hashlib,json,os,platform,socket,subprocess,threading,time,urllib.request
from ctypes import wintypes
from datetime import datetime,timezone
from pathlib import Path
from .qwen_evaluate import SYSTEM,read_jsonl
from .rag import Retriever

ROOT=Path(__file__).resolve().parents[2]
EXPECTED='6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'
class Counters(ctypes.Structure):
    _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in ['PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage','PrivateUsage']]

def memory(pid):
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);psapi=ctypes.WinDLL('psapi',use_last_error=True)
    kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
    handle=kernel.OpenProcess(0x410,False,pid)
    if not handle:raise ctypes.WinError(ctypes.get_last_error())
    try:
        c=Counters();c.cb=ctypes.sizeof(c)
        if not psapi.GetProcessMemoryInfo(handle,ctypes.byref(c),c.cb):raise ctypes.WinError(ctypes.get_last_error())
        return {'rss_bytes':c.WorkingSetSize,'peak_rss_os_bytes':c.PeakWorkingSetSize,'private_committed_bytes':c.PrivateUsage}
    finally:kernel.CloseHandle(handle)

def request_json(url,payload=None):
    req=urllib.request.Request(url,data=None if payload is None else json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=360) as response:return json.load(response)

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--server-exe',required=True);a.add_argument('--model-file',required=True);a.add_argument('--port',type=int,default=8091)
    args=a.parse_args()
    if os.name!='nt':raise RuntimeError('Este muestreador usa GetProcessMemoryInfo de Windows.')
    server,model=Path(args.server_exe).resolve(),Path(args.model_file).resolve()
    assert server.is_file() and model.is_file()
    digest=hashlib.sha256()
    with model.open('rb') as f:
        for chunk in iter(lambda:f.read(4*1024*1024),b''):digest.update(chunk)
    assert digest.hexdigest()==EXPECTED,'Pesos distintos de los evaluados en E02'
    with socket.socket() as s:s.bind(('127.0.0.1',args.port))
    cfg=json.loads((ROOT/'configs/qwen_rag.json').read_text(encoding='utf8'))
    qs={q['id']:q for q in read_jsonl(ROOT/'data/sample/qwen_questions.jsonl')}
    selected=[qs[i] for i in ['D01','I01','O01']]
    retriever=Retriever(read_jsonl(ROOT/'data/sample/wdbc_sources.jsonl'))
    out=ROOT/'eval/resource_probe';out.mkdir(parents=True,exist_ok=True)
    answers=[];samples=[];summaries=[]
    for condition in cfg['conditions']:
        stop=threading.Event();phase={'name':'carga'};started=time.perf_counter()
        cmd=[str(server),'-m',str(model),'--host','127.0.0.1','--port',str(args.port),'-c','2048','-t','2','-tb','2','-b','128','-ub','128','-np','1','-ngl','0']
        with (out/(condition+'_server.log')).open('w',encoding='utf8') as log:
            proc=subprocess.Popen(cmd,cwd=server.parent,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
            def collect():
                while not stop.is_set():
                    try:samples.append({'condition':condition,'elapsed_seconds':time.perf_counter()-started,'phase':phase['name'],**memory(proc.pid)})
                    except OSError:pass
                    stop.wait(.2)
            thread=threading.Thread(target=collect,daemon=True);thread.start()
            try:
                endpoint=f'http://127.0.0.1:{args.port}'
                for _ in range(180):
                    if proc.poll() is not None:raise RuntimeError('El servidor terminó antes de cargar; revisar log del ensayo.')
                    try:
                        status=request_json(endpoint+'/health')
                        if status.get('status')=='ok':break
                    except Exception:pass
                    time.sleep(1)
                else:raise TimeoutError('El modelo no llegó al estado ready en 180 segundos.')
                load_seconds=time.perf_counter()-started
                for q in selected:
                    phase['name']=q['id'];begin=time.perf_counter()
                    docs=retriever.search(q['question'],k=cfg['retrieval_k']) if condition=='rag' else []
                    context='\n'.join(f"[{d['id']}] {d['text']}" for d in docs) or '(Sin fuentes recuperadas)'
                    payload={'model':cfg['model_id'],'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':f"Contexto:\n{context}\n\nPregunta: {q['question']}"}],'temperature':cfg['temperature'],'seed':cfg['seed'],'max_tokens':cfg['max_tokens'],'cache_prompt':False,'stream':False}
                    result=request_json(endpoint+'/v1/chat/completions',payload)
                    answers.append({'condition':condition,'question_id':q['id'],'question':q['question'],'context':docs,'answer':result['choices'][0]['message']['content'],'seconds':time.perf_counter()-begin,'usage':result.get('usage'),'timestamp_utc':datetime.now(timezone.utc).isoformat()})
                    samples.append({'condition':condition,'elapsed_seconds':time.perf_counter()-started,'phase':q['id'],**memory(proc.pid)})
                    print(condition,q['id'],'ejecutado',round(answers[-1]['seconds'],2),'s',flush=True)
                group=[s for s in samples if s['condition']==condition]
                peak=max(s['peak_rss_os_bytes'] for s in group)
                assert peak>200*1024**2,'Memoria inesperadamente baja; comprobar proceso real del servidor.'
                rows=[r for r in answers if r['condition']==condition]
                summaries.append({'condition':condition,'n_questions':len(rows),'question_ids':[q['id'] for q in selected],'model_load_seconds':load_seconds,'mean_generation_seconds':sum(r['seconds'] for r in rows)/len(rows),'peak_server_rss_bytes':peak,'peak_server_rss_MiB':peak/1024**2,'max_sampled_private_committed_bytes':max(s['private_committed_bytes'] for s in group),'samples':len(group)})
            finally:
                stop.set();thread.join(timeout=3)
                if proc.poll() is None:proc.terminate()
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=10)
        (out/'answers.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in answers),encoding='utf8')
        with (out/'memory_samples.csv').open('w',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=list(samples[0]));w.writeheader();w.writerows(samples)
    report={'experiment':'E03 - ensayo adicional de recursos','completed_utc':datetime.now(timezone.utc).isoformat(),'platform':platform.platform(),'python':platform.python_version(),'logical_cpus':os.cpu_count(),'server_file':server.name,'model_file':model.name,'model_sha256':digest.hexdigest(),'config':cfg,'context_tokens':2048,'cpu_threads':2,'gpu_layers':0,'sample_interval_seconds':.2,'measurement':'GetProcessMemoryInfo.PeakWorkingSetSize: máximo residente del proceso servidor desde su arranque hasta terminar tres preguntas. Excluye cliente Python, SO y caché de archivos del sistema. PrivateUsage se reporta aparte y no se confunde con RSS.','limitations':['Ensayo descriptivo con tres preguntas por condición, posterior a las 60 respuestas de E02.','No reconstruye la memoria de la ejecución original.','Se reinicia el servidor entre condiciones; no se controla la caché de archivos del sistema ni la carga del equipo.','No implica mejora de exactitud factual ni benchmark universal de latencia.'],'conditions':summaries}
    (out/'resource_metrics.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(summaries,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
