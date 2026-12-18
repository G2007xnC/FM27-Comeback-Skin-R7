using System;
using System.Reflection;
using System.Collections.Generic;
using ILGenerator = System.Reflection.Emit.ILGenerator;
using OpCodes = System.Reflection.Emit.OpCodes;
using BepInEx;
using BepInEx.Logging;
using BepInEx.Unity.IL2CPP;
using FM27PersonalLife;
using HarmonyLib;
using SI.Bindable;
using UnityEngine.AddressableAssets;
using UObj = UnityEngine.Object;
using UnityEngine.UIElements;
using Tabs = GameWorldTabsAndBookmarksModule;

[assembly: AssemblyVersion("1.3.0.0")]
[assembly: AssemblyInformationalVersion("1.3.0")]
[assembly: System.Runtime.Versioning.TargetFramework(".NETCoreApp,Version=v6.0")]

namespace Comeback.FMLife
{
    [BepInPlugin("comeback.fm27.life.panelbounds", "FMLife Full Width and Bookmark", "1.3.0")]
    [BepInDependency("com.viktor.fm27.personallife", "0.9.0")]
    [BepInDependency(LifeNavigation.Standalone, BepInDependency.DependencyFlags.SoftDependency)]
    public sealed class PanelBounds : BasePlugin
    {
        private Harmony patches;
        private static Harmony clicks;
        private static ManualLogSource logger;
        private static FieldInfo topMenu, link, templateLabel, row, caption;
        private static MethodInfo refreshStyle;
        private static bool syncFailed;
        private static FieldInfo sidebarField, selectField;
        private static MethodInfo automaticFrame, observer;
        private static MethodInfo removeRow;
        private static bool pinned;
        private static PropertyInfo sidebarActive;
        private static Action select;
        private static long nextCheck, nextPoll, reportAt, pollTicks, peakTicks;
        private static int polls, skipped;
        private static bool failed;
        private static Tabs activeTabs;
        private static BookmarksList activeList;
        private static BookmarkInfo lifeItem;
        private static object lastSidebar;
        private static bool nativeReady, warned, opened;
        private const string Key = "ComebackFMLifeBookmark";
        private const string Title = "FMLife";
        // The FM27.2.1 addressable BookmarksFloatingBlock is absent from the
        // three PC bookmark lists. It provides a valid PanelID for selection,
        // ordering and lookup. Do not patch generic panel navigation.
        private const uint RouteId = 2018988099u;
        private const string RouteGuid = "46682806c2d6925498799468dfdfe725";

