from dataclasses import replace
import tempfile
import unittest
from pathlib import Path
from spiral_ln.harness_native import Broker, experiment, fixture, git, induce, policy


class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = experiment()

    def test_induction(self):
        self.assertEqual(len(self.result['positive_graph']), 2)
        self.assertEqual(len(self.result['graph']), 4)
        self.assertEqual(induce(self.result['training'][0]['trace']), {})
        self.assertTrue(all(not r['complete'] for r in self.result['training'][-2:]))
        self.assertTrue(all(k[0]!='certificate' for k, v in self.result['graph']))

    def test_paired_census(self):
        rows = self.result['rows']
        self.assertEqual(len(rows), 288)
        self.assertEqual(len({(r['root'], r['arm'], r['fault']) for r in rows}), 288)
        for t in self.result['totals'].values():
            self.assertEqual((t['tools'], t['stops'], t['complete'], t['correct']), (108, 60, 12, 72))

    def test_native_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)/'git'; git(repo,'init','--bare','--object-format=sha1')
            task = fixture(repo,'sum','train',0)
            oid = git(repo,'hash-object','-w','--stdin',data=b'[true]').decode().strip()
            b = Broker(repo,replace(task,oid=oid)); r = b.dispatch(None,policy(b.task,0,None))
            with self.assertRaises(ValueError): b.dispatch(r,policy(b.task,1,r))
            self.assertEqual(b.calls,1)
            self.assertIs(b.last,r)
            task = fixture(repo,'certificate','train',0)
            oid = git(repo,'hash-object','-w','--stdin',data=b'{"n": 3, "sum": 7}').decode().strip()
            b = Broker(repo,replace(task,oid=oid)); r = b.dispatch(None,policy(b.task,0,None))
            s = b.dispatch(r,policy(b.task,1,r))
            self.assertIs(s.value,False)
            self.assertIs(b.dispatch(s,policy(b.task,2,s)).value,False)

    def test_conflicting_trace(self):
        row = self.result['training'][0]['trace'][1]
        other = dict(row,root='other',action=('unexpected',row['action'][1]))
        self.assertEqual(induce([row,other]),{})

    def test_capability(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)/'git'; git(repo,'init','--bare','--object-format=sha1')
            task = fixture(repo,'sum','train',0); b = Broker(repo,task)
            with self.assertRaises(PermissionError): b.dispatch(None,('blob','0'*40))
            r = b.dispatch(None,policy(task,0,None))
            with self.assertRaises(PermissionError): b.dispatch(r,('sha',r.value))
            s = b.dispatch(r,policy(task,1,r))
            with self.assertRaises(PermissionError): b.dispatch(r,policy(task,2,s))
            with self.assertRaises(PermissionError): b.dispatch(s,('equal',True,True))
            self.assertIs(b.dispatch(s,policy(task,2,s)).value,True)
            self.assertEqual(b.calls,3)


if __name__ == '__main__': unittest.main()
