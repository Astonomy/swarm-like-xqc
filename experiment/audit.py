"""Audit independent film authoring and repair sessions, including native children."""
from collections import Counter
import csv
from datetime import datetime
import json
from pathlib import Path
import sys
import pricing

SESSIONS = Path.home()/".codex/sessions"
PLANNER = ("gpt-6.3-astra","high")
PHASES = ("initial","repair1","repair2")


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    if path.exists():
        with path.open(encoding="utf-8-sig") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)


def threads(folder, session):
    sessions, candidates = {}, {}
    cutoff=datetime.fromisoformat(read(folder/"record.json")["start"]).timestamp()-600
    for day in SESSIONS.glob("*/*/*"):
        if day.name.isdigit() and day.is_dir() and day.stat().st_mtime >= cutoff-86400:
            for p in day.glob("rollout-*.jsonl"):
                if p.stat().st_mtime < cutoff:
                    continue
                with p.open(encoding="utf8") as file:
                    first = file.readline()
                if not first.strip():
                    continue
                m = json.loads(first)["payload"]
                candidates[m["id"]] = (m,p)
    while True:
        count = len(sessions)
        for ident, (m,p) in candidates.items():
            source = m.get("source")
            spawn = source.get("subagent",{}).get("thread_spawn",{}) if isinstance(source,dict) and isinstance(source.get("subagent"),dict) else {}
            parent = m.get("parent_thread_id") or spawn.get("parent_thread_id")
            if m.get("session_id")==session or ident==session or parent in sessions:
                sessions[ident] = (m,p)
        if len(sessions)==count:
            break
    return sessions


