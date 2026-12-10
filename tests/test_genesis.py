import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from genesis.core import *
from genesis.quality import assess, static_checks
from genesis.roles import ROLES,panels

GOOD={'index.html':'<!doctype html><html><head><title>Counter</title></head><body><h1>Counter app</h1><button>Count</button></body></html>'}
class FakeProvider:
    def __init__(self,budget,verdict='pass'): self.calls=0; self.budget=budget; self.verdict=verdict
    def ask(self,system,user):
        self.calls+=1
        return [{'task':'Build counter','acceptance':['Counter visible'],'backlog':['Add keyboard shortcuts'],'risks':[]},{'files':GOOD,'delete':[],'summary':'Initial UI'},{'verdict':self.verdict,'findings':['Reviewed markup'],'next':['Add controls']}][self.calls-1]
class Exhausted(FakeProvider):
    def ask(self,*args): self.calls+=1; raise ProviderError('Provider HTTP 429; retry on a later cycle')
class Tests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.out=self.root/'proposal.json'
    def tearDown(self): self.tmp.cleanup()
    def proposal(self,factory=FakeProvider): generate(self.root,self.out,'counter','Build a counter','web',factory); return read(self.out)
    def report(self,p,passed=True): return {'proposal_hash':digest(p),'candidate_hash':digest(p['files']) if p['files'] else None,'passed':passed,'mode':'isolated','checks':[{'name':'simulated execution','passed':passed,'detail':'unit-test fixture'}]}
    def test_roles(self): self.assertEqual(len(ROLES),49); self.assertIn('Animator',panels('pixel art game','web',0)['build'])
    def test_traversal(self):
        for p in ['../x.py','/etc/x.py','.github/workflows/evil.py','a/../x.py','a\\x.py','package.json','x/.git/a.py','a//b.py','x.exe']:
            with self.subTest(p=p),self.assertRaises(ValueError): validate_path(p)
    def test_collision(self):
        for f in [{'A.py':'x','a.py':'y'},{'a.py':'x','a.py/b.py':'y'}]:
            with self.assertRaises(ValueError): verify_files(f)
    def test_secret(self):
        with self.assertRaises(ValueError): verify_files({'a.txt':'-----BEGIN PRIVATE KEY-----'})
    def test_paid_model(self):
        with self.assertRaises(ValueError): FreeProvider(3,'openrouter/auto')
    def test_good_patch(self): self.assertEqual(apply_patch({}, {'files':GOOD,'delete':[]}),GOOD)
    def test_noop(self):
        with self.assertRaises(ValueError): apply_patch(GOOD,{'files':GOOD,'delete':[]})
    def test_release(self):
        p=self.proposal(); self.assertEqual(p['status'],'candidate'); self.assertEqual(p['calls'],3)
        self.assertTrue(publish(self.root,p,self.report(p))); self.assertEqual(source(self.root,'counter'),GOOD); self.assertEqual(registry(self.root)['usage']['calls'],3); self.assertEqual(registry(self.root)['projects']['counter']['version'],1)
    def test_static_only_rejects(self):
        p=self.proposal(); r=assess(self.root,p,'static'); self.assertTrue(all(x['passed'] for x in r['checks'])); self.assertFalse(r['passed']); self.assertFalse(publish(self.root,p,r)); self.assertFalse(source(self.root,'counter'))
    def test_failed_qa_keeps_old(self):
        p=self.proposal(); self.assertTrue(publish(self.root,p,self.report(p))); old=source(self.root,'counter'); state=read(self.root/'projects/counter/state.json'); cfg=read(self.root/'projects/counter/project.json'); p.update(base=digest(old),state_base=digest(state),attempt=2,project=cfg,files={'index.html':'<title>Bad</title>'}); self.assertFalse(publish(self.root,p,self.report(p,False))); self.assertEqual(source(self.root,'counter'),old); self.assertEqual(registry(self.root)['projects']['counter']['version'],1)
    def test_review_failure(self):
        p=self.proposal(lambda b:FakeProvider(b,'fail')); self.assertEqual(p['status'],'rejected'); self.assertIsNone(p['files']); self.assertFalse(publish(self.root,p,self.report(p,False)))
    def test_quota_failure_persisted(self):
        p=self.proposal(Exhausted); self.assertEqual(p['status'],'deferred'); self.assertFalse(publish(self.root,p,self.report(p,False))); self.assertEqual(registry(self.root)['usage']['calls'],1); self.assertEqual(choose(self.root,'','','web')['id'],'counter')
    def test_daily_budget(self):
        r=registry(self.root); r['usage']={'day':day(),'calls':DAILY_LIMIT}; write(self.root/'docs/status.json',r); p=self.proposal(); self.assertEqual(p['calls'],0); self.assertEqual(p['status'],'deferred')
    def test_stale_rejected(self):
        p=self.proposal(); publish(self.root,p,self.report(p));
        with self.assertRaises(ValueError): publish(self.root,p,self.report(p))
    def test_report_tampering(self):
        p=self.proposal(); r=self.report(p); r['proposal_hash']='bad';
        with self.assertRaises(ValueError): publish(self.root,p,r)
    def test_candidate_mismatch(self):
        p=self.proposal(); r=self.report(p); r['candidate_hash']='wrong'; self.assertFalse(publish(self.root,p,r))
    def test_immutable_brief(self):
        p=self.proposal(); publish(self.root,p,self.report(p));
        with self.assertRaises(ValueError): choose(self.root,'counter','different','web')
    def test_invalid_code(self): self.assertFalse(all(c['passed'] for c in static_checks({'app.py':'def broken('},'python')))
    def test_restricted_operations(self):
        for f,r in [({'app.py':'import subprocess'},'python'),({'index.html':'<script src="https://bad.example/x.js"></script>'},'web'),({'app.mjs':'fetch("https://bad.example")'},'node')]: self.assertFalse(all(c['passed'] for c in static_checks(f,r)))
    def test_missing_docker_fails_closed(self):
        p=self.proposal(); b=self.root/'deps'; (b/'node_modules/playwright').mkdir(parents=True)
        with patch('genesis.quality.docker_exec',return_value=(False,'Docker unavailable')): r=assess(self.root,p,browser_lib=b)
        self.assertFalse(r['passed'])
    def test_empty_idle(self): generate(self.root,self.out); self.assertEqual(read(self.out),{'status':'idle'})
    def test_role_outputs_are_json(self): self.assertEqual(parse_object('```json\n{"ok":true}\n```'),{'ok':True})
    def test_pause_scheduled(self):
        p=self.proposal(); publish(self.root,p,self.report(p)); cfg=read(self.root/'projects/counter/project.json');cfg['active']=False;write(self.root/'projects/counter/project.json',cfg);self.assertIsNone(choose(self.root,'','','web'))
    def test_continuous_ready(self):
        self.assertFalse(automatic_ready(self.root))
        p=self.proposal(); publish(self.root,p,self.report(p)); self.assertTrue(automatic_ready(self.root))
        r=registry(self.root); r['usage']['calls']=DAILY_LIMIT-2; write(self.root/'docs/status.json',r); self.assertFalse(automatic_ready(self.root))
        r['usage']['day']='2000-01-01'; write(self.root/'docs/status.json',r); self.assertTrue(automatic_ready(self.root))
    def test_continuous_provider_cooldown(self):
        p=self.proposal(Exhausted); publish(self.root,p,self.report(p,False)); self.assertFalse(automatic_ready(self.root))
        r=registry(self.root); r['usage']['retry_after']='2000-01-01T00:00:00+00:00'; write(self.root/'docs/status.json',r); self.assertTrue(automatic_ready(self.root))
    def test_continuous_pause(self):
        p=self.proposal(); publish(self.root,p,self.report(p)); path=self.root/'projects/counter/project.json'; cfg=read(path); cfg['active']=False; write(path,cfg); self.assertFalse(automatic_ready(self.root))
if __name__=='__main__': unittest.main()
