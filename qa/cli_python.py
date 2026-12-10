import json,sys,subprocess
from pathlib import Path
case=json.loads((Path('/trusted/contracts')/(sys.argv[1]+'.json')).read_text())['cli'][int(sys.argv[2])]
r=subprocess.run([sys.executable,'-I','-c',"import sys,runpy;sys.path.insert(0,'/candidate');sys.argv=['app.py',*sys.argv[1:]];runpy.run_path('/candidate/app.py',run_name='__main__')",*case['args']],capture_output=True,text=True,timeout=15)
assert r.returncode==case.get('exit',0)
if 'stdout' in case: assert r.stdout.strip()==case['stdout']
if 'contains' in case: assert case['contains'] in r.stdout
