using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Xml;
using System.Drawing;
using System.Drawing.Imaging;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;

internal static class Pictures {
    static readonly string[] Names={"FM Extra Time stadiums","FM Extra Time cities","FM Extra Time trophies"};
    const string Data="comeback27-assets", Tag="FM27 Comeback Skin 27.2.0 picture setup v1";
    static readonly StringComparer C=StringComparer.OrdinalIgnoreCase;
    static readonly UTF8Encoding U=new UTF8Encoding(false);
    static readonly Regex Target=new Regex(@"^graphics/pictures/(club|team|stadium|comp|continent)/(\d+)/(stadium|background|city|trophy|logo)$",RegexOptions.IgnoreCase);
    static readonly Regex Numeric=new Regex(@"^\d+$");
    [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool CreateHardLink(string to,string from,IntPtr security);
    internal static string DefaultFolder(){return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),@"Sports Interactive\Football Manager 27\graphics");}
    internal static string LastFolder(){try{string p=File.ReadAllText(PrefFile()).Trim();if(Directory.Exists(p))return p;}catch(IOException){}catch(UnauthorizedAccessException){}return DefaultFolder();}
    static string PrefFile(){return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),@"FM27 Comeback Skin Setup\graphics-path.txt");}
    internal static void Remember(string p){try{Directory.CreateDirectory(Path.GetDirectoryName(PrefFile()));File.WriteAllText(PrefFile(),p,U);}catch(IOException){}catch(UnauthorizedAccessException){}}
    static bool Link(string p){return (File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0;}
    static void Plain(string p){for(string q=Path.GetFullPath(p);q!=null;q=Path.GetDirectoryName(q)){if((File.Exists(q)||Directory.Exists(q))&&Link(q))throw new IOException("Select the actual folder instead of a linked path: "+q);}}
    static string Key(string s){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(U.GetBytes(s))).Replace("-","").ToLowerInvariant();}
    static string H(string s){return Installer.Hash(s);}
    static void Put(string tmp,string dest){if(File.Exists(dest))File.Replace(tmp,dest,null,true);else File.Move(tmp,dest);}
    static void AtomicText(string path,string text){string tmp=path+"."+Guid.NewGuid().ToString("N")+".tmp";try{File.WriteAllText(tmp,text,U);Put(tmp,path);}finally{File.Delete(tmp);}}
    static bool Managed(string n){return Names.Contains(n,C)||C.Equals(n,"fmet stadiums")||C.Equals(n,"fmet cities");}
    static IEnumerable<string> Dirs(string root){var todo=new Stack<string>();todo.Push(root);while(todo.Count>0){string d=todo.Pop();yield return d;var kids=Directory.GetDirectories(d);Array.Sort(kids,C);for(int j=kids.Length-1;j>=0;j--){string k=kids[j];if(!Link(k)&&!Managed(Path.GetFileName(k))&&!C.Equals(Path.GetFileName(k),Data))todo.Push(k);}}}
    static IEnumerable<string[]> Rows(string f){var opt=new XmlReaderSettings{DtdProcessing=DtdProcessing.Ignore,XmlResolver=null};using(var r=XmlReader.Create(f,opt))while(r.Read()){if(r.NodeType!=XmlNodeType.Element||!C.Equals(r.LocalName,"record"))continue;string a=r.GetAttribute("from"),b=r.GetAttribute("to");if(!string.IsNullOrEmpty(a)&&!string.IsNullOrEmpty(b))yield return new[]{a,b.Replace('\\','/').Trim()};}}
    static readonly string[] Exts={".jpg",".jpeg",".png",".gif",".webp"};
    static string Photo(string dir,string name,ref Dictionary<string,string> byName){
        name=name.Replace('/','\\');if(Path.IsPathRooted(name)||name.IndexOf(':')>=0||name.Split('\\').Contains(".."))return null;
        string f=Path.GetFullPath(Path.Combine(dir,name));string prefix=Path.GetFullPath(dir).TrimEnd('\\')+"\\";
        if(!f.StartsWith(prefix,StringComparison.OrdinalIgnoreCase))return null;
        foreach(string x in Exts.Contains(Path.GetExtension(f),C)?new[]{f}:Exts.Select(e=>f+e)){
            if(File.Exists(x)){Plain(x);return x;}
        }
        // Recover a moved images subfolder only when its filename is unique in the pack.
        if(byName==null){byName=new Dictionary<string,string>(C);foreach(string d in Dirs(dir))foreach(string x in Directory.EnumerateFiles(d)){
            if(!Exts.Contains(Path.GetExtension(x),C)||Link(x))continue;string k=Path.GetFileNameWithoutExtension(x);
            if(byName.ContainsKey(k))byName[k]=null;else byName.Add(k,x);
        }}
        string found;byName.TryGetValue(Path.GetFileNameWithoutExtension(f),out found);return found;
    }
    internal sealed class Index {
        internal readonly Dictionary<string,string> Inside=new Dictionary<string,string>(),Outside=new Dictionary<string,string>(),Club=new Dictionary<string,string>(),City=new Dictionary<string,string>(),Trophy=new Dictionary<string,string>();
        // City packs can target a venue instead of a team. The two ID spaces overlap.
        internal readonly Dictionary<string,string> CityByStadium=new Dictionary<string,string>();
        internal readonly HashSet<string> LegacyTrophy=new HashSet<string>();internal int Missing,Invalid;
    }
    internal static Index Scan(string root,Action<string> progress){
        var ix=new Index();foreach(string d in Dirs(root)){string cfg=Path.Combine(d,"config.xml");if(!File.Exists(cfg)||Link(cfg))continue;
            Dictionary<string,string> fallback=null;
            string rel=d.Substring(root.Length).TrimStart(Path.DirectorySeparatorChar), top=rel.Split(Path.DirectorySeparatorChar)[0];
            bool cityPack=Regex.IsMatch(Path.GetFileName(d),@"cit(y|ies)",RegexOptions.IgnoreCase)||(Regex.IsMatch(top,@"cit(y|ies)",RegexOptions.IgnoreCase)&&top.IndexOf("stadium",StringComparison.OrdinalIgnoreCase)<0);
            try{foreach(var row in Rows(cfg)){var m=Target.Match(row[1]);if(!m.Success)continue;
                string group=m.Groups[1].Value.ToLowerInvariant(),id=m.Groups[2].Value,kind=m.Groups[3].Value.ToLowerInvariant();Dictionary<string,string> table=null;
                if(group=="comp"&&kind=="trophy"){long v;if(long.TryParse(id,out v)&&v>7)table=ix.Trophy;}
                else if(group=="continent"&&kind=="logo"){if(File.Exists(cfg+".fmet-original"))ix.LegacyTrophy.Add(id);continue;}
                else if(cityPack&&(group=="club"||group=="team"||group=="stadium")&&(kind=="background"||kind=="city"||kind=="stadium"))table=group=="stadium"?ix.CityByStadium:ix.City;
                else if(group=="stadium" && (kind=="background"||kind=="stadium"||kind=="city"))table=kind=="background"?ix.Outside:ix.Inside;
                else if((group=="team"||group=="club")&&(kind=="stadium"||kind=="background"||kind=="city"))table=kind=="stadium"?ix.Club:ix.City;
                if(table==null||table.ContainsKey(id))continue;string img=Photo(d,row[0],ref fallback);if(img==null){ix.Missing++;continue;}table.Add(id,img);
            }}catch(XmlException){ix.Invalid++;}
        }return ix;
    }
    static string Source(Dictionary<string,string> t,string id){string p;return id!="0"&&t.TryGetValue(id,out p)?p:null;}
    // Source packs remain read-only. Normal RGB images can share disk space via hard links.
    static bool FourChannels(string file){
        using(var r=new BinaryReader(File.OpenRead(file))){
            if(r.BaseStream.Length<4||r.ReadByte()!=255||r.ReadByte()!=216)return false;
            while(r.BaseStream.Position+4<=r.BaseStream.Length){
                if(r.ReadByte()!=255)return false;int m=r.ReadByte();while(m==255&&r.BaseStream.Position<r.BaseStream.Length)m=r.ReadByte();if(m==217||m==218)return false;
                if(m==216||m==1||(m>=208&&m<=215))continue;int n=(r.ReadByte()<<8)|r.ReadByte();long end=r.BaseStream.Position+n-2;if(n<2||end>r.BaseStream.Length)return false;
                if(m>=192&&m<=207&&m!=196&&m!=200&&m!=204&&n>=8){r.BaseStream.Position+=5;return r.ReadByte()==4;}
                r.BaseStream.Position=end;
            }
        }return false;
    }
    static bool IsWebP(string f){
        using(var st=File.OpenRead(f)){byte[] h=new byte[12];return st.Read(h,0,h.Length)==h.Length&&h[0]==82&&h[1]==73&&h[2]==70&&h[3]==70&&h[8]==87&&h[9]==69&&h[10]==66&&h[11]==80;}
    }
    static bool WebPToPng(string file,string output){
        try{using(var st=File.OpenRead(file)){
            var decoder=System.Windows.Media.Imaging.BitmapDecoder.Create(st,System.Windows.Media.Imaging.BitmapCreateOptions.PreservePixelFormat,System.Windows.Media.Imaging.BitmapCacheOption.OnLoad);
            var encoder=new System.Windows.Media.Imaging.PngBitmapEncoder();encoder.Frames.Add(decoder.Frames[0]);
            using(var target=File.Create(output))encoder.Save(target);
        }return true;}catch(NotSupportedException){return false;}catch(FileFormatException){return false;}catch(System.Runtime.InteropServices.COMException){return false;}
    }
    static string Asset(string source,string assets,bool trophy){
        var fi=new FileInfo(source);string id=Key(fi.FullName+"|"+fi.Length+"|"+fi.LastWriteTimeUtc.Ticks);string stem=Path.Combine(assets,id);
        foreach(var ext in new[]{".jpg",".png"})if(File.Exists(stem+ext))return Data+"/"+id;
        string tmp=Path.Combine(assets,Guid.NewGuid().ToString("N")+".tmp");try{
            if(IsWebP(source)){if(!WebPToPng(source,tmp))return null;File.Move(tmp,stem+".png");return Data+"/"+id;}
            string ext;bool convert;
            using(var stream=File.OpenRead(source))using(var im=Image.FromStream(stream,true,false)){
                bool png=im.RawFormat.Guid==ImageFormat.Png.Guid,jpeg=im.RawFormat.Guid==ImageFormat.Jpeg.Guid;
                bool cmyk=(im.Flags & (int)(ImageFlags.ColorSpaceCmyk|ImageFlags.ColorSpaceYcck))!=0 || ((int)im.PixelFormat)==8207 || (jpeg&&FourChannels(source));
                convert=(!png&&!jpeg)||cmyk;ext=png||(!jpeg&&trophy)?".png":".jpg";
                if(convert){using(var bmp=new Bitmap(im.Width,im.Height,ext==".png"?PixelFormat.Format32bppArgb:PixelFormat.Format24bppRgb)){
                    using(var g=Graphics.FromImage(bmp)){if(ext==".jpg")g.Clear(Color.Black);g.DrawImage(im,0,0,bmp.Width,bmp.Height);}bmp.Save(tmp,ext==".png"?ImageFormat.Png:ImageFormat.Jpeg);}}
            }
            if(!convert && !CreateHardLink(tmp,source,IntPtr.Zero))File.Copy(source,tmp);
            File.Move(tmp,stem+ext);return Data+"/"+id;
        }finally{if(File.Exists(tmp))File.Delete(tmp);}
    }
    static bool Legacy(string folder,int cat){
        if(cat==2)return false;string cfg=Path.Combine(folder,"config.xml");
        try{using(var r=new StreamReader(cfg))for(int i=0;i<12&&!r.EndOfStream;i++){var s=r.ReadLine();if(s.Contains("FM Extra Time:")&&s.Contains(cat==0?"fmetstadium":"fmetcity"))return true;}}catch(IOException){}return false;
    }
    static void CheckState(string folder,int cat){
        Plain(folder);string cfg=Path.Combine(folder,"config.xml"),a=Path.Combine(folder,Data),tag=Path.Combine(a,"owner.txt"),stamp=Path.Combine(a,"current.sha256");
        Plain(cfg);Plain(a);Plain(tag);Plain(stamp);
        string live=Path.Combine(a,"config.xml"),liveStamp=Path.Combine(a,"local-config.sha256");Plain(live);Plain(liveStamp);
        if(File.Exists(liveStamp)&&(!File.Exists(live)||H(live)!=File.ReadAllText(liveStamp)))throw new IOException("The generated mapping was edited. Back it up before changing "+live);
        if(File.Exists(live)&&!File.Exists(liveStamp))throw new IOException("An unrelated mapping already exists. It was left unchanged: "+live);
        if(Directory.Exists(a)&&(!File.Exists(tag)||File.ReadAllText(tag)!=Tag))throw new IOException("A different folder already uses "+a);
        if(File.Exists(stamp)&&(!File.Exists(cfg)||H(cfg)!=File.ReadAllText(stamp)))throw new IOException("The generated mapping was edited. Back it up before changing "+cfg);
        if(File.Exists(cfg)&&!File.Exists(stamp)&&!Legacy(folder,cat))throw new IOException("An unrelated mapping already exists. It was left unchanged: "+cfg);
    }
    static void Ensure(string f){Directory.CreateDirectory(f);string m=Path.Combine(f,"owner.txt");if(!File.Exists(m))AtomicText(m,Tag);}
    static string Map(string src,string dir,Dictionary<string,string> cache,bool trophy,ref int bad){
        if(src==null)return null;string r;if(cache.TryGetValue(src,out r))return r;
        try{r=Asset(src,dir,trophy);}catch(ArgumentException){r=null;}catch(OutOfMemoryException){r=null;}catch(System.Runtime.InteropServices.ExternalException){r=null;}
        if(r==null)bad++;cache[src]=r;return r;
    }
    static int Generate(string root,string pack,int cat,Index ix,Action<string> progress,ref int bad){
        string folder=Path.Combine(root,Names[cat]),cfg=Path.Combine(folder,"config.xml"),dir=Path.Combine(folder,Data);
        bool has=cat==0?ix.Inside.Count+ix.Outside.Count+ix.Club.Count>0:cat==1?ix.City.Count+ix.CityByStadium.Count>0:ix.Trophy.Count>0;
        bool migrate=!has&&File.Exists(cfg)&&File.Exists(Path.Combine(dir,"current.sha256"))&&!File.Exists(Path.Combine(dir,"local-config.sha256"));
        if(!has&&!migrate&&(cat==2||File.Exists(cfg)))return 0;
        Directory.CreateDirectory(folder);Ensure(dir);var cache=new Dictionary<string,string>(C);int count=0;string tmp=Path.Combine(dir,Guid.NewGuid().ToString("N")+".tmp");var referenced=new HashSet<string>(C);
        try{
            using(var x=XmlWriter.Create(tmp,new XmlWriterSettings{Encoding=U,Indent=true,OmitXmlDeclaration=true})){
                x.WriteStartElement("record");foreach(string flag in new[]{"preload","amap"}){x.WriteStartElement("boolean");x.WriteAttributeString("id",flag);x.WriteAttributeString("value","false");x.WriteEndElement();}x.WriteStartElement("list");x.WriteAttributeString("id","maps");
                Action<string,string> row=(from,to)=>{x.WriteStartElement("record");x.WriteAttributeString("from",Path.GetFileName(from));x.WriteAttributeString("to",to);x.WriteEndElement();referenced.Add(from);};
                if(migrate){foreach(var e in Rows(cfg)){
                    if(!Regex.IsMatch(e[0],"^comeback27-assets/[0-9a-f]{64}$"))throw new InvalidDataException("Unexpected image in the previous mapping: "+cfg);
                    row(e[0],e[1]);
                }}
                else if(cat==2){foreach(var e in ix.Trophy.OrderBy(z=>z.Key,StringComparer.Ordinal)){if(ix.LegacyTrophy.Contains(e.Key))continue;string pic=Map(e.Value,dir,cache,true,ref bad);if(pic!=null){row(pic,"graphics/pictures/continent/"+e.Key+"/logo");count++;}}}
                else {
                    string ph=UserPackage.Placeholder(dir);int j=0;
                    foreach(string ln in UserPackage.TeamRows()){string[] ids=ln.Split(new[]{' ','\t'},StringSplitOptions.RemoveEmptyEntries);if(ids.Length!=4||!Numeric.IsMatch(ids[0]))throw new InvalidDataException("Invalid club mapping data.");
                        string src=cat==0?Source(ix.Inside,ids[1])??Source(ix.Outside,ids[1])??Source(ix.Club,ids[2])??Source(ix.Club,ids[0])
                            :Source(ix.City,ids[2])??Source(ix.City,ids[0])??Source(ix.CityByStadium,ids[1]);
                        string pic=Map(src,dir,cache,false,ref bad);if(pic!=null)count++;row(pic??ph,"graphics/pictures/team/"+ids[0]+"/kits/"+(cat==0?"fmetstadium":"fmetcity"));
                        if(++j%10000==0)progress((cat==0?"Stadiums: ":"Cities: ")+j.ToString("N0")+" club records checked...");
                    }
                }
                x.WriteEndElement();x.WriteEndElement();
            }
            string prev=Path.Combine(dir,"previous.bin"),abs=Path.Combine(dir,"previous.absent");
            if(!File.Exists(prev)&&!File.Exists(abs)){if(File.Exists(cfg))File.Copy(cfg,prev);else AtomicText(abs,Tag);}
            // FM27 enumerates local image names beside config.xml. Subfolder references are not indexed.
            string live=Path.Combine(dir,"config.xml");
            if(!File.Exists(live)||H(live)!=H(tmp))Put(tmp,live);
            AtomicText(Path.Combine(dir,"local-config.sha256"),H(live));
            const string marker="<record><!-- Comeback Skin: picture mappings are in comeback27-assets/config.xml. --><list id=\"maps\" /></record>";
            if(!File.Exists(cfg)||File.ReadAllText(cfg)!=marker)AtomicText(cfg,marker);
            AtomicText(Path.Combine(dir,"current.sha256"),H(cfg));
            foreach(string f in Directory.GetFiles(dir))if(Regex.IsMatch(Path.GetFileName(f),@"^[a-f0-9]{64}\.(jpg|png)$")&&!referenced.Contains(Data+"/"+Path.GetFileNameWithoutExtension(f)))File.Delete(f);
        }finally{if(File.Exists(tmp))File.Delete(tmp);}
        return count;
    }
    internal static string Apply(string pack,string graphics,bool restore,Action<string> progress){
        if(string.IsNullOrWhiteSpace(graphics)||!Directory.Exists(graphics))throw new IOException("Select your FM27 graphics folder. Extract any picture packs there first.");
        string root=Path.GetFullPath(graphics);Plain(root);if(Directory.GetParent(root)==null)throw new IOException("Select your FM27 graphics folder, not a drive.");
        if(restore){for(int i=0;i<Names.Length;i++){string folder=Path.Combine(root,Names[i]);if(File.Exists(Path.Combine(folder,Data,"owner.txt")))CheckState(folder,i);}
            int restored=0;for(int i=0;i<Names.Length;i++){
            string folder=Path.Combine(root,Names[i]),a=Path.Combine(folder,Data),m=Path.Combine(a,"owner.txt");if(!File.Exists(m))continue;
            CheckState(folder,i);string cfg=Path.Combine(folder,"config.xml"),orig=Path.Combine(a,"previous.bin"),abs=Path.Combine(a,"previous.absent"),stamp=Path.Combine(a,"current.sha256");
            if(File.Exists(stamp)){if(File.Exists(orig)){string tmp=Path.Combine(a,Guid.NewGuid().ToString("N")+".tmp");try{File.Copy(orig,tmp);Put(tmp,cfg);}finally{File.Delete(tmp);}}else if(File.Exists(abs))File.Delete(cfg);else throw new IOException("Mapping backup is missing: "+folder);}
            foreach(string f in Directory.GetFiles(a)){string n=Path.GetFileName(f);if(Regex.IsMatch(n,@"^[a-f0-9]{64}\.(jpg|png)$")||new[]{"owner.txt","previous.bin","previous.absent","current.sha256","config.xml","local-config.sha256"}.Contains(n))File.Delete(f);}
            if(!Directory.EnumerateFileSystemEntries(a).Any())Directory.Delete(a);if(!Directory.EnumerateFileSystemEntries(folder).Any())Directory.Delete(folder);restored++;
        }return restored+" picture mapping sets restored.";}
        UserPackage.CheckPictures();
        for(int i=0;i<3;i++)CheckState(Path.Combine(root,Names[i]),i);
        progress("Reading picture-pack mappings...");var index=Scan(root,progress);int bad=0;int[] totals=new int[3];
        for(int i=0;i<3;i++){progress("Setting up "+Names[i]+"...");totals[i]=Generate(root,pack,i,index,progress,ref bad);}
        return String.Format("Mapped from the available packs: {0:N0} club stadiums, {1:N0} club cities and {2:N0} trophies. {3:N0} legacy trophy mappings retained. Missing images: {4:N0}. Unreadable images: {5:N0}. Invalid XML configs: {6:N0}. Existing mappings were kept where no matching pack was found.",totals[0],totals[1],totals[2],index.LegacyTrophy.Count,index.Missing,bad,index.Invalid);
    }
}