        public override void Load()
        {
            var nav = typeof(CareerNavigation);
            var version = nav.Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>();
            var getter = nav.GetProperty(nameof(CareerNavigation.ContentLeft))?.GetMethod;
            if (version?.InformationalVersion != "0.9.0" || getter == null ||
                getter.ReturnType != typeof(float) || getter.IsStatic || getter.GetParameters().Length != 0)
            {
                Log.LogWarning("Inactive. Expected FMLife 0.9.0 and its ContentLeft layout property.");
                return;
            }
            logger = Log;
            patches = new Harmony("comeback.fm27.life.panelbounds");
            patches.Patch(getter, prefix: Hook(nameof(FullWidth)));
            Log.LogInfo("FMLife 0.9.0 full width ready.");
            // At boot touch only managed methods of the FMLife plugin.
            try
            {
                var sidebar=nav.Assembly.GetType("FM27PersonalLife.SkinSidebar",true);
                removeRow=AccessTools.Method(sidebar,"Remove",Type.EmptyTypes) ?? throw new MissingMethodException("SkinSidebar.Remove");
                sidebarActive=AccessTools.Property(sidebar,"Active") ?? throw new MissingMemberException("SkinSidebar.Active");
                if(nav.Module.ModuleVersionId!=new Guid("9a6de4cb-906e-4f55-b38f-185c2c698959"))
                    throw new NotSupportedException("Unknown FMLife build");
                var frame=AccessTools.Method(nav,"Frame",Type.EmptyTypes);
                sidebarField=AccessTools.Field(nav,"sidebar");
                selectField=AccessTools.Field(nav,"selectLife");
                observer=AccessTools.Method(typeof(PanelBounds),nameof(WatchSidebar));
                automaticFrame=AccessTools.Method(sidebar,"Frame",new[]{typeof(VisualElement),typeof(Action),typeof(bool),typeof(string)});
                if(frame==null || frame.ReturnType!=typeof(void) || frame.IsStatic || frame.DeclaringType!=nav ||
                   automaticFrame==null || automaticFrame.ReturnType!=typeof(void) || automaticFrame.DeclaringType!=sidebar ||
                   observer==null || sidebarField?.FieldType!=sidebar || selectField?.FieldType!=typeof(Action))
                    throw new MissingMethodException("CareerNavigation.Frame sidebar call");
                // PanelTick can run independently of Frame after a pointer event.
                // Avoid a second automatic Life row while the native bookmark is pinned.
                var tick=AccessTools.Method(sidebar,"PanelTick",Type.EmptyTypes);
                if(tick==null || tick.ReturnType!=typeof(void) || tick.DeclaringType!=sidebar)
                    throw new MissingMethodException("SkinSidebar.PanelTick");
                topMenu=AccessTools.Field(sidebar,"top") ?? throw new MissingFieldException("SkinSidebar.top");
                var menu=topMenu.FieldType;
                link=AccessTools.Field(menu,"TemplateLink");
                templateLabel=AccessTools.Field(menu,"TemplateLabel");
                row=AccessTools.Field(menu,"Row");
                caption=AccessTools.Field(menu,"Label");
                refreshStyle=AccessTools.Method(sidebar,"Style",new[]{menu});
                if(link==null || templateLabel==null || row==null || caption==null || refreshStyle==null)
                    throw new MissingMemberException("SkinSidebar.Menu layout");
                patches.Patch(tick,prefix:Hook(nameof(AllowAutomaticTick)));
                patches.Patch(frame,transpiler:Hook(nameof(GateAutomaticRow)));
                LifeNavigation.Start(nav,Log);
                Log.LogInfo("FMLife bookmark waiting for an active career sidebar.");
            }
            catch(Exception e) { Log.LogWarning("Keeping original Life sidebar: "+e.Message); }
        }

        // Only guard the automatic Life row at its caller. When it is pinned,
        // the automatic Frame and its scan continuation must both stay dormant.
        // Otherwise execute FMLife's original call (including any other mod's
        // hooks) with the original arguments. No second frame/scan hook.
        private static IEnumerable<CodeInstruction> GateAutomaticRow(IEnumerable<CodeInstruction> instructions, ILGenerator generator)
        {
            var code=new List<CodeInstruction>(instructions);
            int at=-1;
            for(int i=0;i<code.Count;i++)
            {
                if(code[i].opcode!=OpCodes.Callvirt || !Equals(code[i].operand,automaticFrame))continue;
                if(at!=-1)throw new InvalidOperationException("Multiple automatic Life row calls");
                at=i;
            }
            int start=at-10;
            // The call is the sole statement in the original timed try block.
            // Branch to that same block's leave so its finally still disposes
            // the timer. Refuse other shapes instead of guessing at offsets.
            if(start<0 || at+1>=code.Count ||
               (code[at+1].opcode!=OpCodes.Leave && code[at+1].opcode!=OpCodes.Leave_S))
                throw new InvalidOperationException("Unknown Life sidebar call site");
            for(int n=0;n<10;n+=2)
                if(code[start+n].opcode!=OpCodes.Ldarg_0)
                    throw new InvalidOperationException("Unknown Life sidebar receiver");
            for(int n=start+1;n<=at;n++)
                if(code[n].labels.Count!=0 || code[n].blocks.Count!=0)
                    throw new InvalidOperationException("Nonlinear Life sidebar arguments");
            if(code[start+1].opcode!=OpCodes.Ldfld || !Equals(code[start+1].operand,sidebarField) ||
               code[start+5].opcode!=OpCodes.Ldfld || !Equals(code[start+5].operand,selectField))
                throw new InvalidOperationException("Unknown Life sidebar fields");
            var end=generator.DefineLabel();
            code[at+1].labels.Add(end);
            code.InsertRange(start+2,new[]{
                new CodeInstruction(OpCodes.Ldarg_0),
                new CodeInstruction(OpCodes.Ldfld,selectField),
                new CodeInstruction(OpCodes.Call,observer),
                new CodeInstruction(OpCodes.Brfalse,end),
                new CodeInstruction(OpCodes.Ldarg_0),
                new CodeInstruction(OpCodes.Ldfld,sidebarField)
            });
            return code;
        }

