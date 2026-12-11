using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Drawing;
using System.Drawing.Imaging;
using System.Xml;

// These stubs keep SetupUI, game detection, game installation and resource extraction out of the test.
internal static class Installer {
    public static string Hash(string f) {
        using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(File.ReadAllBytes(f))).Replace("-","").ToLowerInvariant();
    }
}
internal static class UserPackage {
    public static void CheckPictures(){}
    public static IEnumerable<string> TeamRows() {
        return new[]{"56 2000127458 57 0","333 2000127458 500 0","500 57 500 0","501 56 501 0","502 2000127458 502 1",
                     "503 1234 503 0","999 9999 999 0","504 0 0 1","505 222 222 0","506 8999 506 0","507 8888 507 0","508 7777 508 0"};
    }
    public static string Placeholder(string dir){return "comeback27-assets/blank";}
}
internal static class PictureCases {
    static int colors=0, checks=0;
    static Dictionary<string,string> hashes=new Dictionary<string,string>();
    static void Assert(bool yes,string msg){if(!yes)throw new Exception(msg);checks++;}
    static void Pack(string root,string folder,params string[] records){
        var dir=Directory.CreateDirectory(Path.Combine(root,folder)).FullName;
        using(var writer=XmlWriter.Create(Path.Combine(dir,"config.xml"))){
            writer.WriteStartElement("list");
            foreach(var row in records){
                var p=row.Split(' ');
                string path=Path.Combine(dir,p[0]+".png");
                using(var bmp=new Bitmap(2,2,PixelFormat.Format32bppArgb)){
                    bmp.SetPixel(0,0,Color.FromArgb(255,++colors,0,4));bmp.Save(path,ImageFormat.Png);
                }
                hashes[p[0]]=Installer.Hash(path);
                writer.WriteStartElement("record");writer.WriteAttributeString("from",p[0]);writer.WriteAttributeString("to","graphics/pictures/"+p[1]);writer.WriteEndElement();
            }
            writer.WriteEndElement();
        }
    }
    static void Setup(string root){
        Console.WriteLine(Pictures.Apply("",root,false,s=>{}));
    }
    static void Match(string root,bool cities,params string[] cases){
        var dir=Path.Combine(root,cities?"FM Extra Time cities":"FM Extra Time stadiums","comeback27-assets");
        var doc=new XmlDocument();doc.Load(Path.Combine(dir,"config.xml"));
        var rows=doc.SelectNodes("//record[@from]");
        Assert(rows.Count==UserPackage.TeamRows().Count(),"Unmapped teams lost");
        var dict=rows.Cast<XmlElement>().ToDictionary(r=>r.GetAttribute("to"),r=>r.GetAttribute("from"));
        foreach(string row in cases){
            var p=row.Split(' ');
            string key="graphics/pictures/team/"+p[0]+"/kits/"+(cities?"fmetcity":"fmetstadium");
            string mapped=dict[key],src=p[1];
            Assert(src=="blank"?mapped=="blank":mapped!="blank" && Installer.Hash(Path.Combine(dir,mapped+".png"))==hashes[src],
                key+" expected "+src+" actual "+mapped);
        }
    }
    public static void Main(){
        try{Tests();}catch(Exception ex){
            for(var e=ex;e!=null;e=e.InnerException){
                Console.WriteLine(e.GetType().Name);
                try{Console.WriteLine(e.Message);}catch{}
                try{Console.WriteLine(e.StackTrace);}catch{}
            }
            Environment.ExitCode=1;
        }
    }
    static void Tests(){
        AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling",false);
        AppContext.SetSwitch("Switch.System.IO.BlockLongPaths",false);
        var root=Directory.CreateDirectory(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"test-"+Guid.NewGuid().ToString("N"))).FullName;
        var mixed=Path.Combine(root,"mixed");
        Pack(mixed,"Cities","s57 stadium/57/background","t57 club/57/city","t56 team/56/background","s56 stadium/56/stadium",
             "sBig stadium/2000127458/city","t333 team/333/city","s0 stadium/0/background","t0 team/0/city","t1234 team/1234/background",
             "s999 stadium/999/background","t222 club/222/background","s222 stadium/222/background");
        Pack(mixed,"Grounds","in57 stadium/57/stadium","out57 stadium/57/background","out56 stadium/56/background",
             "ground506 team/506/stadium","ground507 club/507/stadium","in7777 stadium/7777/stadium","in222 stadium/222/stadium");
        var ix=Pictures.Scan(mixed,s=>{});
        Assert(ix.City.Count==6 && ix.CityByStadium.Count==6,"Target ID namespace collision");
        Assert(ix.Missing==0 && ix.Invalid==0,"Test input missing");
        for(int repeat=0;repeat<2;repeat++){
            Setup(mixed);
            Match(mixed,true,"56 t57","333 t333","500 s57","501 s56","502 sBig","503 blank","999 blank","504 blank",
                  "505 t222","506 blank","507 blank","508 blank");
            Match(mixed,false,"56 blank","333 blank","500 in57","501 out56","502 blank","503 blank","999 blank","504 blank",
                  "505 in222","506 ground506","507 ground507","508 in7777");
        }
        var venue=Directory.CreateDirectory(Path.Combine(root,"venueOnly")).FullName;
        Setup(venue);Match(venue,true,"56 blank","500 blank","502 blank");
        Pack(venue,"City Maps","cityBig stadium/2000127458/background","city57 stadium/57/city");
        Setup(venue);
        Match(venue,true,"56 cityBig","333 cityBig","500 city57","501 blank","502 cityBig","503 blank");
        Match(venue,false,"56 blank","500 blank","502 blank");
        Console.WriteLine(Pictures.Apply("",venue,true,s=>{}));
        Assert(File.Exists(Path.Combine(venue,"City Maps","config.xml")) && Installer.Hash(Path.Combine(venue,"City Maps","cityBig.png"))==hashes["cityBig"],
            "Source pack was modified");
        var localized=Directory.CreateDirectory(Path.Combine(root,"localized")).FullName;
        Pack(localized,"\u56fe\u7247","town stadium/57/city","inside stadium/57/stadium","club club/333/city");
        Setup(localized);
        Match(localized,true,"500 town","333 club","56 blank");
        Match(localized,false,"500 inside","333 blank","56 blank");
        Console.WriteLine("PASS "+checks+" assertions, synthetic picture packs only.");
    }
}
