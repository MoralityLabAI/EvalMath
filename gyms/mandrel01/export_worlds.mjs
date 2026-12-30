// Export only the public synthetic train/development partitions, never confirmation.
import { writeFileSync } from "node:fs";
import { cfg, world } from "./gym.mjs";
const split=process.argv[2], path=process.argv[3];
if (!["train","dev"].includes(split)||!path) throw Error("usage: node export_worlds.mjs train|dev OUTPUT.jsonl");
const seed=split==="train"?cfg.trainSeed:cfg.devSeed, n=split==="train"?cfg.trainRoots:cfg.devRoots;
writeFileSync(path,Array.from({length:n},(_,i)=>JSON.stringify({schema:"mandrel-01/world/v1",split,...world(seed,i)})).join("\n")+"\n");