def audit(log):
    log=Path(log)
    rec=read(log/"record.json")
    task,arm,phase=rec["task"],rec["arm"],rec["phase"]
    issues=set()
    if (rec["model"],rec["effort"])!=PLANNER:
        issues.add("unexpected_planner_configuration")
    events=list(lines(log/"events.jsonl"))
    session=next((e["thread_id"] for e in events if e.get("type")=="thread.started"),None)
    if not session:
        raise ValueError(f"{log}: missing Codex session ID")
    totals,root,children,astra=Counter(),Counter(),Counter(),Counter()
    seen={}
    timeline=[]
    processes=[]
    responses=[]
    native=rec.get("native_qwen",False)
    local_responses={}
    for ident,(meta,path) in threads(log,session).items():
        per=Counter()
        cloud=Counter()
        contexts={}
        turns=set()
        final=None
        for x in lines(path):
            p=x["payload"]
            if x["type"]=="turn_context":
                contexts[p.get("turn_id")]=(p.get("model"),p.get("effort"))
            if x["type"]=="token_usage_record" and p["thread_id"]==ident:
                if ident==session and p["model"]!=PLANNER[0]:
                    issues.add("unexpected_planner_model")
                response=p["response_id"]
                identity=(ident,p["model"],p["usage"])
                if response in seen:
                    if seen[response]!=identity:
                        raise ValueError(f"{log}: conflicting usage records for {response}")
                    continue
                seen[response]=identity
                effort=contexts.get(p["turn_id"],(None,None))[1]
                if p["model"]==PLANNER[0] and effort!=PLANNER[1]:
                    issues.add(f"astra_effort_{effort}_thread_{ident}")
                turns.add(p["turn_id"])
                per.update(p["usage"])
                if native and ident!=session and p["model"]=="qwen4":
                    local_responses[response]=(p["usage"]["input_tokens"],p["usage"]["output_tokens"])
                else:
                    cloud.update(p["usage"])
                if p["model"]==PLANNER[0]:
                    astra.update(p["usage"])
                responses.append(dict(time=x["timestamp"],thread=ident,model=p["model"],
                                      effort=effort,
                                      response=p["response_id"],**p["usage"]))
                final=p["thread_token_usage"]
        if not per:
            if ident==session:
                raise ValueError(f"{log}: missing planner usage")
            issues.add(f"missing_worker_usage_{ident}")
            continue
        used={contexts.get(t,(None,None)) for t in turns}
        if ident==session and used!={PLANNER}:
            issues.add("unexpected_planner_context")
        for key in ("input_tokens","output_tokens","total_tokens","cached_input_tokens","reasoning_output_tokens"):
            if key in final and per[key]!=final[key]:
                raise ValueError(f"{log}: {ident} {key} sum {per[key]} differs from {final[key]}")
        if native and ident!=session:
            models={m for m,_ in used}
            if models!={"qwen4"}:
                issues.add("unexpected_child_model")
        totals.update(cloud)
        (root if ident==session else children).update(cloud)
        processes.append(dict(id=ident,parent=meta.get("parent_thread_id"),path=meta.get("agent_path"),
                              version=meta["cli_version"],contexts=sorted(used,key=str),usage=dict(per)))
    if not root or totals["total_tokens"]!=totals["input_tokens"]+totals["output_tokens"]:
        raise ValueError(f"{log}: missing planner usage or mismatched total")
    completed=[e["usage"] for e in events if e["type"]=="turn.completed"]
    if completed and not rec.get("timeout") and not rec["exit"]:
        for key in ("input_tokens","output_tokens","cached_input_tokens"):
            if root[key]!=sum(turn.get(key,0) for turn in completed):
                raise ValueError(f"{log}: planner {key} differs from CLI turn total")
    actions=Counter()
    spawned=set()
    for event in events:
        if event["type"]!="item.completed":
            continue
        item=event["item"]
        kind=item["type"]
        if kind=="agent_message":
            timeline.append(dict(action=kind,text=item["text"]))
        elif kind in ("collab_tool_call","mcp_tool_call"):
            key=item.get("server","codex")+"."+item["tool"]
            if item["tool"]=="spawn_agent" and item.get("status")=="completed":
                spawned.update(item["receiver_thread_ids"])
            actions[key]+=1
            timeline.append(dict(action=key,status=item.get("status"),receivers=item.get("receiver_thread_ids"),
                                 arguments=item.get("arguments")))
        elif kind=="file_change":
            timeline.append(dict(action=kind,changes=item.get("changes"),status=item.get("status")))
        elif kind=="command_execution":
            actions[kind]+=1
    requests=list(lines(log/"qwen.jsonl"))
    if len({r["id"] for r in requests})!=len(requests):
        raise ValueError(f"{log}: duplicate local request IDs")
    qin=sum(r.get("input",0) for r in requests)
    qout=sum(r.get("output",0) for r in requests)
    missing=spawned-{p["id"] for p in processes}
    if missing:
        issues.update(f"missing_worker_usage_{ident}" for ident in missing)
    if native:
        local_log={r["response"]:(r["input"],r["output"]) for r in requests if r.get("response")}
        if local_log!=local_responses or len(local_log)!=sum("response" in r for r in requests):
            issues.add("local_token_mismatch")
        if arm!="C" or children or (qout and not spawned):
            issues.add("unexpected_delegation")
    elif (arm!="B" and (children or spawned)) or (arm!="C" and requests):
        issues.add("unexpected_delegation")
    if phase=="initial":
        if (arm=="B" and not (children and spawned)) or (arm=="C" and not qout):
            issues.add("initial_delegation_missing")
    bill=pricing.estimate([r for r in responses if r["response"] not in local_responses],session,qin,qout)
    child_models=sorted({r["model"] for r in responses if r["thread"]!=session})
    implemented=[r for r in requests if r.get("published_sha256")]
    latest={r["target"]:r["published_sha256"] for r in implemented}
    sealed=read(log/"files.json") if (log/"files.json").exists() else None
    retained=sum(sealed.get(k)==v for k,v in latest.items()) if sealed is not None else None
    result=dict(task=task,arm=arm,phase=phase,session=session,start=rec["start"],end=rec["end"],
                compliant=not issues,issues="|".join(sorted(issues)),
                seconds=rec["seconds"],budget=rec["budget"],exit=rec["exit"],
                timeout=rec.get("timeout",False),astra_in=astra["input_tokens"],
                astra_cached=astra["cached_input_tokens"],astra_out=astra["output_tokens"],
                astra_total=astra["total_tokens"],child_models="|".join(child_models),
                cached=totals["cached_input_tokens"],uncached=totals["input_tokens"]-totals["cached_input_tokens"],
                cache_write=totals["cache_write_input_tokens"],
                codex_in=totals["input_tokens"],codex_out=totals["output_tokens"],codex_total=totals["total_tokens"],
                reasoning=totals["reasoning_output_tokens"],main_out=root["output_tokens"],child_out=children["output_tokens"],
                worker_output_share=round((children["output_tokens"]+qout)/max(1,totals["output_tokens"]+qout),5),
                qwen_published_files=len(latest),qwen_unchanged_files=retained,
                main= root["total_tokens"],children=children["total_tokens"],agents=len(processes),
                native_children=len(processes)-1,
                responses=len(seen),qwen_in=qin,qwen_out=qout,qwen_total=qin+qout,qwen_calls=len(requests),
                qwen_errors=sum("error" in r for r in requests),
                qwen_seconds=round(sum(r.get("wall_s",0) for r in requests),3),
                shell=actions["command_execution"],**pricing.columns(bill))
    details=dict(result=result,session=session,threads=processes,actions=actions,timeline=timeline,
                 responses=sorted(responses,key=lambda r:r["time"]),pricing=bill)
    (log/"price.json").write_text(json.dumps(bill,indent=2),encoding="utf8")
    (log/"audit.json").write_text(json.dumps(details,ensure_ascii=False,indent=2),encoding="utf8")
    print(phase,arm,result["seconds"],result["astra_total"],result["agents"],result["qwen_total"],dict(actions))
    return result


