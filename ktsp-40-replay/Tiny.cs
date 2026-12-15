#if TINY
// Build with -p:DefineConstants=TINY -p:StartupObject=Tiny
class Tiny {
    static void Main()=>Audit.CheckTiny();
}
partial class Audit {
    Audit(Random rng) {
        T=rng.Next(6,14); end=T*N;
        d=new long[end][];
        for(int x=0;x<end;x++) {
            d[x]=new long[end+N]; Array.Fill(d[x],Inf);
            d[x][x+N]=0;
            for(int y=N*(1+x/N);y<end+N;y++)
                if(x%N!=y%N) d[x][y]=rng.Next(1,80);
        }
    }
    // Independent forward subset DP directly on the raw graph, including depot revisits.
    long Oracle() {
        var dp=new long[end+N,1<<N];
        for(int x=0;x<end+N;x++) for(int m=0;m<1<<N;m++) dp[x,m]=Inf;
        dp[0,1]=0;
        for(int x=0;x<end;x++) for(int m=0;m<1<<N;m++) {
            if(dp[x,m]==Inf) continue;
            for(int y=N*(1+x/N);y<end+N;y++) {
                int after=m|(1<<(y%N));
                dp[y,after]=Math.Min(dp[y,after],dp[x,m]+d[x][y]);
            }
        }
        return dp[end,(1<<N)-1];
    }
    void Test(Random rng,int trial) {
        long answer=Oracle();
        Close();
        moves=new Edge[N*end][];
        bounds=new Bound[1+trial%2];
        for(int k=0;k<bounds.Length;k++) {
            using var mem=new MemoryStream();
            using var writer=new BinaryWriter(mem);
            for(int i=0;i<N;i++) writer.Write(i==0?0L:rng.NextInt64(-50,51));
            for(int i=0;i<N*N*N;i++) writer.Write(trial%3==0?ulong.MaxValue:(ulong)rng.Next(1<<N));
            mem.Position=0;
            bounds[k]=MakeBound(new BinaryReader(mem));
        }
        Need(!Below(answer) && Below(answer+1),$"oracle mismatch #{trial}");
    }
    public static void CheckTiny() {
        var rng=new Random(261214);
        var original=Console.Out;
        Console.SetOut(TextWriter.Null);
        for(int trial=0;trial<1000;trial++) new Audit(rng).Test(rng,trial);
        Console.SetOut(original);
        Log("1000 six-body networks agree with direct raw-arc subset DP at both cutoffs. Seed 261214, label cap 2.");
    }
}
#endif
