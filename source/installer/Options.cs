using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

// Optional dependencies stay separate from the skin's 14-file catalog.
// The user-selected Megapack is imported only after explicit selection in SetupUI.
internal static class Options {
    internal const string Life=@"BepInEx\plugins\FMLifePanelBounds\FMLifePanelBounds.dll";
    internal const string LifeBackup=Life+".before-full-width";
    internal const string LifeBase=@"BepInEx\plugins\FM27PersonalLife\FM27PersonalLife.dll";
    internal const string LifeBaseHash="9b4cc84bdc33ce7c91097d144d7ede07f74d630d0b4f14ada4d5ceddf01e14a1";
    internal const string LegacyHash="6e2a4abe50ed70b2209c76aeeeff07903d7dc7ccd27955f1b9d1e39dbbe5bdea";
    internal const string LifeHash="8941f375531417e4574a8022ccc526ea03c9aae5a3e137b118c5b2d1e7344e46";
    internal const string Prior8LifeHash="3f1b34810363871cc5860bb67ece992777e5900028c8d23d61b420ec3e0f1b3d";
    internal const string Prior7LifeHash="cfdfc69bce9be32dbc35eee3fc7d4780d853e2355ba4897809d15b86e7b2783a";
    internal const string Prior5LifeHash="fa76f475fc10ffad424acee5f43be4e4937e2ba6f06a87e7318de69010d7e31e";
    internal const string Prior4Hash="83f35ac98247383d20dc7870be80a556faa655dc4c1715e6181595d274d74f28";
    internal const string Prior3Hash="0ad779c0e1ef8ca3aa13aff418ab1aaad14b111b74dca0e586af2b5c356cbab7";
    internal const string ScoreFile=@"BepInEx\plugins\ComebackScoreText\ComebackScoreText.dll";
    internal const string ScoreHash="4fbeeebf97668a23666a1cfbf857298fc0cb5d05bc84a8403e2304b713ee33d5";
    internal const string Prior6ScoreHash="db03df40be9cb2ae05dab2197c1510b1bbe723ea833eb7a17edb1a9754fde327";
    internal const string Prior5ScoreHash="25d3af2a98a101939d7b22b33e89a965b7d00d541daf1cecc299a897a2750fd0";
    internal const string OldScoreHash="34ce2ece6b648882cbe22c4bd5c56db259faab361bad4ffd033ba363b81a4c87";
    internal const string PreviousHash="c42b7c3c52dd75f72de862ad6b6c75af20ec36daa14b2be959691ed06d41ba8b";
    const string Plugins=@"BepInEx\plugins";
    const string Score="FMScoreboards.dll", Broadcast="FMBroadcast.dll", Assets="BroadcastAssets";

    internal static bool KnownLife(string hash) {
        return hash==LifeHash || hash==Prior8LifeHash || hash==Prior7LifeHash || hash==Prior5LifeHash || hash==PreviousHash || hash==Prior3Hash || hash==Prior4Hash;
    }
    internal static bool FullWidth(string game) {
        string path=Path.Combine(game,Life);
        if(!File.Exists(path))return false;
        string hash=Installer.Hash(path);
        return KnownLife(hash);
    }

    internal static bool HasPack(string game) {
        string p=Path.Combine(game,Plugins);
        return File.Exists(Path.Combine(p,Score)) && File.Exists(Path.Combine(p,Broadcast))
            && Directory.Exists(Path.Combine(p,Assets));
    }

    // Do not walk through links to other games or plugin libraries.
    static void RejectDuplicate(string dir,string file,string expected) {
        if(!Directory.Exists(dir))return;
        var pending=new Stack<DirectoryInfo>();
        pending.Push(new DirectoryInfo(dir));
        while(pending.Count!=0) {
            var folder=pending.Pop();
            if((folder.Attributes & FileAttributes.ReparsePoint)!=0)continue;
            foreach(var match in folder.GetFiles(file))
                if(!match.FullName.Equals(expected,StringComparison.OrdinalIgnoreCase))
                    throw new IOException("Another copy of "+file+" was found. Keep only one plugin copy.\n"+match.FullName);
            foreach(var child in folder.GetDirectories())pending.Push(child);
        }
    }

    static void BepInEx(string game) {
        if(!File.Exists(Path.Combine(game,@"BepInEx\core\BepInEx.Unity.IL2CPP.dll")) ||
           !File.Exists(Path.Combine(game,@"BepInEx\core\0Harmony.dll")))
            throw new IOException("This patch needs BepInEx 6 for IL2CPP. Install it or clear the plugin option.");
    }

