"""Equal-cost triangle reference model; not a BPDU, timer, or IOS emulator."""
import heapq

def tree(bridges, links, down=()):
    # Model input BIDs are illustrative; actual hardware MACs must be observed.
    bid=lambda s:(bridges[s]['priority'], bridges[s]['mac'])
    root=min(bridges,key=bid)
    live=[l for l in links if l['id'] not in down]
    graph={s:[] for s in bridges}
    for l in live:
        graph[l['a']].append((l['b'],l['cost']))
        graph[l['b']].append((l['a'],l['cost']))
    dist={root:0}
    heap=[(0,root)]
    while heap:
        d,s=heapq.heappop(heap)
        if d!=dist[s]: continue
        for n,w in graph[s]:
            nd=d+w
            if nd<dist.get(n,float('inf')):
                dist[n]=nd
                heapq.heappush(heap,(nd,n))
    parent={}
    for s in dist:
        if s==root: continue
        candidates=[n for n,w in graph[s] if n in dist and dist[n]+w==dist[s]]
        parent[s]=min(candidates,key=bid)
    roles={}
    for l in live:
        a,b=l['a'],l['b']
        if a not in dist or b not in dist: continue
        designated=min((a,b),key=lambda s:(dist[s],bid(s)))
        other=b if designated==a else a
        roles[(l['id'],designated)]='DESG'
        roles[(l['id'],other)]='ROOT' if parent.get(other)==designated else 'ALTN'
    forwarding={l['id'] for l in live if roles.get((l['id'],l['a'])) in ('ROOT','DESG') and roles.get((l['id'],l['b'])) in ('ROOT','DESG')}
    return root,dist,parent,roles,forwarding
