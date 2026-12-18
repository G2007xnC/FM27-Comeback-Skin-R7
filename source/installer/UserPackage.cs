using System;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Reflection;
using System.Text;
using System.Collections.Generic;
using System.Windows.Forms;
using System.Drawing;
using System.Runtime.Versioning;
[assembly:AssemblyFileVersion("7.6.2.0")]
[assembly:AssemblyInformationalVersion("R7.6.2")]
[assembly:TargetFramework(".NETFramework,Version=v4.8")]
internal static class UserPackage {
    internal static byte[] Open(string key){
        using(var s=typeof(UserPackage).Assembly.GetManifestResourceStream("payload."+key)){
            if(s==null)throw new InvalidDataException("Setup data is incomplete.");
            using(var gz=new GZipStream(s,CompressionMode.Decompress))
            using(var dest=new MemoryStream()){gz.CopyTo(dest);return dest.ToArray();}
        }
    }
    static int Variable(byte[] d,ref int p){
        long n=0;for(int shift=0;shift<32;shift+=7){
            if(p>=d.Length)break;int v=d[p++];n|=((long)v&127)<<shift;if((v&128)==0&&n<=int.MaxValue)return (int)n;
        }throw new InvalidDataException("Invalid package length.");
    }
    static byte[] ReadRecord(byte[] record,byte[] source,int target){
        if(record.Length<1)throw new InvalidDataException();int p=1;
        if(record[0]==0){
            if(record.Length-1!=target)throw new InvalidDataException();
            var outp=new byte[target];Buffer.BlockCopy(record,1,outp,0,target);return outp;
        }
        if(source==null)throw new InvalidDataException("A required base file is missing.");
        if(record[0]==2){
            if(record.Length-1!=Math.Max(source.Length,target))throw new InvalidDataException();
            var result=new byte[target];for(int j=0;j<target;j++)result[j]=(byte)(record[j+1]^(j<source.Length?source[j]:0));return result;
        }
        if(record[0]!=1||Variable(record,ref p)!=source.Length||Variable(record,ref p)!=target)throw new InvalidDataException("Invalid package data.");
        var output=new byte[target];int used=0;
        while(p<record.Length){
            int op=record[p++],offset=0,length=0;
            if((op&128)!=0){
                for(int j=0;j<4;j++)if((op&(1<<j))!=0)offset|=record[p++]<<(8*j);
                for(int j=0;j<3;j++)if((op&(16<<j))!=0)length|=record[p++]<<(8*j);
                if(length==0)length=65536;
                if(offset<0||length>source.Length-offset||length>target-used)throw new InvalidDataException();
                Buffer.BlockCopy(source,offset,output,used,length);
            }else{
                length=op;if(length==0||length>record.Length-p||length>target-used)throw new InvalidDataException();
                Buffer.BlockCopy(record,p,output,used,length);p+=length;
            }used+=length;
        }
        if(used!=target)throw new InvalidDataException();return output;
    }
    internal static void Stage(int i,bool install,bool showMap,string current,string output){
        int[] r=Plans.Rows[i];string key="g"+i+"_";int want=r[install?2:1];byte[] bytes;
        switch(r[0]){
        case 1:case 2:
            bool baseSkin=r[0]==2;bytes=ReadRecord(Open(key+"0"),null,r[baseSkin?2:1]);
            if(install!=baseSkin)bytes=ReadRecord(Open(key+"1"),bytes,want);break;
        case 3: bytes=ReadRecord(Open(key+(install?"1":"0")),null,want);break;
        case 4:case 5:
            bytes=ReadRecord(Open(key+(install||r[0]==5?"0":"1")),File.ReadAllBytes(current),want);break;
        default:throw new InvalidDataException();
        }
        // Apply the optional record to the verified standard version in memory.
        // Restoration always uses the stock path, regardless of the map option.
        if(install && !showMap && r[3]>0){
            if(Digest(bytes)!=Catalog.Files[i].Skin)throw new InvalidDataException("Invalid standard skin data.");
            bytes=ReadRecord(Open(key+"nomap"),bytes,r[3]);
        }
        File.WriteAllBytes(output,bytes);
    }
    static string Digest(byte[] b){using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
    internal static void CheckPictures(){
        foreach(var e in PhotoData.Files)if(Digest(Open(e[0]=="team_map.txt"?"team":"blank"))!=e[1])throw new InvalidDataException("Picture setup data failed verification.");
    }
    internal static IEnumerable<string> TeamRows(){
        using(var reader=new StringReader(Encoding.UTF8.GetString(Open("team")))){
            string line;while((line=reader.ReadLine())!=null)yield return line;
        }
    }
    internal static string Placeholder(string dir){
        byte[] data=Open("blank");string h=Digest(data),path=Path.Combine(dir,h+".png");
        if(!File.Exists(path)){string tmp=Path.Combine(dir,Guid.NewGuid().ToString("N")+".tmp");try{File.WriteAllBytes(tmp,data);File.Move(tmp,path);}finally{if(File.Exists(tmp))File.Delete(tmp);}}
        if(Installer.Hash(path)!=h)throw new InvalidDataException("The generated placeholder image has changed. "+path);
        return "comeback27-assets/"+h;
    }
    internal static void About(IWin32Window owner){
        using(var f=new Form()){f.Text="Credits and Font License";f.StartPosition=FormStartPosition.CenterParent;f.ClientSize=new Size(630,410);
            var box=new TextBox{Dock=DockStyle.Fill,Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Text="FM27 Comeback Skin 1.9.6 | 27.2.1 R7.6.2\r\nOriginal skin, mapping data and placeholders by FM Extra Time.\r\nExternal picture packs are supplied separately by the user.\r\n\r\n"+Encoding.UTF8.GetString(Open("license")).TrimStart('\uFEFF')};f.Controls.Add(box);f.ShowDialog(owner);}
    }
}