    internal static void PlanLife(string game,bool enabled,List<Change> list) {
        string file=Path.Combine(game,Life), old=Path.Combine(game,LifeBackup);
        if(!enabled && !File.Exists(file) && !File.Exists(old))return;
        string current=Installer.Current(file), saved=Installer.Current(old);
        if(!enabled && !KnownLife(current) && saved==null)return;
        if((current!=null && !KnownLife(current) && current!=LegacyHash) ||
           (saved!=null && saved!=LegacyHash))
            throw new IOException("Unrecognized FMLife patch or backup. No files changed.\n"+file);
        if(enabled) {
            BepInEx(game);
            string original=Path.Combine(game,LifeBase);
            if(Installer.Current(original)!=LifeBaseHash)
                throw new IOException("Full width needs the tested FMLife 0.9.0 build in BepInEx\\plugins\\FM27PersonalLife. Install it or clear FMLife full width.");
            RejectDuplicate(Path.Combine(game,Plugins),Path.GetFileName(Life),file);
            if(current==LegacyHash && saved==null)
                list.Add(Change.Copy(old,null,LegacyHash,file));
            if(current!=LifeHash)list.Add(new Change(file,current,LifeHash,
                stage=>File.WriteAllBytes(stage,UserPackage.Open("fullWidth"))));
        } else {
            // Restore the original zero-width fix only if it was on this machine.
            if(saved==LegacyHash) {
                if(current!=LegacyHash)list.Add(Change.Copy(file,current,saved,old));
                list.Add(new Change(old,saved,null,null));
            } else if(KnownLife(current))list.Add(new Change(file,current,null,null));
        }
    }

    static bool KnownScore(string hash) {
        return hash==ScoreHash || hash==Prior6ScoreHash || hash==Prior5ScoreHash || hash==OldScoreHash;
    }

    internal static void PlanScore(string game,bool enabled,List<Change> list) {
        string file=Path.Combine(game,ScoreFile);
        if(!enabled && !File.Exists(file))return;
        string current=Installer.Current(file);
        if(!enabled) {
            if(KnownScore(current))list.Add(new Change(file,current,null,null));
            return;
        }
        BepInEx(game);
        RejectDuplicate(Path.Combine(game,Plugins),Path.GetFileName(ScoreFile),file);
        if(current==ScoreHash)return;
        if(current!=null && !KnownScore(current))throw new IOException("Unrecognized scoreboard font patch. No files changed.\n"+file);
        list.Add(new Change(file,current,ScoreHash,
            stage=>File.WriteAllBytes(stage,UserPackage.Open("scoreText"))));
    }

    internal static void PlanImport(string game,string source,List<Change> list) {
        if(string.IsNullOrEmpty(source))return;
        BepInEx(game);
        source=Path.GetFullPath(source);
        string plugins=Path.Combine(game,Plugins);
        foreach(string dll in new[]{Score,Broadcast})
            RejectDuplicate(plugins,dll,Path.Combine(plugins,dll));
        var names=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        using(var reader=new StringReader(Encoding.UTF8.GetString(UserPackage.Open("boardFiles")))){
            string row;
            while((row=reader.ReadLine())!=null) {
                if(row.Length<66 || row[64]!='\t')throw new InvalidDataException("Bad import index.");
                string rel=row.Substring(65),hash=row.Substring(0,64);
                if(!names.Add(rel) || rel.Contains("..") || rel.Contains(":") || rel.Contains("\\") ||
                   !(rel.StartsWith(Assets+"/",StringComparison.Ordinal) || rel==Score || rel==Broadcast))
                    throw new InvalidDataException("Bad import entry.");
                string dest=Path.Combine(plugins,rel),input=Path.Combine(source,rel);
                if(Installer.Current(input)!=hash)
                    throw new IOException("Select the matching original FMScoreboard Megapack folder. Missing or changed file:\n"+rel);
                string before=Installer.Current(dest);
                if(before==hash)continue;
                if(before!=null)throw new IOException("Import would replace an existing plugin file. Back it up first.\n"+dest);
                list.Add(Change.Copy(dest,null,hash,input));
            }
        }
        if(names.Count!=1025 || !names.Contains(Score) || !names.Contains(Broadcast))
            throw new InvalidDataException("Incomplete import inventory.");
    }
}

internal sealed class Change {
    internal readonly string Destination, Before, After;
    internal readonly Action<string> Stage;
    internal string Temp,Backup;
    internal Change(string destination,string before,string after,Action<string> stage) {
        Destination=destination; Before=before; After=after; Stage=stage;
    }
    internal static Change Copy(string dest,string before,string after,string source) {
        return new Change(dest,before,after,temp=>File.Copy(source,temp));
    }
}