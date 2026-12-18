using System;
using System.IO;
using System.Collections.Generic;
using System.Reflection;
using BepInEx;
using BepInEx.Logging;
using BepInEx.Unity.IL2CPP;
using HarmonyLib;
using UnityEngine;
using UnityEngine.UIElements;

[assembly: AssemblyVersion("1.3.0.0")]
[assembly: AssemblyInformationalVersion("1.3.0")]
[assembly: System.Runtime.Versioning.TargetFramework(".NETCoreApp,Version=v6.0")]

namespace Comeback.Scoreboard
{
    [BepInPlugin("comeback.fm27.scoretext", "Comeback Scoreboard English", "1.3.0")]
    [BepInDependency("fm.scoreboards","1.0.0")]
    public sealed class TeamText : BasePlugin
    {
        private Harmony patch;
        private static ManualLogSource logger;
        private static Font font;
        private static bool warned, reported, panelReported, missing;
        private static readonly Dictionary<char,Font> fonts=new Dictionary<char,Font>();
        private static Type scoreType;
        private static ClubNames names;
        private static bool reportedName;
        public override void Load()
        {
            logger=Log;
            foreach (var assembly in AppDomain.CurrentDomain.GetAssemblies())
                if (assembly.GetName().Name=="FMScoreboards")
                    scoreType=assembly.GetType("FMScoreboards");
            if(scoreType==null) { Log.LogWarning("Scoreboard plugin was not found."); return; }
            var board=scoreType.Assembly.GetType("DefaultScoreboard");
            var column=AccessTools.Method(scoreType,"RosterColumn",new[]{typeof(VisualElement),typeof(string),typeof(float),typeof(float),typeof(bool)});
            var update=board==null?null:AccessTools.Method(board,"UpdateTexts",new[]{typeof(VisualElement),scoreType});
            if(column==null || column.ReturnType!=typeof(Label) || update==null)
            {
                Log.LogWarning("Unrecognized scoreboard API. No changes applied.");
                return;
            }
            patch=new Harmony("comeback.fm27.scoretext");
            try
            {
                patch.Patch(column,postfix:Hook(nameof(Roster)));
                patch.Patch(update,postfix:Hook(nameof(OnBoard)));
                Log.LogInfo("Fallback font ready for unmapped and custom names.");
            }
            catch(Exception e) {patch.UnpatchSelf();Warn(e);}
            try
            {
                var shortNames=scoreType.Assembly.GetType("TeamShortNamesByCompetition",true);
                var get=AccessTools.Method(shortNames,"Get",new[]{typeof(string),typeof(int),typeof(uint),typeof(string)});
                var editor=AccessTools.Method(scoreType,"GetRosterEditorTeams",Type.EmptyTypes);
                if(get==null || !get.IsStatic || get.ReturnType!=typeof(string) ||
                   editor==null || editor.ReturnType!=typeof(List<KeyValuePair<uint,string>>))
                    throw new MissingMethodException("Unsupported FMScoreboards name API.");
                using(var data=typeof(ClubNames).Assembly.GetManifestResourceStream("clubs.gz"))
                    names=new ClubNames(data);
                // FMScoreboards has already resolved custom user names. Its own
                // competition files still take precedence over this fallback.
                patch.Patch(get,prefix:Hook(nameof(EnglishFallback)));
                patch.Patch(editor,postfix:Hook(nameof(RosterView)));
                Log.LogInfo("English names ready: "+names.Count+" club IDs, "+names.AliasCount+" unambiguous aliases.");
            }
            catch(Exception e) { Log.LogWarning("English names unavailable: "+e.Message); }
        }
        private static void EnglishFallback(uint __2,ref string __3)
        {
            try
            {
                var value=names.ScoreName(__2,__3);
                if(value==__3)return;
                __3=value;
                if(!reportedName){reportedName=true;logger.LogInfo("Mapped native team name before abbreviation.");}
            }
            catch(Exception e){ Warn(e); }
        }
        private static void RosterView(ref List<KeyValuePair<uint,string>> __result)
        {
            try { __result=names.RosterRows(__result); }
            catch(Exception e){ Warn(e); }
        }
        private static HarmonyMethod Hook(string name) =>
            new HarmonyMethod(typeof(TeamText).GetMethod(name,BindingFlags.NonPublic|BindingFlags.Static));
        public override bool Unload() { patch?.UnpatchSelf(); return true; }
        private static void Warn(Exception e)
        {
            if(warned)return;
            warned=true;
            logger.LogWarning("Scoreboard label skipped: "+e);
        }
        private static bool Cjk(string value)
        {
            if(string.IsNullOrEmpty(value))return false;
            foreach(char ch in value)
                if((ch>='\u3400' && ch<='\u9fff') || (ch>='\uf900' && ch<='\ufaff') ||
                   (ch>='\u3040' && ch<='\u30ff') || (ch>='\uac00' && ch<='\ud7a3'))return true;
            return false;
        }
        private static bool Accept(Font candidate,string source,char sample)
        {
            if(candidate==null || !candidate.HasCharacter(sample))return false;
            fonts[sample]=candidate;
            font=candidate;
            font.hideFlags=HideFlags.HideAndDontSave;
            logger.LogInfo("Roster font ready: "+source);
            return true;
        }
        // Only request a fallback for scripts the original skin may lack.
        // Cache both successful and unsuccessful probes per script.
        private static char Script(string text)
        {
            char fallback='\0';
            foreach(char c in text)
            {
                if(c=='\n')break;
                if((c>='\u3400' && c<='\u9fff') || (c>='\uf900' && c<='\ufaff'))fallback='中';
                if(c>='\u3040' && c<='\u30ff')return 'カ';
                if(c>='\uac00' && c<='\ud7a3')return '한';
                if(c>='\u0400' && c<='\u052f')return 'Я';
                if(c>='\u0370' && c<='\u03ff')return 'Ω';
                if(c>='\u0600' && c<='\u06ff')return 'ع';
                if(c>='\u0e00' && c<='\u0e7f')return 'ก';
            }
            return fallback;
        }
        private static bool TryFont(string text)
        {
            char sample=Script(text);
            if(sample=='\0')return false;
            if(fonts.TryGetValue(sample,out font))return font!=null;
            fonts[sample]=null;
            string[] files;
            string[] families;
            switch(sample)
            {
                case 'カ':
                    files=new[]{"YuGothM.ttc","meiryo.ttc","msgothic.ttc"};
                    families=new[]{"Yu Gothic","Meiryo","Noto Sans JP"};break;
                case '한':
                    files=new[]{"malgun.ttf","gulim.ttc"};
                    families=new[]{"Malgun Gothic","Gulim","Noto Sans KR"};break;
                case '中':
                    files=new[]{"NotoSansSC-Medium.otf","msyh.ttc","simhei.ttf","simsun.ttc","YuGothM.ttc","meiryo.ttc","msjh.ttc"};
                    families=new[]{"Microsoft YaHei","Noto Sans SC","SimHei","SimSun","Yu Gothic","Microsoft JhengHei"};break;
                default:
                    files=new[]{"segoeui.ttf","tahoma.ttf","arial.ttf"};
                    families=new[]{"Segoe UI","Tahoma","Arial"};break;
            }
            var folder=Environment.GetFolderPath(Environment.SpecialFolder.Fonts);
            foreach(string leaf in files)
            {
                string path=Path.Combine(folder,leaf);
                if(!File.Exists(path))continue;
                try { if(Accept(new Font(path),leaf,sample))return true; } catch(Exception) {}
            }
            foreach(string family in families)
                try { if(Accept(Font.CreateDynamicFontFromOSFont(family,18),family,sample))return true; } catch(Exception) {}
            logger.LogWarning("No compatible system font. Original labels kept.");
            return false;
        }
        private static void UseFont(Label label)
        {
            var style=label.style;
            style.unityFont=font;
            style.unityFontDefinition=FontDefinition.FromFont(font);
            style.whiteSpace=WhiteSpace.NoWrap;
            // Changing an inline font already invalidates the label.
        }
        // F9 creates the Club label first in each 42-unit row. Put the English
        // name under it within the same width, outside the flex column flow.
        // The separate Current label stays owned by FMScoreboards so live and
        // custom abbreviations use exactly the same path as the match overlay.
        private static void Roster(VisualElement __0,float __2,bool __4,Label __result)
        {
            try
            {
                if(__result==null || __4)return;
                string text=__result.text;
                if(string.IsNullOrEmpty(text))return;
                try { if(TryFont(text))UseFont(__result); }
                catch(Exception e) { Warn(e); }
                int split=text.IndexOf('\n');
                if(split<=0 || split==text.Length-1 || __0==null || __0.childCount!=1)return;
                string local=text.Substring(0,split);
                string english=text.Substring(split+1);
                var detail=new Label(english);
                detail.enableRichText=false;
                detail.pickingMode=PickingMode.Ignore;
                var line=detail.style;
                line.position=Position.Absolute;
                line.left=0f;
                line.bottom=1f;
                line.width=__2;
                line.height=18f;
                line.fontSize=12f;
                line.color=new Color(0.74f,0.79f,0.87f,1f);
                line.unityTextAlign=TextAnchor.MiddleLeft;
                line.whiteSpace=WhiteSpace.NoWrap;
                line.overflow=Overflow.Hidden;
                line.textOverflow=TextOverflow.Ellipsis;
                __0.Add(detail);
                __result.enableRichText=false;
                __result.text=local;
                var primary=__result.style;
                primary.height=21f;
                primary.fontSize=14f;
                primary.unityTextAlign=TextAnchor.MiddleLeft;
                primary.marginBottom=17f;
                primary.overflow=Overflow.Hidden;
                primary.textOverflow=TextOverflow.Ellipsis;
                __0.tooltip=text;
                if(!panelReported) { logger.LogInfo("F9: native club names and English captions active."); panelReported=true; }
            } catch(Exception e) { Warn(e); }
        }
        private static bool ApplyTeam(VisualElement root,string key,bool home)
        {
            var label=UQueryExtensions.Q<Label>(root,key,null);
            if(label==null)return false;
            var text=label.text;
            if(string.IsNullOrWhiteSpace(text))
            {
                if(!missing){missing=true;logger.LogInfo("Team text was empty on an overlay update. Waiting for roster data.");}
                return false;
            }
            if(!TryFont(text))return false;
            var current=label.style;
            float desired=Math.Min(18f,86f/text.Length);
            if(current.unityFont.value==font && current.width.value.value==90f &&
                current.fontSize.value.value==desired)return true;
            UseFont(label);
            // The 483-unit default artwork has two pale 94-unit name fields.
            // Centre each label within the field, clear of the outer kit bars.
            var style=label.style;
            style.left=home?97f:261f;
            style.width=90f;
            style.top=0f;
            style.height=30f;
            style.paddingLeft=0f;
            style.paddingRight=0f;
            style.paddingTop=0f;
            style.paddingBottom=0f;
            style.marginLeft=0f;
            style.marginRight=0f;
            style.marginTop=0f;
            style.marginBottom=0f;
            style.unityTextAlign=TextAnchor.MiddleCenter;
            style.fontSize=desired;
            return true;
        }
        private static void OnBoard(VisualElement __0)
        {
            try
            {
                if(__0==null)return;
                bool home=ApplyTeam(__0,"HOME_TEAM",true);
                bool away=ApplyTeam(__0,"AWAY_TEAM",false);
                if(home && away && !reported)
                {
                    logger.LogInfo("Both team names styled on DefaultScoreboard.");
                    reported=true;
                }
            } catch(Exception e) { Warn(e); }
        }
    }
}