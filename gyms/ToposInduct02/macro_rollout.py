"""Train-only macro invention labels and opt-in local model proposal evaluation."""
import argparse
from collections import Counter
import json
from pathlib import Path
from urllib.parse import urlparse
from urllib.error import URLError
import os
import gym02 as g
from inky_rollout import request_completion


def counts_for(stream):
    return Counter(p for e in stream for p in g.motifs(e))


def macro_score(lib, counts):
    # Each raw training expression has exactly two operations, hence at most one
    # two-operator fragment. On this stream there is no overlapping-use double count.
    if len(lib) > 3 or len(set(lib)) != len(lib):
        raise ValueError("duplicate or oversized library")
    if any(p not in g.PATTERNS or g.arity(p) < 2 or
           counts[p] <= 2 + g.arity(p) for p in lib):
        raise ValueError("template lacks positive net reuse")
    return sum(counts[p] - 2 - g.arity(p) for p in lib)


def prompt_for(stream):
    return {"verified_training_expressions": stream,
            "grammar": g.OPS, "variables": ["a","b","c"],
            "task": "Invent up to three distinct reusable two-operator templates. Replace leaves with distinct p0,p1,p2 in left-to-right order. Exclude double complement. Each occurrence saves one operation; each definition costs 2 plus the number of arguments. Maximize total positive net savings. Return JSON object with key library and array of template ASTs."}


def verify_macro(stream, raw):
    counts = counts_for(stream)
    target = g.ranked(counts)
    optimum = macro_score(target,counts)
    try:
        if len(raw) > 16384:
            raise ValueError("too large")
        xs = json.loads(raw)["library"]
        if not isinstance(xs,list):
            raise ValueError("library must be array")
        lib = [g.as_tuple(x) for x in xs]
        score = macro_score(lib,counts)
        return {"valid":True,"score":score,"optimum":optimum,
                "optimal":score==optimum,"library":lib}
    except (ValueError, TypeError, KeyError, RecursionError):
        return {"valid":False,"score":None,"optimum":optimum,
                "optimal":False,"library":None}


def oracle_records():
    for i in range(g.TRAIN):
        w = g.world("train",i)
        for n in (12,24,36):
            stream = w["train"][:n]
            target = g.ranked(counts_for(stream))
            result = verify_macro(stream,g.canonical({"library":target}))
            assert result["optimal"]
            yield {"schema":g.SCHEMA,"split":"train","root":w["id"],"prefix":n,
                   "prompt":prompt_for(stream),"completion":{"library":target},
                   "verification":{"optimal_net_savings":result["optimum"],"passed":True}}


def run_model(split, roots, endpoint, model, out, request_fn=request_completion, allow_remote=False):
    url = urlparse(endpoint)
    if url.scheme not in ("http","https") or url.username or url.password:
        raise ValueError("invalid endpoint")
    if url.hostname not in ("localhost","127.0.0.1","::1") and not allow_remote:
        raise ValueError("remote endpoint requires --allow-remote")
    out.mkdir(parents=True,exist_ok=True)
    n=valid=optimal=failures=0
    with (out/"macro_rollouts.jsonl").open("w") as log, (out/"macro_verified_train.jsonl").open("w") as train:
        for i in range(roots):
            w=g.world(split,i)
            for size in (12,24,36):
                stream=w["train"][:size]
                prompt=prompt_for(stream)
                n+=1
                try:
                    raw,usage=request_fn(endpoint,model,prompt,512,60)
                    result=verify_macro(stream,raw)
                    valid+=result["valid"]
                    optimal+=result["optimal"]
                    row={"schema":g.SCHEMA,"split":split,"root":w["id"],"prefix":size,
                         "prompt":prompt,"raw":raw,"usage":usage,"verification":result}
                    if split=="train" and result["optimal"]:
                        train.write(g.canonical({"schema":g.SCHEMA,"split":split,"root":w["id"],"prefix":size,
                            "prompt":prompt,"completion":{"library":result["library"]},"verification":result})+"\n")
                except (URLError,TimeoutError,ValueError,KeyError,TypeError,IndexError) as e:
                    failures+=1
                    row={"split":split,"root":w["id"],"prefix":size,"error_type":type(e).__name__}
                log.write(g.canonical(row)+"\n")
    receipt={"n":n,"valid":valid,"optimal":optimal,"request_failures":failures,"split":split,"model":model}
    (out/"macro_receipt.json").write_text(g.canonical(receipt)+"\n")
    print(g.canonical(receipt))
    return receipt


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--oracle",action="store_true")
    p.add_argument("--endpoint",default=os.environ.get("INKY_BASE_URL","http://127.0.0.1:8080/v1"))
    p.add_argument("--model",default=os.environ.get("INKY_MODEL","inky-mini"))
    p.add_argument("--split",choices=("train","dev"),default="train")
    p.add_argument("--roots",type=int,default=16)
    p.add_argument("--allow-remote",action="store_true")
    a=p.parse_args()
    if not 1<=a.roots<=256:
        p.error("roots must be 1..256")
    if a.oracle:
        a.out.mkdir(parents=True,exist_ok=True)
        rows=list(oracle_records())
        (a.out/"macro_oracle_train.jsonl").write_text("".join(g.canonical(x)+"\n" for x in rows))
        print(g.canonical({"macro_oracle_train_records":len(rows)}))
    else:
        r=run_model(a.split,a.roots,a.endpoint,a.model,a.out,allow_remote=a.allow_remote)
        raise SystemExit(2 if r["request_failures"] else 0)
