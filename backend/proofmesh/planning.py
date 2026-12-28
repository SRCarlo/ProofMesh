"""Bounded, deterministic constraint-search agent and independent validator.
No language-model service, Internet access or third-party optimizer required.
"""
from collections import Counter
from typing import Callable

class InputError(ValueError): pass
class NoSolution(ValueError): pass
class Cancelled(RuntimeError): pass


def validate_input(data: dict) -> dict:
    if not isinstance(data, dict): raise InputError('Dataset must be an object')
    def string(v): return isinstance(v,str) and 0 < len(v.strip()) <= 120
    def strings(v): return isinstance(v,list) and len(v)<=20 and all(string(x) for x in v) and len(set(v))==len(v)
    def indices(v,n): return isinstance(v,list) and bool(v) and all(type(x) is int and 0<=x<n for x in v) and len(set(v))==len(v)
    if not string(data.get('name')): raise InputError('Dataset name is required (1–120 characters)')
    slots=data.get('slots'); rooms=data.get('rooms'); sessions=data.get('sessions')
    if not strings(slots) or not 1<=len(slots)<=12: raise InputError('Provide 1–12 unique time slots')
    if not isinstance(rooms,list) or not 1<=len(rooms)<=10: raise InputError('Provide 1–10 rooms')
    if not isinstance(sessions,list) or not 1<=len(sessions)<=18: raise InputError('Provide 1–18 sessions')
    for entries, count, avail in [(rooms,'capacity','available'),(sessions,'attendance','allowed')]:
        ids=set()
        for item in entries:
            if not isinstance(item,dict) or not string(item.get('id')) or item['id'] in ids or not string(item.get('name')): raise InputError('Each room/session needs a unique ID and name')
            ids.add(item['id'])
            if type(item.get(count)) is not int or not 1<=item[count]<=10000: raise InputError(f'{count} must be an integer in 1–10000')
            if not strings(item.get('equipment')) or not indices(item.get(avail),len(slots)): raise InputError(f'Invalid equipment or {avail} list for {item["id"]}')
            if count=='attendance' and not string(item.get('group')): raise InputError('Every session requires a group (use everyone for shared events)')
    # Retain only documented synthetic fields; never evaluate user data as code.
    return {'name':data['name'], 'slots':slots, 'rooms':[{k:r[k] for k in ('id','name','capacity','equipment','available')} for r in rooms], 'sessions':[{k:s[k] for k in ('id','name','attendance','equipment','group','allowed')} for s in sessions]}


def scout(data:dict)->dict:
    grouped={}
    for s in data['sessions']:
        grouped[s['id']]=[{'room':r['id'],'slot':t,'waste':r['capacity']-s['attendance']} for r in data['rooms'] for t in s['allowed'] if t in r['available'] and r['capacity']>=s['attendance'] and set(s['equipment']).issubset(r['equipment'])]
    return {'candidates':grouped,'sessions':len(grouped),'candidate_count':sum(map(len,grouped.values()))}


def solve(data:dict, inventory:dict, cancel:Callable[[],bool]=lambda:False, limit:int=35000)->dict:
    """Most-constrained-first branch and bound; minimize unused seats.
    Returns best feasible solution found, never claims optimality if node budget hit.
    """
    sessions={s['id']:s for s in data['sessions']}
    candidates=inventory['candidates']; best=None; best_cost=float('inf'); nodes=0; exhausted=False
    if any(not candidates[s] for s in sessions): raise NoSolution('At least one session has no eligible room/time pair')
    chosen={}; used=set(); groups={};
    def fits(sid,c):
        t=c['slot']; group=sessions[sid]['group']; occupied=groups.get(t,set())
        return (c['room'],t) not in used and 'everyone' not in occupied and (not occupied if group=='everyone' else group not in occupied)
    def visit(cost):
        nonlocal nodes,best,best_cost,exhausted
        if cancel(): raise Cancelled('Task stopped by operator')
        if nodes>=limit: exhausted=True; return
        nodes+=1
        if len(chosen)==len(sessions):
            if cost<best_cost: best_cost=cost; best=[{'session':sid,'room':c['room'],'slot':c['slot']} for sid,c in chosen.items()]
            return
        options={sid:[c for c in candidates[sid] if fits(sid,c)] for sid in sessions if sid not in chosen}
        if any(not opts for opts in options.values()): return
        if cost+sum(min(c['waste'] for c in opts) for opts in options.values())>=best_cost:return
        sid=min(options,key=lambda s:(len(options[s]),s)); group=sessions[sid]['group']
        for c in sorted(options[sid],key=lambda a:(a['waste'],a['slot'],a['room'])):
            t=c['slot']; key=(c['room'],t); chosen[sid]=c;used.add(key);groups.setdefault(t,set()).add(group)
            visit(cost+c['waste'])
            groups[t].remove(group); used.remove(key);del chosen[sid]
            if exhausted:return
    visit(0)
    if best is None: raise NoSolution('Search budget exhausted without a solution' if exhausted else 'No conflict-free schedule exists')
    return {'assignments':sorted(best,key=lambda a:(a['slot'],a['room'],a['session'])),'unused_seats':int(best_cost),'nodes':nodes,'optimal':not exhausted,'algorithm':'MRV branch-and-bound'}


def verify(data:dict, plan:dict)->dict:
    """Independent constraint check from source data, not planner candidate lists."""
    rooms={r['id']:r for r in data['rooms']}; sessions={s['id']:s for s in data['sessions']}; errors=[]; counts=Counter(); occupied=set(); attendees={}; waste=0
    assignments=plan.get('assignments') if isinstance(plan,dict) else None
    if not isinstance(assignments,list): return {'valid':False,'errors':['Assignments must be a list'],'scheduled':0,'checks':0}
    for a in assignments:
        if not isinstance(a,dict): errors.append('Malformed assignment');continue
        sid=a.get('session'); rid=a.get('room'); slot=a.get('slot')
        if not isinstance(sid,str) or not isinstance(rid,str) or sid not in sessions or rid not in rooms or type(slot) is not int or not 0<=slot<len(data['slots']):errors.append('Unknown room, session or slot');continue
        s=sessions[sid]; r=rooms[rid];counts[sid]+=1
        if slot not in s['allowed'] or slot not in r['available']:errors.append(f'{sid}: slot unavailable')
        if s['attendance']>r['capacity']:errors.append(f'{sid}: room capacity exceeded')
        if any(e not in r['equipment'] for e in s['equipment']):errors.append(f'{sid}: equipment missing')
        if (rid,slot) in occupied:errors.append(f'{sid}: room double booked')
        occupied.add((rid,slot));g=s['group']; prev=attendees.setdefault(slot,[])
        if g=='everyone' and prev or 'everyone' in prev or g in prev: errors.append(f'{sid}: participant overlap')
        prev.append(g);waste+=r['capacity']-s['attendance']
    for sid in sessions:
        if counts[sid]!=1:errors.append(f'{sid}: expected one assignment, found {counts[sid]}')
    if type(plan.get('unused_seats')) is not int or plan['unused_seats']!=waste:errors.append('Claimed unused-seats metric does not match assignments')
    return {'valid':not errors,'errors':errors,'scheduled':sum(counts.values()),'checks':len(assignments)*6+len(sessions)+1,'unused_seats':waste}
