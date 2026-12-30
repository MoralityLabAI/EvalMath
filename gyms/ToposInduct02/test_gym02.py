import json
from pathlib import Path
from random import Random
import tempfile
import unittest
import gym02 as g
import inky_rollout as api
import macro_rollout as macros


class Topos02Tests(unittest.TestCase):
    def test_macro_mining(self):
        p=g.template("and","not",0)
        expr=g.instantiate(p,g.VARS[:2])
        self.assertIn(p,g.motifs(expr))
        m=g.MemoryController(4)
        for _ in range(10):
            m.update(expr)
        self.assertEqual(m.library(),[p])
        self.assertEqual(len(g.sham_library(m.library(),Random(0))),1)
        self.assertNotEqual(g.sham_library(m.library(),Random(0)),m.library())

    def test_compilation(self):
        lib=[g.template("or","and",0)]
        for xs in ([],lib):
            rows,attempts=g.compile_library(xs)
            self.assertEqual(len(rows),g.CAP)
            self.assertEqual(len(set(s for s,_ in rows)),len(rows))
            self.assertTrue(all(g.signature(e)==s and g.transport_check(e) for s,e in rows))
            self.assertGreaterEqual(attempts,len(rows))

    def test_world_novelty(self):
        w=g.world("dev",0)
        train={g.signature(e) for e in w["train"]}
        self.assertEqual(len(w["tasks"]),g.TASKS)
        for t in w["tasks"]:
            self.assertEqual(g.opcount(t["expr"]),4)
            self.assertNotIn(t["truth"],train)
            self.assertTrue(g.transport_check(t["expr"]))
        self.assertEqual(len({t["truth"] for t in w["tasks"]}),g.TASKS)
        self.assertNotEqual(w,g.world("train",0))
        with self.assertRaises(ValueError):
            g.world("confirm",0)

    def test_quotient(self):
        for s in (0,255,128,150,170):
            q=g.quotient_certificate(s)
            self.assertTrue(g.verify_quotient(q))
            self.assertLessEqual(q["n_classes"],512)
            q["classes"]=[0]*512
            q["n_classes"]=1
            if s not in (0,255):
                self.assertFalse(g.verify_quotient(q))

    def test_proposals_and_export(self):
        t=g.world("train",0)["tasks"][0]
        self.assertEqual(g.verify_proposal(t,g.canonical({"expr":t["expr"]})),t["expr"])
        self.assertIsNone(g.verify_proposal(t,'{"expr":["and",["a"]]}'))
        self.assertIsNone(g.verify_proposal(t,'{"expr":["invalid"]}'))
        for split in ("train","dev"):
            w=g.world(split,0)
            answers=iter([g.canonical({"expr":t["expr"]}) for t in w["tasks"]])
            def mock(endpoint,model,prompt,max_tokens,timeout):
                self.assertNotIn("truth",prompt)
                self.assertNotIn("expr",prompt)
                return next(answers),{"completion_tokens":10}
            with tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp)
                r=api.rollout(split,1,"http://localhost:8080/v1","mock",out,request_fn=mock)
                self.assertEqual(r["accepted"],g.TASKS)
                self.assertEqual(len((out/"verified_train.jsonl").read_text().splitlines()),
                                 g.TASKS if split=="train" else 0)

    def test_all_sham_strata_and_macro_labels(self):
        for i in range(g.DEV):
            w = g.world("dev",i)
            m = g.MemoryController()
            for e in w["train"]:
                m.update(e)
            lib = m.library()
            sham = g.sham_library(lib,Random(i))
            self.assertEqual([g.arity(p) for p in lib],[g.arity(p) for p in sham])
            self.assertFalse(set(lib)&set(sham))
        rows=list(macros.oracle_records())
        self.assertEqual(len(rows),48)
        self.assertTrue(all(x["split"]=="train" and x["verification"]["passed"] for x in rows))
        w=g.world("train",0)
        targets=iter([g.canonical({"library":g.ranked(macros.counts_for(w["train"][:n]))})
                      for n in (12,24,36)])
        def mock(endpoint,model,prompt,max_tokens,timeout):
            self.assertIn("verified_training_expressions",prompt)
            return next(targets),{}
        with tempfile.TemporaryDirectory() as tmp:
            receipt=macros.run_model("train",1,"http://localhost:8080/v1","mock",Path(tmp),request_fn=mock)
            self.assertEqual(receipt["optimal"],3)
            self.assertEqual(len((Path(tmp)/"macro_verified_train.jsonl").read_text().splitlines()),3)

    def test_root(self):
        w=g.evaluate(g.world("dev",1))
        self.assertEqual(len(w["rows"]),g.TASKS)
        self.assertTrue(g.verify_quotient(w["quotient"]))
        self.assertLessEqual(w["memory_state_entries"],12)
        self.assertEqual(set(w["rows"][0]["arms"]),{"fixed","memory12","memory36","batch36","sham0","sham1","sham2"})


if __name__=="__main__":
    unittest.main()
