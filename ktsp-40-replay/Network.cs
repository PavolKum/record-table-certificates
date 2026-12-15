using System.Globalization;
using System.Security.Cryptography;
using System.Numerics;

partial class Audit {
#if TINY
    const int N=6;
#else
    const int N=40;
#endif
    const long Unit=100_000_000, Inf=1L<<60;
    readonly int T, end;
    readonly long[][] d;
    readonly int[] filed=new int[N+1];
    long target;
    static readonly System.Diagnostics.Stopwatch clock=System.Diagnostics.Stopwatch.StartNew();
    static void Log(string msg) => Console.WriteLine($"{clock.Elapsed.TotalSeconds:F2}s  {msg}");
    static void Need(bool ok,string msg) { if (!ok) throw new InvalidDataException(msg); }

    static int ReadInt(ReadOnlySpan<char> s, ref int k) {
        int n=0, start=k;
        while (s[k]!=' ') {
            int v=s[k++]-'0';
            Need(v>=0 && v<10,"integer");
            n=10*n+v;
        }
        Need(k++>start,"blank field");
        return n;
    }

    public Audit(int grid,string raw,string sol,bool plant) {
        T=grid-1; end=N*T;
        Need(T==80 || T==160,"grid");
        using (var stream=File.OpenRead(raw)) {
            string sha=Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();
            Need(sha==(T==80?"d3a7d7a6f1b186e970faeef0c1b1334555416ac2b3ca749ba0b8470138f3b1dc":
                "b233a59c11f34ac4606440051f17d70cdeee6f7e06b51c0d84e58c93a94b1b1e"),"network hash");
            Log($"grid={grid} SHA256={sha}");
        }
        int count=0;
        var next=new int[end+N];
        foreach(var line in File.ReadLines(sol)) {
            if(line.StartsWith('c')) continue;
            var e=line.Split(' ').Select(int.Parse).ToArray();
            Need(e.Length==4 && e[0]>=0 && e[0]<N && e[2]>=0 && e[2]<N &&
              e[1]>=0 && e[1]<e[3] && e[3]<=T && e[0]!=e[2],"tour arc");
            int x=e[0]+N*e[1], y=e[2]+N*e[3];
            Need(filed[count]==x,"continuity");
            next[x]=filed[++count]=y;
        }
        Need(count==N && filed[N]==end && filed.Take(N).Select(x=>x%N).Distinct().Count()==N,"coverage");
        d=new long[end+N][];
        for(int x=0;x<end;x++) {
            d[x]=new long[end+N]; Array.Fill(d[x],Inf);
        }
        var input=File.ReadLines(raw).GetEnumerator();
        while(input.MoveNext() && input.Current.StartsWith('c')) {}
        int arcs=N*T+(N-1)*N*T*(T+1)/2;
        Need(input.Current==$"p ektps {N} {grid} {arcs}","header");
        int found=0, read=0;
        decimal total=0;
        while(input.MoveNext()) {
            ReadOnlySpan<char> s=input.Current;
            int k=0, a=ReadInt(s,ref k), t=ReadInt(s,ref k), b=ReadInt(s,ref k), u=ReadInt(s,ref k);
            Need(a<N && b<N && t<u && u<=T,"arc");
            int x=a+N*t,y=b+N*u;
            Need(d[x][y]==Inf,"duplicate arc");
            var token=s[k..];
            Need(token.Length<=26,"decimal precision");
            decimal w=decimal.Parse(token,NumberStyles.AllowDecimalPoint,CultureInfo.InvariantCulture);
            Need(a==b ? (w==0 && u==t+1) : (w>1 && w<10_000_000),"arc range");
            if(next[x]==y) {
                Need(w.Scale<=18,"sum precision");
                found++; total+=w;
                d[x][y]=(long)decimal.Ceiling(w*Unit);
                target+=d[x][y];
            } else d[x][y]=a==b ? 0 : (long)decimal.Floor(w*Unit)-1;
            read++;
        }
        input.Dispose();
        Need(found==N && read==arcs,"missing edge");
        Need(total==(T==80?316527.1084013404817m:306598.4556437385695m),"submitted sum");
        Log($"{read} arcs, filed exact {total}, adversarial target {target}");
        if(plant) {
            // Replace one transfer by a detour via a depot revisit. One integer tick cheaper.
            int x=filed[1],y=filed[2],z=N*(x/N+1);
            Need(z/N<y/N && d[x][z]<Inf && d[z][y]<Inf,"plant");
            d[x][z]=d[x][y]/2;
            d[z][y]=d[x][y]-d[x][z]-1;
            Log($"CONTROL planted depot revisit at t={z/N}, known cost {target-1}");
        }
    }

    // DAG, ordered by time. All futures of y have already been settled.
    void Close() {
        int lanes=Vector<long>.Count;
        for(int x=end-1;x>=0;x--) {
            long[] row=d[x];
            for(int y=(x/N+1)*N;y<end;y++) {
                long cost=row[y];
                if(cost>=Inf) continue;
                long[] tail=d[y];
                var add=new Vector<long>(cost);
                int z=(y/N+1)*N;
                for(;z<=row.Length-lanes;z+=lanes)
                    Vector.Min(new Vector<long>(row,z),add+new Vector<long>(tail,z)).CopyTo(row,z);
                for(;z<row.Length;z++) row[z]=Math.Min(row[z],cost+tail[z]);
            }
        }
        Log($"closed, vector width {lanes}");
    }
}