        public override bool Unload()
        {
            LifeNavigation.Stop();
            clicks?.UnpatchSelf();
            clicks=null;
            pinned=false;
            patches?.UnpatchSelf();
            nativeReady=false;
            activeTabs=null;
            lifeItem=null;
            activeList=null;
            select=null;
            lastSidebar=null;
            return true;
        }

        private static HarmonyMethod Hook(string name) =>
            new HarmonyMethod(typeof(PanelBounds).GetMethod(name,BindingFlags.Static|BindingFlags.NonPublic));

        // Restrict native hooks to the two void click handlers on the UI module.
        // No property accessors, string conversions or list binding methods.
        private static void RouteClicks()
        {
            if(clicks!=null)return;
            var byRef=AccessTools.Method(typeof(Tabs),"OnOpenBookmarkEvent",new[]{typeof(FM.UI.OpenBookmarkEvent)});
            var byId=AccessTools.Method(typeof(Tabs),"OpenBookmarkPanel",new[]{typeof(PanelID)});
            foreach(var target in new[]{byRef,byId})
                if(target==null || target.IsSpecialName || target.IsStatic || target.DeclaringType!=typeof(Tabs) ||
                    target.ReturnType!=typeof(void))throw new MissingMethodException("Unsupported bookmark click handler.");
            var routes=new Harmony("comeback.fm27.life.bookmark.click");
            try
            {
                routes.Patch(byRef,prefix:Hook(nameof(OpenByReference)));
                routes.Patch(byId,prefix:Hook(nameof(OpenById)));
                clicks=routes;
            }
            catch { routes.UnpatchSelf(); throw; }
        }
        // Match the exact visibility and sizing inputs used by FMLife 0.9.0's
        // pointer handlers, including intermediate layout passes during resizing.
        private static void RefreshLayout(object sidebar)
        {
            if(syncFailed)return;
            try
            {
                var menu=topMenu.GetValue(sidebar);
                if(menu==null)return;
                var template=link.GetValue(menu) as VisualElement;
                var text=templateLabel.GetValue(menu) as TextElement;
                var target=row.GetValue(menu) as VisualElement;
                var label=caption.GetValue(menu) as Label;
                if(template?.panel==null || text?.panel==null || target?.panel==null || label?.panel==null)return;
                var bounds=template.worldBound;
                var width=bounds.width;
                var height=bounds.height;
                if(width<=0 || height<=0)return;
                bool expanded=text.resolvedStyle.display!=DisplayStyle.None && text.layout.width>1f;
                bool shown=label.style.display.value!=DisplayStyle.None;
                if(!NeedsStyle(expanded,shown,width,target.style.width.value.value,height,target.style.height.value.value))return;
                refreshStyle.Invoke(sidebar,new[]{menu});
                target.MarkDirtyRepaint();
            }
            catch(Exception e){syncFailed=true;logger.LogWarning("Life layout sync skipped: "+e.Message);}
        }
        private static bool NeedsStyle(bool expanded,bool shown,float width,float rowWidth,float height,float rowHeight)
        {
            return expanded!=shown || width!=rowWidth || height!=rowHeight;
        }
        private static bool AllowAutomaticTick(object __instance) =>
            !pinned || !ReferenceEquals(__instance,lastSidebar);
        private static bool FullWidth(ref float __result)
        {
            __result = 0f;
            return false;
        }

        private static void Warn(Exception e)
        {
            if (warned) return;
            warned=true;
            logger.LogWarning("Life bookmark skipped during this UI update: "+e);
        }

