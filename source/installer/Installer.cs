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
    internal static string Current(string file) {
        for(var d=new FileInfo(file).Directory;d!=null;d=d.Parent) {
            if(d.Exists && (d.Attributes&FileAttributes.ReparsePoint)!=0)
                throw new IOException("Choose a folder without links.\n"+d.FullName);
        }
        if(Directory.Exists(file))throw new IOException("A folder occupies the required file path.\n"+file);
        if(!File.Exists(file))return null;
        CheckPath(file);
        return Hash(file);
    }

    static void EnsureParent(string file,List<string> created) {
        var missing=new Stack<DirectoryInfo>();
        for(var d=new FileInfo(file).Directory;d!=null && !d.Exists;d=d.Parent)missing.Push(d);
        while(missing.Count!=0) {
            var d=missing.Pop();
            d.Create();created.Add(d.FullName);
        }
    }

    static string BoardHash(int i,bool map) {
        return BoardData.Hash(i,map) ?? Catalog.Files[i].Target(true,map);
    }

    internal static int Apply(string target,bool install,bool showMap,bool fullWidth,bool scoreboard,string import,Action<string> report) {
        string game=Path.GetFullPath(target),exe=Path.Combine(game,"fm.exe");
        if(!install) { fullWidth=false; scoreboard=false; }
        if(!scoreboard)import=null;
        CheckPath(exe);Closed(exe);
        string exeHash=Hash(exe), laterBuild=CheckBuild(game,exeHash);
        bool stock=true,withMap=true,noMap=true,boardMap=true,boardNoMap=true;
        var entries=Catalog.Files;var before=new string[entries.Length];var changes=new List<Change>();
        for(int i=0;i<entries.Length;i++){
            var e=entries[i];string dst=Path.Combine(game,e.Path);
            string custom=scoreboard ? BoardData.Hash(i,showMap) : null;
            string want=custom ?? e.Target(install,showMap);
            report("Checking "+Path.GetFileName(e.Path));CheckPath(dst);
            string found=before[i]=Hash(dst);
            stock &= found==e.Stock;
            withMap &= found==e.Skin;
            noMap &= found==e.NoMap;
            boardMap &= found==BoardHash(i,true);
            boardNoMap &= found==BoardHash(i,false);
            if(found==want)continue;
            bool standalone=e.Path.EndsWith("_matchvisualtreeassetpreload.bundle",StringComparison.Ordinal)
                            && found==BoardData.OriginalBundle;
            if(!e.Recognizes(found) && found!=BoardHash(i,true) && found!=BoardHash(i,false) && !standalone)
                throw new IOException("This game file belongs to another build or mod. Back up that mod and restore its original files first.\n"+e.Path);
            int index=i;
            changes.Add(new Change(dst,found,want,delegate(string output) {
                if(custom!=null)File.WriteAllBytes(output,UserPackage.Open("s"+index+(showMap?"board_map":"board_no_map")));
                else UserPackage.Stage(index,install,showMap,dst,output);
            }));
        }
        if(laterBuild!="" && !(stock || withMap || noMap || boardMap || boardNoMap))
            throw new IOException("Steam reports a different game build. No files were changed.");
        // Keep the established bundles-before-catalog order. Add plugin changes
        // first so their backups participate in the same reverse-order rollback.
        var skinChanges=new List<Change>(changes);
        changes.Clear();
        report("Checking optional patches...");
        Options.PlanLife(game,fullWidth,changes);
        Options.PlanImport(game,import,changes);
        Options.PlanScore(game,scoreboard,changes);
        foreach(var c in skinChanges)if(c.Destination.EndsWith(".bundle"))changes.Add(c);
        foreach(var c in skinChanges)if(!c.Destination.EndsWith(".bundle"))changes.Add(c);
        if(changes.Count==0)return 0;
        string work=Path.Combine(game,".fm27-comeback-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(work);
        var applied=new List<Change>();var created=new List<string>();bool preserve=false;
        try {
            for(int i=0;i<changes.Count;i++) {
                Change c=changes[i];
                c.Temp=Path.Combine(work,i+".new");c.Backup=Path.Combine(work,i+".old");
                if(c.Stage!=null) {
                    c.Stage(c.Temp);
                    if(Hash(c.Temp)!=c.After)throw new IOException("A staged file failed verification.\n"+c.Destination);
                }
            }
            Closed(exe);CheckPath(exe);
            if(Hash(exe)!=exeHash || CheckBuild(game,exeHash)!=laterBuild)
                throw new IOException("Game files changed while setup was preparing the update.");
            for(int i=0;i<entries.Length;i++){
                if(Current(Path.Combine(game,entries[i].Path))!=before[i])
                    throw new IOException("Game files changed while setup was preparing the update.");
            }
            if(fullWidth && Current(Path.Combine(game,Options.LifeBase))!=Options.LifeBaseHash)
                throw new IOException("FMLife changed while setup was preparing the update.");
            int n=0;
            foreach(Change c in changes) {
                string dst=c.Destination;
                if(!dst.Contains("BroadcastAssets") || n++%100==0)report("Writing "+Path.GetFileName(dst));
                if(Current(dst)!=c.Before)throw new IOException("Another program changed a file during setup.\n"+dst);
                if(c.Before==null) {
                    EnsureParent(dst,created);
                    File.Move(c.Temp,dst);
                } else if(c.After==null)File.Move(dst,c.Backup);
                else File.Replace(c.Temp,dst,c.Backup,true);
                applied.Add(c);
                if(Current(dst)!=c.After)throw new IOException("A file failed verification after installation.\n"+dst);
            }
        } catch(Exception orig) {
            string errors="";
            for(int j=applied.Count-1;j>=0;j--) {
                Change c=applied[j];
                try {
                    if(Current(c.Destination)!=c.After)throw new IOException("The staged file changed externally.");
                    if(c.Before==null)File.Delete(c.Destination);
                    else File.Copy(c.Backup,c.Destination,true);
                    if(Current(c.Destination)!=c.Before)throw new IOException("A restored backup failed verification.");
                } catch(Exception ex){errors+="\n"+c.Destination+" "+ex.Message;}
            }
            for(int j=created.Count-1;j>=0;j--) {
                try {Directory.Delete(created[j],false);} catch(IOException){} catch(UnauthorizedAccessException){}
            }
            if(errors!=""){preserve=true;throw new IOException("Rollback was incomplete. Your backups are in "+work+errors,orig);}
            throw new IOException("Setup stopped and reverted any writes.\n"+orig.Message,orig);
        } finally {
            if(!preserve)try {
                foreach(Change c in changes){
                    if(c.Temp!=null)File.Delete(c.Temp);
                    if(c.Backup!=null)File.Delete(c.Backup);
                }
                Directory.Delete(work);
            }catch(IOException){}catch(UnauthorizedAccessException){}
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
