using System;
using System.IO;
using System.Text;
using System.Security.Cryptography;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text.RegularExpressions;
using System.Windows.Forms;
using System.Drawing;
using Microsoft.Win32;

internal sealed class Entry {
    internal readonly string Path, Skin, NoMap, Stock;
    private readonly string[] earlier;

    internal Entry(string path, string skin, string noMap, string stock, params string[] previousHashes) {
        Path = path;
        Skin = skin;
        NoMap = noMap;
        Stock = stock;
        earlier = previousHashes;
    }

    internal string Target(bool install, bool showMap) {
        return install ? (showMap ? Skin : NoMap) : Stock;
    }

    internal bool Recognizes(string hash) {
        return hash == Stock || hash == Skin || hash == NoMap || Array.IndexOf(earlier, hash) >= 0;
    }
}
internal static class Installer {
    internal const string GameHash="d843c9ecf27056198a91bebc6037cc63e7eff6d0b3cca77dff23c81c93f2014f";
    internal static string Hash(string file) {
        using(var s=File.OpenRead(file)) using(var h=SHA256.Create())
            return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();
    }
    static void CheckPath(string file) {
        var p=new FileInfo(file);
        if(!p.Exists) throw new IOException("File missing. Check the game folder.\n"+file);
        if((p.Attributes & FileAttributes.ReparsePoint)!=0) throw new IOException("This file is a link. Select the actual file location.\n"+file);
        for(var d=p.Directory;d!=null;d=d.Parent)
            if((d.Attributes & FileAttributes.ReparsePoint)!=0) throw new IOException("This path contains a link. Select its actual location.\n"+d.FullName);
    }
    internal static void Closed(string exe) {
        foreach(var p in Process.GetProcessesByName("fm")) using(p) {
            string active;
            try {active=p.MainModule.FileName;}
            catch(InvalidOperationException){continue;}
            catch(System.ComponentModel.Win32Exception){throw new IOException("Close Football Manager and try again.");}
            if(string.Equals(Path.GetFullPath(active),exe,StringComparison.OrdinalIgnoreCase))
                throw new IOException("Save your game and exit FM27 before continuing.");
        }
    }
    static string SteamValue(string manifest,string key) {
        return Regex.Match(manifest,"\""+key+"\"\\s+\"([^\"]+)\"",RegexOptions.IgnoreCase).Groups[1].Value;
    }
    static string CheckBuild(string game,string exeHash) {
        bool known=exeHash==GameHash;
        var parent=Directory.GetParent(game);
        string manifest="";
        if(parent!=null && parent.Parent!=null && parent.Name.Equals("common",StringComparison.OrdinalIgnoreCase)){
            string acf=Path.Combine(parent.Parent.FullName,"appmanifest_4530370.acf");
            if(File.Exists(acf)) { CheckPath(acf); manifest=File.ReadAllText(acf); }
        }
        if(known && manifest=="")return "";
        string build=SteamValue(manifest,"buildid"),target=SteamValue(manifest,"TargetBuildID");
        int id;
        if(int.TryParse(build,out id) && SteamValue(manifest,"appid")=="4530370" &&
           SteamValue(manifest,"StateFlags")=="4" && (target=="" || target=="0" || target==build) &&
           SteamValue(manifest,"installdir").Equals(Path.GetFileName(game.TrimEnd('\\','/')),StringComparison.OrdinalIgnoreCase)){
            if(known && id==27314995)return "";
            if(id>27314995){
                string metadata=Path.Combine(game,@"fm_Data\globalgamemanagers");
                CheckPath(metadata);
                if(new FileInfo(metadata).Length<4194304 &&
                   Regex.IsMatch(Encoding.ASCII.GetString(File.ReadAllBytes(metadata)),@"\x0027\.\d+\.\d+\.\d+\x00"))
                    return build;
            }
        }
        if(!known)throw new IOException("The game executable does not match the supported Windows Steam build. No files were changed.");
        throw new IOException("Steam reports a different game build. No files were changed.");
    }
    internal static int Apply(string target,bool install,bool showMap,Action<string> report) {
        string game=Path.GetFullPath(target),exe=Path.Combine(game,"fm.exe");

        CheckPath(exe);Closed(exe);
        string exeHash=Hash(exe), laterBuild=CheckBuild(game,exeHash);
        bool stock=true,withMap=true,noMap=true;
        var entries=Catalog.Files;var before=new string[entries.Length];var changes=new List<int>();
        for(int i=0;i<entries.Length;i++){
            var e=entries[i];string dst=Path.Combine(game,e.Path),want=e.Target(install,showMap);
            report("Checking "+Path.GetFileName(e.Path));CheckPath(dst);

            before[i]=Hash(dst);
            stock &= before[i]==e.Stock;
            withMap &= before[i]==e.Skin;
            noMap &= before[i]==e.NoMap;
            if(before[i]!=want){
                if(!e.Recognizes(before[i]))
                    throw new IOException("This game file belongs to another build or mod. Back up that mod and restore its original files first.\n"+e.Path);
                changes.Add(i);
            }
        }
        if(laterBuild!="" && !(stock || withMap || noMap))
            throw new IOException("Steam reports a different game build. No files were changed.");
        if(changes.Count==0)return 0;
        // Update the catalog only after the bundles. These scratch files never enter saves or Documents.
        changes.Sort(delegate(int x,int y){bool a=entries[x].Path.EndsWith(".bundle"),b=entries[y].Path.EndsWith(".bundle");return a==b?x.CompareTo(y):(a?-1:1);});
        string work=Path.Combine(game,".fm27-comeback-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(work);var applied=new List<int>();bool preserve=false;
        try {
            foreach(int i in changes){
                var e=entries[i];string staged=Path.Combine(work,i+".new");
                UserPackage.Stage(i,install,showMap,Path.Combine(game,e.Path),staged);
                if(Hash(staged)!=(e.Target(install,showMap)))throw new IOException("A staged file failed its integrity check.");
            }
            Closed(exe);
            CheckPath(exe);
            if(Hash(exe)!=exeHash || CheckBuild(game,exeHash)!=laterBuild)
                throw new IOException("Game files changed while setup was preparing the update.");
            for(int i=0;i<entries.Length;i++){
                if(Hash(Path.Combine(game,entries[i].Path))!=before[i])
                    throw new IOException("Game files changed while setup was preparing the update.");
            }
            foreach(int i in changes){
                var e=entries[i];string dst=Path.Combine(game,e.Path);report("Writing "+Path.GetFileName(dst));
                if(Hash(dst)!=before[i])throw new IOException("Another program changed a game file during setup. Setup stopped.");
                File.Replace(Path.Combine(work,i+".new"),dst,Path.Combine(work,i+".old"),true);
                applied.Add(i);
                if(Hash(dst)!=(e.Target(install,showMap)))throw new IOException("A file failed its integrity check after installation.");
            }
        } catch(Exception orig) {
            string errors="";
            for(int j=applied.Count-1;j>=0;j--){int i=applied[j];
                try {string dst=Path.Combine(game,entries[i].Path);File.Copy(Path.Combine(work,i+".old"),dst,true);
                    if(Hash(dst)!=before[i])throw new IOException("A restored backup failed its integrity check.");}
                catch(Exception ex){errors+="\n"+entries[i].Path+" "+ex.Message;}
            }
            if(errors!=""){preserve=true;throw new IOException("Rollback was incomplete. Your backups are in "+work+errors,orig);}
            throw new IOException("Setup stopped and reverted any writes.\n"+orig.Message,orig);
        } finally {
            if(!preserve)try {foreach(int i in changes){File.Delete(Path.Combine(work,i+".new"));File.Delete(Path.Combine(work,i+".old"));}Directory.Delete(work);}catch(IOException){}catch(UnauthorizedAccessException){}
        }
        return changes.Count;
    }
    internal static string FindGame(){
        try {
            string steam=Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam","SteamPath","") as string;
            if(string.IsNullOrEmpty(steam))return "";var libs=new List<string>();libs.Add(steam);
            string vdf=Path.Combine(steam,@"steamapps\libraryfolders.vdf");
            if(File.Exists(vdf))foreach(Match m in Regex.Matches(File.ReadAllText(vdf),"\"path\"\\s+\"([^\"]+)\""))
                libs.Add(m.Groups[1].Value.Replace(@"\\",@"\"));
            foreach(string lib in libs){string game=Path.Combine(lib,@"steamapps\common\Football Manager 27");if(File.Exists(Path.Combine(game,"fm.exe")))return Path.GetFullPath(game);}
        }catch(IOException){}catch(UnauthorizedAccessException){}catch(System.Security.SecurityException){}
        return "";
    }
}
