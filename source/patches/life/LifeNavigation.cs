using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Reflection.Emit;
using System.Linq;
using BepInEx.Logging;
using HarmonyLib;
using UnityEngine.UIElements;
using static System.Reflection.Emit.OpCodes;
using VE=UnityEngine.UIElements.VisualElement;
using CI=HarmonyLib.CodeInstruction;

namespace Comeback.FMLife {
 // FMLife-only UI lookups and sidebar scheduling from FM27 Smooth UI 1.2.
 // The standalone plugin has precedence. Do not touch its Harmony owner.
 internal static class LifeNavigation {
    const string id="comeback.fm27.life.navigation";
    internal const string Standalone="local.fm27.smoothui";
    static ManualLogSource log;
    static Harmony patches;
    static long Now()=>Stopwatch.GetTimestamp();
    static void Warn(string text){log?.LogWarning(text);}
    static MethodInfo M(Type type,string name)=>type.GetMethods(BindingFlags.DeclaredOnly|BindingFlags.Static|BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public).Single(x=>x.Name==name);
    static MethodInfo Own(string name)=>M(typeof(LifeNavigation),name);
    static void Hook(Type t,string key,string pre=null,string post=null,string rewrite=null){
        var target=M(t,key);
        HarmonyMethod Part(string name)=>name==null?null:new HarmonyMethod(Own(name));
        patches.Patch(target,prefix:Part(pre),postfix:Part(post),transpiler:Part(rewrite));
    }
    internal static void Start(Type nav,ManualLogSource logger){
        log=logger;
        try{
            if(patches!=null || nav.Module.ModuleVersionId!=new Guid("9a6de4cb-906e-4f55-b38f-185c2c698959"))return;
            if(AppDomain.CurrentDomain.GetAssemblies().Any(a=>string.Equals(a.GetName().Name,"FM27SmoothUI",StringComparison.OrdinalIgnoreCase)) ||
               Harmony.HasAnyPatches(Standalone)){
                log?.LogInfo("Using existing FM27 Smooth UI for FMLife navigation.");
                return;
            }
            var sb=nav.Assembly.GetType("FM27PersonalLife.SkinSidebar",true);
            var st=nav.Assembly.GetType("FM27PersonalLife.SkinTabs",true);
            patches=new Harmony(id);
            sideScan=M(sb,"Scan");
            Hook(nav,"FindNamed","Named");
            Hook(st,"Find","Tabs");
            Hook(nav,"Labels",rewrite:"LabelWalk");
            Hook(sb,"Identify","BeforeIdentify","AfterIdentify");
            Hook(sb,"Frame",post:"ResumeSidebar");
            Hook(sb,"Scan","StartSidebar","EndSidebar","Sidebar");
            log?.LogInfo("FMLife navigation optimisation enabled.");
        }catch(Exception e){
            Stop();
            Warn("FMLife kept its original navigation: "+e.GetBaseException().Message);
        }
    }
    internal static void Stop(){
        patches?.UnpatchSelf();
        patches=null;
        sideScan=null;
        ClearSide();
        moved=identifying=disableSlices=noQuery=brokenNames=brokenTabs=false;
    }
    internal static void OnPin(){if(patches!=null)ClearSide();}