def write_csv(path,rows):
    with path.open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def group_total(root,rows):
    """Sum only agent wall time. Render and verification are logged by the media driver."""
    arm=rows[0]["arm"]
    initial=[r for r in rows if r["phase"]=="initial"]
    repairs=[r for r in rows if r["phase"]!="initial"]
    def cost(part,key="api_equivalent_usd"):
        values=[r[key] for r in part]
        return None if None in values else round(sum(values),10)

    result=dict(task="blender",arm=arm,phases="|".join(r["phase"] for r in rows),
                compliant=all(r["compliant"] for r in rows),
                issues="|".join(f"{r['phase']}_{s}" for r in rows for s in r["issues"].split("|") if s),
                rounds=len(rows),repairs=len(repairs),timeouts=sum(r["timeout"] for r in rows),
                failed_exits=sum(r["exit"]!=0 for r in rows),
                initial_seconds=initial[0]["seconds"] if initial else None,
                repair_seconds=round(sum(r["seconds"] for r in repairs),3),
                seconds=round(sum(r["seconds"] for r in rows),3),
                qwen_seconds=round(sum(r["qwen_seconds"] for r in rows),3))
    for key in ("astra_in","astra_cached","astra_out","astra_total","cached","uncached","cache_write",
                "codex_in","codex_out","codex_total","reasoning","main_out","child_out","main","children",
                "agents","native_children","responses","qwen_in","qwen_out","qwen_total","qwen_calls",
                "qwen_errors","shell"):
        result[key]=sum(r[key] for r in rows)
    result["worker_output_share"]=round((result["child_out"]+result["qwen_out"])/
                                       max(1,result["codex_out"]+result["qwen_out"]),5)
    latest={}
    for r in rows:
        log=root/"logs"/r["phase"]/arm
        for q in lines(log/"qwen.jsonl"):
            if q.get("published_sha256"):
                latest[q["target"]]=q["published_sha256"]
    seal=log/"files.json"
    final=read(seal) if seal.exists() else None
    result["qwen_published_files"]=len(latest)
    result["qwen_unchanged_files"]=sum(final.get(k)==v for k,v in latest.items()) if final is not None else None
    for key in ("child_models","unpriced_models"):
        result[key]="|".join(sorted({m for r in rows for m in r[key].split("|") if m}))
    result.update(initial_usd=cost(initial) if initial else None,repair_usd=cost(repairs),
                  main_usd=cost(rows,"main_usd"),children_usd=cost(rows,"children_usd"),
                  qwen_api_usd=cost(rows,"qwen_api_usd"),api_equivalent_usd=cost(rows),
                  price_date=pricing.AS_OF)
    return result


def summarize(root):
    root=Path(root)
    rows=[]
    baseline=None
    sessions=set()
    responses=set()
    for phase in PHASES:
        for arm in "ABC":
            log=root/"logs"/phase/arm
            if not (log/"record.json").is_file():
                continue
            rec=read(log/"record.json")
            if not rec.get("end"):
                continue
            if (rec["task"],rec["arm"],rec["phase"])!=("blender",arm,phase):
                raise ValueError(f"{log}: trial identity mismatch")
            if phase=="initial":
                variant=tuple(rec[k] for k in ("budget","initial","task_sha256"))+(rec.get("style_sha256"),)
                if baseline and baseline!=variant:
                    raise ValueError(f"{log}: different initial conditions")
                baseline=variant
            row=audit(log)
            ids={p["response"] for p in read(log/"audit.json")["responses"]}
            if row["session"] in sessions or ids & responses:
                raise ValueError(f"{log}: duplicated session or response across trials")
            sessions.add(row["session"])
            responses.update(ids)
            rows.append(row)
    if rows:
        totals=[group_total(root,[r for r in rows if r["arm"]==arm])
                for arm in sorted({r["arm"] for r in rows})]
        write_csv(root/"usage.csv",rows)
        write_csv(root/"totals.csv",totals)
    return rows


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("Usage: python experiment/audit.py <film-output-directory>")
    summarize(Path(sys.argv[1]))
