partial class Audit {
    readonly record struct Edge(long Estimate,int Y):IComparable<Edge> {
        public int CompareTo(Edge other)=>Estimate.CompareTo(other.Estimate);
    }
    Bound[] bounds;
    Edge[][] moves;
    Dictionary<ulong,long>[] memo;
    long calls,states,cutoff;
    readonly int[] path=new int[N+1];
    Edge[] Expand(int p,int x) {
        var b=bounds[^1];
        var list=new List<Edge>();
        for(int j=1;j<N;j++) {
            if(j==x%N) continue;
            long best=Inf;
            for(int u=x/N+1;u<=T-N+p+1;u++) {
                int y=N*u+j;
                long w=d[x][y];
                if(w>=best) continue; // can take earlier arrival and wait for free
                best=w;
                long est=w-b.price[j]+b.labels[Slot(p+1,y)][0].Cost;
                list.Add(new(est,y));
            }
        }
        list.Sort();
        return list.ToArray();
    }
    bool Search(int p,int x,ulong mask,long spent,long leftA,long leftB) {
        calls++;
        path[p]=x;
        if(p==N-1) {
            long cost=spent+d[x][end];
            if(cost>=cutoff) return false;
            path[N]=end;
            Need(path.Take(N).Select(v=>v%N).Distinct().Count()==N,"witness bodies");
            long sum=0;
            for(int i=1;i<=N;i++) {
                Need(path[i]/N>path[i-1]/N,"witness times");
                sum+=d[path[i-1]][path[i]];
            }
            Need(cost==sum,"witness cost");
            Log($"witness {cost} "+string.Join(" ",path.Select(v=>$"{v%N}@{v/N}")));
            return true;
        }
        int id=Slot(p,x);
        for(int k=bounds.Length-1;k>=0;k--) {
            long room=cutoff-spent-(k==0?leftA:leftB);
            bool possible=false;
            foreach(var l in bounds[k].labels[id]) {
                if(l.Cost>=room) break;
                if((l.Seen&mask)==0) {possible=true; break;}
            }
            if(!possible) return false;
        }
        var seen=memo[id]??=new();
        if(seen.TryGetValue(mask,out long old) && old<=spent) return false;
        seen[mask]=spent;
        states++;
        if(states%1_000_000==0) Log($"{states} expansions, {calls} calls");
        Need(states<=12_000_000,"inconclusive: expansion cap");
        long threshold=cutoff-spent-leftB;
        foreach(var e in moves[id]??=Expand(p,x)) {
            if(e.Estimate>=threshold) break;
            int y=e.Y, j=y%N;
            if((mask&Bit(j))!=0) continue;
            if(Search(p+1,y,mask|Bit(j),spent+d[x][y],
                leftA-bounds[0].price[j],leftB-bounds[^1].price[j])) return true;
        }
        return false;
    }
    bool Below(long limit) {
        states=calls=0;
        cutoff=limit;
        memo=new Dictionary<ulong,long>[N*end];
        bool hit=Search(0,0,1,0,bounds[0].sum,bounds[^1].sum);
        Log($"strict < {limit} found={hit}, {states} expansions, {calls} calls");
        return hit;
    }
    void Prove(Bound[] bs,bool plant) {
        Need(bs.Length is 1 or 2,"hint count");
        bounds=bs;
        moves=new Edge[N*end][];
        Need(Below(target)==plant,"unexpected search outcome");
        if(!plant) Need(Below(target+1) && path.SequenceEqual(filed),"positive control failed");
        Log(plant?"PLANT DETECTED":"PROVED unique optimum on the supplied grid");
    }
}