    static int WhereOp(List<CI> a,Func<CI,bool> f){int i=a.FindIndex(x=>f(x));if(i<0)throw new InvalidDataException("unexpected method layout");return i;}
    static bool Calls(CI x,string n)=>x.operand is MethodInfo m && m.Name==n;
    static CI C(string n)=>new CI(Call,Own(n));
    static void Require(bool b,string s){if(!b)throw new InvalidDataException(s);}
    static void AtLabel(List<CI> a,int at,params CI[] code){
        code[0].labels.AddRange(a[at].labels);a[at].labels.Clear();a.InsertRange(at,code);
    }
    static HashSet<IntPtr> branch;
    static uint branchVersion;
    static bool noQuery;
    static void SelectBranches(VE root,bool heffem,string anchor,string list){
        branch=null;
        if(root==null||identifying||noQuery||disableSlices)return;
        string name=heffem?"HeffemNavigationManager":!string.IsNullOrEmpty(anchor)?anchor:list;
        if(string.IsNullOrEmpty(name))return;
        try{
            var panel=root.elementPanel;
            if(panel==null)return;
            uint version=panel.hierarchyVersion;
            var matches=UQueryExtensions.Query(root,name,(string)null).ToList();
            if(matches==null)return;
            var keep=new HashSet<IntPtr>();
            keep.Add(root.Pointer);
            for(int i=0,n=matches.Count;i<n;i++){
                var p=matches[i];
                if(p==null||p.name!=name)return;
                while(p!=null&&keep.Add(p.Pointer))p=p.hierarchy.parent;
                if(p==null)return;
            }
            if(panel.hierarchyVersion!=version)return;
            branch=keep;branchVersion=version;
        }catch(Exception){noQuery=true;branch=null;}
    }
    static void Filter(Stack<(VE,int)> rest){
        if(branch==null)return;
        try{
            // Keep original depth, order and side effects for every possible match.
            while(rest.Count!=0){
                var e=rest.Peek().Item1;
                if(e!=null&&branch.Contains(e.Pointer))break;
                rest.Pop();
            }
        }catch(Exception){branch=null;}
    }

