"""Deterministic checks and isolated execution. Never run generated code on the host."""
from __future__ import annotations
import argparse, ast, json, os, re, subprocess, tempfile
from pathlib import Path
from .core import digest, read, write, verify_files, validate_path, require_id

REMOTE = re.compile(r'(?i)(?:\b(?:src|href)\s*=\s*[\"\']\s*(?:https?:)?//|@import\s+(?:url\()?\s*[\"\']?https?://|url\(\s*[\"\']?https?://)')
DANGEROUS_PY={'subprocess','socket','ctypes','multiprocessing','resource','pty','telnetlib','ftplib','smtplib','urllib','http','requests','pickle','marshal','importlib'}
DANGEROUS_JS=re.compile(r'(?i)(?:\b(?:require\s*\(|from\s+|import\s*\()\s*[\"\'](?:node:)?(?:child_process|net|tls|dgram|http|https|cluster|worker_threads|vm)(?:[\"\'/])|\b(?:eval|Function)\s*\(|\b(?:fetch|WebSocket|EventSource|XMLHttpRequest)\s*\()')

def static_checks(files,runtime):
    checks=[]
    def add(name,ok,detail=''): checks.append({'name':name,'passed':bool(ok),'detail':detail[:800]})
    try: verify_files(files); add('File policy',True,f'{len(files)} files; {sum(len(v.encode()) for v in files.values())} bytes')
    except Exception as e: add('File policy',False,str(e)); return checks
    entry={'web':'index.html','python':'app.py','node':'app.mjs'}.get(runtime)
    add('Runtime entrypoint',entry in files,str(entry))
    errors=[]; risky=[]
    for name,content in files.items():
        suffix=Path(name).suffix.lower()
        if suffix=='.py':
            try:
                tree=ast.parse(content,filename=name)
                for n in ast.walk(tree):
                    if isinstance(n,(ast.Import,ast.ImportFrom)):
                        imports=[x.name for x in n.names] if isinstance(n,ast.Import) else [n.module or '']
                        if any(x.split('.')[0] in DANGEROUS_PY for x in imports): risky.append(name+': restricted import')
                    if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in {'eval','exec','compile','__import__'}: risky.append(name+': dynamic execution')
            except SyntaxError as e: errors.append(f'{name}:{e.lineno}: {e.msg}')
        elif suffix in {'.json','.webmanifest'}:
            try: json.loads(content)
            except ValueError as e: errors.append(f'{name}: invalid JSON')
        elif suffix in {'.html','.css','.svg'} and REMOTE.search(content): risky.append(name+': remote asset reference')
        elif suffix in {'.js','.mjs'} and DANGEROUS_JS.search(content): risky.append(name+': restricted JS operation')
    add('Python/JSON syntax',not errors,'; '.join(errors) or 'Parsed supported source files')
    add('Restricted operation scan',not risky,'; '.join(risky) or 'No matching restricted patterns (heuristic only)')
    return checks

def docker_exec(image,mounts,command,timeout=85):
    args=['docker','run','--rm','--log-driver','none','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','256','--memory','1200m','--cpus','1.5','--user','10001:10001','--tmpfs','/tmp:rw,exec,nosuid,size=256m','--shm-size','256m','-e','HOME=/tmp','-e','PYTHONDONTWRITEBYTECODE=1','-w','/candidate']
    for host,target in mounts: args += ['--mount',f'type=bind,source={Path(host).resolve()},target={target},readonly']
    # Random container name enables forced cleanup on timeout. Output is streamed to a temporary file, not memory.
    import uuid
    name='genesis-qa-'+uuid.uuid4().hex[:12]; args+=['--name',name,image]+command
    try:
        run=subprocess.run(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=timeout)
        return run.returncode==0, f'Exit {run.returncode}' if run.returncode else 'Execution completed successfully'
    except subprocess.TimeoutExpired:
        subprocess.run(['docker','rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15,check=False)
        return False,'Execution exceeded time limit'
    except OSError as e: return False,'Docker unavailable: '+type(e).__name__

def assess(root,proposal,mode='isolated',browser_lib=None):
    report={'proposal_hash':digest(proposal),'candidate_hash':None,'passed':False,'mode':mode,'checks':[]}
    if proposal.get('status')!='candidate': return report
    files=proposal['files']; runtime=proposal['project']['runtime']; pid=require_id(proposal['project']['id']); report['candidate_hash']=digest(files)
    checks=static_checks(files,runtime); report['checks']=checks
    if not all(c['passed'] for c in checks): return report
    if mode!='isolated': return report # static checks alone never authorize release
    def add(name,answer): checks.append({'name':name,'passed':answer[0],'detail':answer[1]})
    with tempfile.TemporaryDirectory(prefix='genesis-candidate-') as temp:
        d=Path(temp); d.chmod(0o755)
        for rel,content in files.items():
            p=d/validate_path(rel); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(content,encoding='utf-8'); p.chmod(0o644)
        mounts=[(d,'/candidate')]
        trusted=root/'qa'
        contract=trusted/'contracts'/f'{pid}.json'
        if runtime=='python':
            add('Isolated Python smoke',docker_exec('python:3.12-slim',mounts,['python','-I','-c',"import sys,runpy;sys.path.insert(0,'/candidate');sys.argv=['app.py','--self-test'];runpy.run_path('/candidate/app.py',run_name='__main__')"]))
        elif runtime=='node':
            add('Isolated Node syntax and smoke',docker_exec('node:22-bookworm-slim',mounts,['node','--check','app.mjs']))
            add('Isolated Node execution',docker_exec('node:22-bookworm-slim',mounts,['node','app.mjs','--self-test']))
        elif runtime=='web':
            if not browser_lib or not (browser_lib/'node_modules'/'playwright').exists(): add('Browser execution',(False,'Trusted Playwright package missing'))
            else:
                browser_mounts=mounts+[(trusted,'/trusted'),(browser_lib,'/deps')]
                add('Independent browser smoke and owner assertions',docker_exec('mcr.microsoft.com/playwright:v1.51.1-noble',browser_mounts,['node','/trusted/browser.cjs',pid],timeout=100))
        if runtime in ('python','node') and contract.exists():
            # Trusted owner cases: expected exit code and exact stdout or substring; run only inside sandbox.
            try:
                cases=read(contract)['cli']; assert isinstance(cases,list) and len(cases)<=15
                for i,case in enumerate(cases):
                    argv=case['args']; assert isinstance(argv,list) and all(isinstance(x,str) for x in argv)
                    # harness compares outputs internally; mount only read-only trusted checks.
                    image='python:3.12-slim' if runtime=='python' else 'node:22-bookworm-slim'
                    if runtime=='python': command=['python','-I','/trusted/cli_python.py',pid,str(i)]
                    else: command=['node','/trusted/cli_node.cjs',pid,str(i)]
                    add(f'Owner CLI case {i+1}',docker_exec(image,mounts+[(trusted,'/trusted')],command))
            except (KeyError,TypeError,ValueError,AssertionError): add('Owner contract',(False,'Invalid CLI contract'))
    report['passed']=all(c['passed'] for c in checks)
    return report

def main():
    p=argparse.ArgumentParser(); p.add_argument('--root',type=Path,default=Path.cwd()); p.add_argument('--proposal',type=Path,required=True); p.add_argument('--out',type=Path,required=True); p.add_argument('--browser-lib',type=Path); p.add_argument('--static-only',action='store_true'); a=p.parse_args()
    r=assess(a.root.resolve(),read(a.proposal),'static' if a.static_only else 'isolated',a.browser_lib); write(a.out,r); print(json.dumps(r,indent=2))
if __name__=='__main__': main()
