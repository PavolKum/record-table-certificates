partial class Audit {
    readonly record struct Label(long Cost,ulong Seen) : IComparable<Label> {
        public int CompareTo(Label other) => Cost.CompareTo(other.Cost);
    }
    class Bound {
        public long[] price=new long[N];
        public Label[][] labels;
        public long sum;
        public Bound(int nodes,BinaryReader reader) {
            labels=new Label[nodes*N][];
            for(int i=0;i<N;i++) {
                price[i]=reader.ReadInt64();
                Need(Math.Abs(price[i])<100_000*Unit,"price");
                sum+=price[i];
            }
            Need(price[0]==0,"depot");
        }
    }
    int Slot(int p,int x)=>p*end+x;
    static ulong Bit(int i)=>1UL<<i;
#if TINY
    const int Cap=2;
#else
    const int Cap=128;
#endif
    readonly Label[] bag=new Label[Cap+1];
    int used;
    long forget;
    // Keep an antichain. On overflow forget all bits of the most expensive label.
    void Offer(long cost,ulong seen) {
        if(cost>=forget) return;
        if(seen==0) {forget=cost;return;}
        for(int k=0;k<used;k++) {
            var l=bag[k];
            if(l.Cost<=cost && (l.Seen&seen)==l.Seen) return;
        }
        for(int k=used-1;k>=0;k--) {
            var l=bag[k];
            if(l.Cost>=cost && (l.Seen&seen)==seen) bag[k]=bag[--used];
        }
        bag[used++]=new(cost,seen);
        if(used>Cap) {
            int m=0;
            for(int k=1;k<used;k++) if(bag[k].Cost>bag[m].Cost) m=k;
            forget=Math.Min(forget,bag[m].Cost);
            bag[m]=bag[--used];
        }
    }
    Bound MakeBound(BinaryReader r) {
        var b=new Bound(end,r);
        var masks=new ulong[N*N*N];
        for(int k=0;k<masks.Length;k++) masks[k]=r.ReadUInt64();
        long size=0;
        for(int p=N-1;p>=0;p--) {
            for(int t=p;t<=(p==0?0:T-N+p);t++)
            for(int i=(p==0?0:1);i<(p==0?1:N);i++) {
                int x=t*N+i;
                var row=d[x];
                if(p==N-1) {
                    b.labels[Slot(p,x)]=[new(row[end],0)];
                    continue;
                }
                used=0; forget=Inf;
                ulong self=Bit(i);
                int offset=Slot(p+1,0);
                for(int u=t+1;u<=T-N+p+1;u++)
                for(int j=1;j<N;j++) {
                    if(i==j) continue;
                    int y=u*N+j;
                    long fee=row[y]-b.price[j];
                    var tail=b.labels[offset+y];
                    if(fee+tail[0].Cost>=forget) continue;
                    ulong keep=masks[(p*N+i)*N+j];
                    foreach(var l in tail) {
                        long cost=fee+l.Cost;
                        if(cost>=forget) break;
                        if((l.Seen&self)!=0) continue;
                        Offer(cost,(l.Seen|Bit(j))&keep);
                        if((keep & ~Bit(j))==0) break;
                    }
                }
                int n=0;
                for(int k=0;k<used;k++) if(bag[k].Cost<forget) bag[n++]=bag[k];
                if(forget<Inf) bag[n++]=new(forget,0);
                if(n==0) bag[n++]=new(Inf,0);
                var list=bag[..n];
                Array.Sort(list);
                b.labels[Slot(p,x)]=list;
                size+=n;
            }
            if(p%10==0) Log($"suffix {p}, {size} labels");
        }
        Log($"root bound {(b.sum+b.labels[0][0].Cost)/(decimal)Unit}");
        return b;
    }
}