        // Keep the original row until the career navigation exists and the
        // current manager has a selectable entry. The boot menu has neither.
        private static bool WatchSidebar(object __instance,Action __1)
        {
            if(failed || __1==null)return true;
            select=__1;
            long now=Environment.TickCount64;
            // Only throttle the added observer. FMLife's own Frame still runs
            // on every unpinned frame, including during window resizes.
            if(ReferenceEquals(lastSidebar,__instance) && now<nextPoll && now<nextCheck)
            {
                skipped++;
                return !pinned;
            }
            long started=System.Diagnostics.Stopwatch.GetTimestamp();
            try
            {
                if(!ReferenceEquals(lastSidebar,__instance))
                {
                    nativeReady=false;
                    pinned=false;
                    lastSidebar=__instance;
                    activeTabs=null;
                    activeList=null;
                    lifeItem=null;
                    nextCheck=0;
                }
                nextPoll=now+33;
                if(!pinned)RefreshLayout(__instance);
                if(now>=nextCheck)
                {
                    nextCheck=now+1000;
                    if(nativeReady && (activeTabs==null || activeTabs.m_possibleBookmarks==null ||
                       activeList==null || activeList.Pointer!=activeTabs.m_possibleBookmarks.Pointer || !Own(lifeItem)))
                    { nativeReady=false; pinned=false; }
                    if(!nativeReady)
                    {
                        if(!(bool)sidebarActive.GetValue(__instance))return true;
                        if(!AttachToCareer())return true;
                        nativeReady=true;
                        logger.LogInfo("FMLife registered in Edit Bookmarks.");
                    }
                    // Reapply the caption only on our own clone after a locale refresh.
                    if(lifeItem.m_bookmarkText!=Title)lifeItem.m_bookmarkText=Title;
                }
                bool selected=nativeReady && lifeItem!=null && lifeItem.IsSelected;
                if(selected && !pinned){ LifeNavigation.OnPin(); removeRow.Invoke(__instance,null); }
                pinned=selected;
                // Let the original Frame advance and restyle the unpinned Life
                // shortcut. Otherwise only its pointer callbacks can refresh it.
                return !pinned;
            }
            catch(Exception e) { failed=true; nativeReady=false; pinned=false; Warn(e); return true; }
            finally
            {
                // Includes registration. Excludes the original Frame, title lookups
                // and this periodic log write. No per-frame strings or file I/O.
                long ticks=System.Diagnostics.Stopwatch.GetTimestamp()-started;
                pollTicks+=ticks;
                if(ticks>peakTicks)peakTicks=ticks;
                polls++;
                if(reportAt==0)reportAt=now+60000;
                if(now>=reportAt)
                {
                    double scale=1000.0/System.Diagnostics.Stopwatch.Frequency;
                    logger.LogInfo($"Life sidebar patch: {polls} polls, {skipped} skipped, {pollTicks*scale:F2} ms total, {peakTicks*scale:F2} ms max.");
                    polls=skipped=0;
                    peakTicks=pollTicks=0;
                    reportAt=now+60000;
                }
            }
        }

        private static bool AttachToCareer()
        {
            Tabs tabs=null;
            var candidates=UnityEngine.Resources.FindObjectsOfTypeAll(Il2CppInterop.Runtime.Il2CppType.Of<Tabs>());
            foreach(var obj in candidates)
            {
                var t=obj.TryCast<Tabs>();
                if(t==null || t.m_possibleBookmarks==null || string.IsNullOrEmpty(t.m_saveBookmarksKey) ||
                   t.m_currentSelectedBookmarksList?.Value==null || t.m_currentUnselectedBookmarksList?.Value==null)continue;
                if(tabs!=null)return false;
                tabs=t;
            }
            if(tabs==null)return false;
            var list=tabs.m_possibleBookmarks;
            if(!SupportedList(tabs,list))return false;
            RouteClicks();
            int before=list.Bookmarks.Count;
            if(!Ensure(list))return false;
            if(before!=list.Bookmarks.Count)
            {
                // Read FM's stored selections for this manager once. Never call
                // SaveSelectedBookmarks or force the item into the user's order.
                tabs.InitBookmarkSelections();
                tabs.RebuildAllBookmarksList();
            }
            if(!ContainsLife(tabs.m_currentUnselectedBookmarksList?.Value) &&
               !ContainsLife(tabs.m_currentSelectedBookmarksList?.Value))
            {
                logger.LogWarning("Bookmark unavailable for this manager. Keeping original Life entry.");
                failed=true;
                return false;
            }
            activeTabs=tabs;
            activeList=list;
            lifeItem.m_bookmarkText=Title;
            return true;
        }

