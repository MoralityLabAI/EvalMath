"""Local OpenAI-compatible Inky Mini rollout harness; explicit opt-in execution."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import URLError
import gym02 as g


def request_completion(endpoint, model, prompt, max_tokens, timeout):
    body = {"model":model,"messages":[
        {"role":"system","content":"Synthesize a typed set expression. Output a single JSON object."},
        {"role":"user","content":g.canonical(prompt)}],
        "temperature":0,"max_tokens":max_tokens}
    headers = {"Content-Type":"application/json"}
    token = os.environ.get("INKY_API_KEY")
    if token:
        headers["Authorization"] = "Bearer " + token
    req = Request(endpoint.rstrip("/")+"/chat/completions",data=json.dumps(body).encode(),headers=headers)
    with urlopen(req,timeout=timeout) as response:
        data = json.loads(response.read(2_000_000))
    return data["choices"][0]["message"]["content"], data.get("usage",{})


def rollout(split, roots, endpoint, model, out, max_tokens=512, timeout=60,
            request_fn=request_completion, allow_remote=False):
    parsed = urlparse(endpoint)
    if parsed.scheme not in ("http","https") or parsed.username or parsed.password:
        raise ValueError("invalid endpoint")
    if parsed.hostname not in ("localhost","127.0.0.1","::1") and not allow_remote:
        raise ValueError("remote endpoint requires --allow-remote")
    out.mkdir(parents=True,exist_ok=True)
    n = accepted = failures = 0
    with (out/"rollouts.jsonl").open("w") as log, (out/"verified_train.jsonl").open("w") as train:
        for i in range(roots):
            w = g.world(split,i)
            m = g.MemoryController()
            for expr in w["train"]:
                m.update(expr)
            for j,t in enumerate(w["tasks"]):
                prompt = g.task_prompt(t,m.library())
                n += 1
                try:
                    raw,usage = request_fn(endpoint,model,prompt,max_tokens,timeout)
                    verified = g.verify_proposal(t,raw)
                    row = {"schema":g.SCHEMA,"model":model,"split":split,"root":w["id"],
                           "task":j,"prompt":prompt,"raw":raw,"usage":usage,
                           "accepted":verified is not None}
                    if verified is not None:
                        accepted += 1
                        if split == "train":
                            train.write(g.canonical({"schema":g.SCHEMA,"split":"train","root":w["id"],
                                "task":j,"prompt":prompt,"completion":{"expr":verified},
                                "verification":{"exact_truth_table":True,"transport":True}})+"\n")
                except (URLError,TimeoutError,ValueError,KeyError,TypeError,IndexError) as exc:
                    failures += 1
                    row = {"split":split,"root":w["id"],"task":j,"accepted":False,
                           "error_type":type(exc).__name__}
                log.write(g.canonical(row)+"\n")
    receipt = {"n":n,"accepted":accepted,"request_failures":failures,"split":split,
               "model":model,"training_export":split=="train"}
    (out/"rollout_receipt.json").write_text(g.canonical(receipt)+"\n")
    print(g.canonical(receipt))
    return receipt


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--endpoint",default=os.environ.get("INKY_BASE_URL","http://127.0.0.1:8080/v1"))
    p.add_argument("--model",default=os.environ.get("INKY_MODEL","inky-mini"))
    p.add_argument("--split",choices=("train","dev"),default="train")
    p.add_argument("--roots",type=int,default=4)
    p.add_argument("--max-tokens",type=int,default=512)
    p.add_argument("--timeout",type=int,default=60)
    p.add_argument("--allow-remote",action="store_true")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if not 1 <= a.roots <= 256:
        p.error("roots must be 1..256")
    r=rollout(a.split,a.roots,a.endpoint,a.model,a.out,a.max_tokens,a.timeout,allow_remote=a.allow_remote)
    raise SystemExit(2 if r["request_failures"] else 0)
