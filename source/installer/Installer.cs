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
    internal readonly string Path, Skin, Stock, Prior, Previous, R3, R4, R5, R6;
    internal Entry(string p,string s,string v,string o,string previous,string r3,string r4,string r5,string r6) {Path=p;Skin=s;Stock=v;Prior=o;Previous=previous;R3=r3;R4=r4;R5=r5;R6=r6;}
}
internal static class Installer {
    internal const string GameHash="0f9e23144b3f79d28641a21090781c80960f9921e078ecc466850778a00c4547";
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
    internal static int Apply(string package,string target,bool install,Action<string> report) {
        string game=Path.GetFullPath(target),exe=Path.Combine(game,"fm.exe");

        CheckPath(exe);Closed(exe);
        if(Hash(exe)!=GameHash) throw new IOException("The game executable does not match the supported Windows Steam build. No files were changed.");
        var parent=Directory.GetParent(game);
        if(parent!=null && parent.Parent!=null && parent.Name.Equals("common",StringComparison.OrdinalIgnoreCase)){
            string acf=Path.Combine(parent.Parent.FullName,"appmanifest_4530370.acf");
            if(File.Exists(acf)){
                var m=Regex.Match(File.ReadAllText(acf),"\"buildid\"\\s+\"([0-9]+)\"",RegexOptions.IgnoreCase);
                if(m.Success && m.Groups[1].Value!="27154886") throw new IOException("Steam reports a different game build. No files were changed.");
            }
        }
        var entries=Catalog.Files;var before=new string[entries.Length];var changes=new List<int>();
        for(int i=0;i<entries.Length;i++){
            var e=entries[i];string dst=Path.Combine(game,e.Path),want=install?e.Skin:e.Stock;
            report("Checking "+Path.GetFileName(e.Path));CheckPath(dst);

            before[i]=Hash(dst);
            if(before[i]!=want){
                if(before[i]!=e.Stock && before[i]!=e.Skin && before[i]!=e.Prior && before[i]!=e.Previous && before[i]!=e.R3 && before[i]!=e.R4 && before[i]!=e.R5 && before[i]!=e.R6)
                    throw new IOException("This game file belongs to another build or mod. Back up that mod and restore its original files first.\n"+e.Path);
                changes.Add(i);
            }
        }
        if(changes.Count==0)return 0;
        // Update the catalog only after the bundles. These scratch files never enter saves or Documents.
        changes.Sort(delegate(int x,int y){bool a=entries[x].Path.EndsWith(".bundle"),b=entries[y].Path.EndsWith(".bundle");return a==b?x.CompareTo(y):(a?-1:1);});
        string work=Path.Combine(game,".fm27-comeback-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(work);var applied=new List<int>();bool preserve=false;
        try {
            foreach(int i in changes){
                var e=entries[i];string staged=Path.Combine(work,i+".new");
                UserPackage.Stage(i,install,Path.Combine(game,e.Path),staged);
                if(Hash(staged)!=(install?e.Skin:e.Stock))throw new IOException("A staged file failed its integrity check.");
            }
            Closed(exe);
            foreach(int i in changes){
                var e=entries[i];string dst=Path.Combine(game,e.Path);report("Writing "+Path.GetFileName(dst));
                if(Hash(dst)!=before[i])throw new IOException("Another program changed a game file during setup. Setup stopped.");
                File.Replace(Path.Combine(work,i+".new"),dst,Path.Combine(work,i+".old"),true);
                applied.Add(i);
                if(Hash(dst)!=(install?e.Skin:e.Stock))throw new IOException("A file failed its integrity check after installation.");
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