    // Let UI Toolkit traverse the native hierarchy once. FMLife still performs its
    // original visibility, text, ordering, rightmost-tab and placement checks.
    static bool Ignored(string name)=> name!=null &&
        (name=="fm27-personal-life-navigation"||name.Contains("ColourSpaceConverter",StringComparison.OrdinalIgnoreCase)||
        name.Contains("ColorSpaceConverter",StringComparison.OrdinalIgnoreCase));
    static bool brokenNames,brokenTabs;
    static bool Named(VE __0,string __1,ref VE __result){
        if(__0==null||brokenNames||(__1!="MenuTitle"&&__1!="PortalButton"))return true;
        try{
            if(__0.name==__1){__result=__0;return false;}
            if(Ignored(__0.name))return true;
            var hit=UQueryExtensions.Q(__0,__1,(string)null);
            if(hit!=null){
                if(hit.name!=__1)return true;
                var p=hit.parent;
                while(p!=null&&p.Pointer!=__0.Pointer){
                    if(Ignored(p.name))return true;
                    p=p.parent;
                }
                if(p==null)return true;
            }
            __result=hit;return false;
        }catch(Exception ex){
            brokenNames=true;Warn("Original title lookup restored: "+ex.Message);return true;
        }
    }
    static bool Tabs(VE __0,string __1,ref IEnumerable<VE> __result){
        if(__1!="SecondaryNavigationTabs"||__0==null||brokenTabs)return true;
        try{
            var list=UQueryExtensions.Query(__0,__1,(string)null).ToList();
            if(list==null)return true;
            int n=list.Count;var result=new List<VE>(n+1);
            if(__0.name==__1)result.Add(__0);
            for(int i=0;i<n;i++){
                var ve=list[i];
                if(ve==null||ve.name!=__1)return true;
                if(ve.Pointer!=__0.Pointer)result.Add(ve);
            }
            __result=result;return false;
        }catch(Exception ex){
            brokenTabs=true;Warn("Original tabs lookup restored: "+ex.Message);return true;
        }
    }
    // Reuse getters only within one node visit. No UI text, geometry or visibility
    // survives a callback or a frame boundary.
    static void SameNode(List<CI> a,ILGenerator gen,string getter){
        var calls=Enumerable.Range(0,a.Count).Where(k=>Calls(a[k],getter)).ToArray();
        Require(calls.Length==2,"unexpected repeated getter "+getter);
        int first=calls[0],last=calls[1];
        var m=(MethodInfo)a[first].operand;
        Require(!m.IsStatic && m.GetParameters().Length==0 && m.Equals(a[last].operand),"getter shape "+getter);
        var tmp=gen.DeclareLocal(m.ReturnType);
        a[last].opcode=Pop;a[last].operand=null;
        a.Insert(last+1,new CI(Ldloc,tmp));
        a.InsertRange(first+1,new[]{new CI(Dup),new CI(Stloc,tmp)});
    }
    static IEnumerable<CI> LabelWalk(IEnumerable<CI> instructions,ILGenerator generator){
        var a=instructions.ToList();
        SameNode(a,generator,"get_name");
        SameNode(a,generator,"get_worldBound");
        SameNode(a,generator,"get_hierarchy");
        return a;
    }
    static MethodInfo sideScan;
    static object sideOwner;
    static VE sideRoot;
    static Stack<(VE,int)> remaining;
    static int count;
    static long sideStart;
    static bool moved,disableSlices,identifying;
    // Identify consumes menus.Count immediately, so it must complete synchronously.
    static void BeforeIdentify(){ClearSide();identifying=true;}
    static void AfterIdentify(){identifying=false;}
    static void ClearSide(){
        remaining=null;branch=null;sideOwner=null;sideRoot=null;count=0;
    }
    static bool StartSidebar(object __instance,VE __0,bool ___heffem,string ___anchorName,string ___listName,out long __state){
        __state=Now();
        moved=true;
        if(!ReferenceEquals(__instance,sideOwner)||__0==null||sideRoot==null||sideRoot.Pointer!=__0.Pointer)ClearSide();
        sideRoot=__0;sideOwner=__instance;sideStart=__state;
        if(remaining==null)SelectBranches(__0,___heffem,___anchorName,___listName);
        else if(branch!=null)try{if(__0.elementPanel.hierarchyVersion!=branchVersion)branch=null;}catch{branch=null;}
        return true;
    }
    static void EndSidebar(long __state){
        if(__state==0)return;


        if(remaining==null){ClearSide();}
    }
    static void TakeSide(ref Stack<(VE,int)> stack,ref int visited){
        if(remaining==null)return;
        stack=remaining;visited=count;remaining=null;
    }
    static bool SidePause(Stack<(VE,int)> stack,int visited){
        // Yield background scans after one millisecond.
        Filter(stack);
        if(identifying||visited<=count||stack.Count==0||disableSlices||Now()-sideStart<Stopwatch.Frequency/1000)return false;
        remaining=stack;count=visited;return true;
    }
    static void ResumeSidebar(object __instance,VE __0){
        if(moved){moved=false;return;}
        if(remaining==null || !ReferenceEquals(sideOwner,__instance))return;
        try{
            if(__0==null||sideRoot==null||sideRoot.Pointer!=__0.Pointer||__0.panel==null){ClearSide();return;}
            // A branch can have been removed while waiting for the next frame.
            while(remaining.Count!=0){
                var v=remaining.Peek().Item1;
                if(v!=null && v.panel!=null && v.elementPanel.Pointer==__0.elementPanel.Pointer)break;
                remaining.Pop();
            }
            if(remaining.Count==0){ClearSide();return;}
            sideScan.Invoke(__instance,new object[]{__0});
        }catch(Exception ex){
            ClearSide();disableSlices=true;Warn("Sidebar returned to synchronous scan: "+ex.GetBaseException().Message);
        }finally{moved=false;}
    }
    static IEnumerable<CI> Sidebar(IEnumerable<CI> instructions,ILGenerator generator, MethodBase original){
        var a=instructions.ToList();
        SameNode(a,generator,"get_hierarchy");
        var vars=original.GetMethodBody().LocalVariables;
        Require(vars[0].LocalType==typeof(Stack<(VE,int)>)&&vars[1].LocalType==typeof(int),"sidebar locals");
        int start=WhereOp(a,x=>x.opcode==Br||x.opcode==Br_S);
        int next=WhereOp(a,x=>Calls(x,"get_Count")&&x.operand is MethodInfo m&&m.DeclaringType==vars[0].LocalType)-1;
        Require(a[next].opcode==Ldloc_0&&a[next].labels.Contains((System.Reflection.Emit.Label)a[start].operand),"sidebar loop");
        var proceed=generator.DefineLabel();
        AtLabel(a,next,new CI(Ldloc_0),new CI(Ldloc_1),C("SidePause"),new CI(Brfalse,proceed),new CI(Ret));
        a[next+5].labels.Add(proceed);
        a.InsertRange(start,new[]{new CI(Ldloca_S,(byte)0),new CI(Ldloca_S,(byte)1),C("TakeSide")});
        return a;
    }
 }
}