        private static bool SupportedList(Tabs tabs,BookmarksList list)
        {
            if(list==null || list.Bookmarks==null || list.Bookmarks.Count==0)return false;
            foreach(var pc in new[]{tabs.m_fmBookmarkList,tabs.m_fmNationBookmarkList,tabs.m_fmUnemployedBookmarkList})
                if(pc!=null && pc.Pointer==list.Pointer)return true;
            string name=list.name ?? "";
            return name.StartsWith("ClubManagerBookmarks",StringComparison.Ordinal) ||
                   name.StartsWith("NationalTeamManagerBookmarks",StringComparison.Ordinal) ||
                   name.StartsWith("UnemployedManagerBookmarks",StringComparison.Ordinal);
        }
        private static bool ContainsLife(BookmarksList list)
        {
            var items=list?.Bookmarks;
            if(items==null)return false;
            for(int i=0;i<items.Count;i++)if(Own(items[i]))return true;
            return false;
        }
        private static bool Own(BookmarkInfo item) =>
            item!=null && item.m_panelUID==RouteId && item.name==Key;
        private static bool SelectLife()
        {
            if (!nativeReady) return true;
            try
            {
                if(select==null) { logger.LogWarning("Life navigation is not ready."); return false; }
                select();
                if(!opened) { logger.LogInfo("FMLife bookmark opened."); opened=true; }
            }
            catch (Exception e) { Warn(e); }
            return false;
        }
        private static bool OpenByReference(FM.UI.OpenBookmarkEvent __0)
        {
            try { if (nativeReady && __0?.BookmarkPanelID?.AssetGUID==RouteGuid) return SelectLife(); }
            catch (Exception e) { Warn(e); }
            return true;
        }
        private static bool OpenById(PanelID __0)
        {
            try { if(nativeReady && __0!=null && __0.ID==RouteId) return SelectLife(); }
            catch (Exception e) { Warn(e); }
            return true;
        }

        private static bool Ensure(BookmarksList source)
        {
            if(source==null)return false;
            var items=source.Bookmarks;
            if(items==null || items.Count==0)return false;
            BookmarkInfo template=null;
            for(int i=0;i<items.Count;i++)
            {
                var entry=items[i];
                if(entry==null)continue;
                if(Own(entry)) { lifeItem=entry; entry.m_bookmarkText=Title; return true; }
                if(entry.m_panelUID==RouteId || entry.m_panelIDRef?.AssetGUID==RouteGuid)
                    return false;
                if(entry.name=="FMETHomeBookmark" || (template==null && entry.name=="MessagesBookmark"))
                    template=entry;
            }
            if(template==null)return false;
            // Native cloning preserves the game's binding data and avoids editing
            // the original row, its input shortcut, or the saved bookmark order.
            var item=UObj.Instantiate((UObj)template).Cast<BookmarkInfo>();
            item.name=Key;
            var route=new AssetReferenceT<PanelID>(RouteGuid);
            item.m_panelIDRef=route;
            item.m_mainPanelIDRef=route;
            item.m_panelUID=RouteId;
            item.m_isDefaultSelection=0;
            item.m_indicatorType=0;
            item.m_iconStyle="game-concepts-staff_size_medium";
            // The validated Home and Messages templates have no shortcut.
            item.IsSelected=false;
            var evt=item.m_openEvent;
            if(evt!=null && template.m_openEvent!=null && evt.Pointer==template.m_openEvent.Pointer)
                throw new InvalidOperationException("Shared bookmark event");
            if(evt!=null)
            {
                // IL2CPP returns a boxed copy of this struct.
                var reference=evt.m_panelReference;
                reference.asset=route;
                evt.m_panelReference=reference;
            }
            item.Init();
            item.m_bookmarkText=Title;
            items.Add(item);
            lifeItem=item;
            logger.LogInfo("Added FMLife to "+source.name+" ("+items.Count+" bookmarks).");
            return true;
        }
    }
}