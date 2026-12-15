partial class Audit {
    static void Main(string[] args) {
        var a=new Audit(int.Parse(args[0]),args[1],args[2],args.Contains("plant"));
        a.Close();
        using var r=new BinaryReader(File.OpenRead(args[3]));
        var bounds=new List<Bound>();
        while(r.BaseStream.Position<r.BaseStream.Length) bounds.Add(a.MakeBound(r));
        a.Prove(bounds.ToArray(),args.Contains("plant"));
    }
}
