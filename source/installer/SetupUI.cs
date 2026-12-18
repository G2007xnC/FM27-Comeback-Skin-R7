using System;
using System.IO;
using System.Windows.Forms;
using System.Drawing;
using System.ComponentModel;
using System.Security;

internal sealed class SetupUI : Form {
    readonly TextBox game = new TextBox(), graphics = new TextBox();
    readonly Label status = new Label(), hint = new Label();
    readonly RadioButton skipMap = new RadioButton { Name="skipMap", Text="&Skip map", Checked=true };
    readonly RadioButton showMap = new RadioButton { Name="showMap", Text="&With map" };
    readonly CheckBox include = new CheckBox { Name="includePictures", Text="Also set up club, city, stadium and trophy pictures", Checked=true, AutoSize=true };
    readonly CheckBox life=new CheckBox { Name="fullWidth", Text="FMLife", Checked=false, AutoSize=true };
    readonly CheckBox board=new CheckBox { Name="scoreboard", Text="Scoreboard Megapack", Checked=false, AutoSize=true };
    readonly Button install = new Button { Name="install", Text="Install Skin" };
    const string OriginalWithMap="b430256d2aeece1b5b4e140199baa2b26625ff0392da95e934e40e8c52e697d0";
    const string OriginalNoMap="85b7c5f10c59cd6bbf6c21500324b5f75e01f3a531e0f7bb925a6d55afe2bb7e";
    const string Fix1WithMap="e3390d4bbc28c92688a9148ad64eb432411d3c289dc81cb1715dc7357eb24830";
    const string Fix1NoMap="a2a8b49628bf5080416af4d7bcfa27c3b557af5235273e7318e75b2e45caaafb";
    bool busy, mapChosen, picturesChosen, detecting;
    string detectedFolder;

    void Add(Control c, int x, int y, int w, int h) {
        c.SetBounds(x,y,w,h);
        c.TabIndex=Controls.Count;
        Controls.Add(c);
    }

    internal SetupUI() {
        SuspendLayout();
        Text="FM27 Comeback Skin Setup  |  R7.6.2";
        AutoScaleDimensions=new SizeF(96F,96F);
        AutoScaleMode=AutoScaleMode.Dpi;
        Font=new Font("Segoe UI",10);
        StartPosition=FormStartPosition.CenterScreen;
        ClientSize=new Size(656,534);
        AutoScroll=true;
        FormBorderStyle=FormBorderStyle.FixedDialog;
        MaximizeBox=false;

        var gameBrowse=new Button {Text="Browse..."};
        var picBrowse=new Button {Text="Browse..."};
        var restore=new Button {Text="Restore Original"};
        var pics=new Button {Text="Set Up Pictures Only"};
        var undo=new Button {Text="Restore Picture Mappings"};
        var credits=new Button {Text="Credits"};
        Add(new Label {Text="Comeback Skin 1.9.6",Font=new Font("Segoe UI",13,FontStyle.Bold)},20,15,300,30);
        Add(new Label {Text="Windows Steam 27.2.1  |  R7.6.2",TextAlign=ContentAlignment.MiddleRight},333,16,300,25);
        Add(new Label {Text="Game folder (contains fm.exe)"},20,57,500,23);
        Add(game,20,82,502,28);
        Add(gameBrowse,530,79,105,31);
        var mapOptions=new GroupBox {Name="mapOptions",Text="Pre-match map",Font=new Font(Font,FontStyle.Bold)};
        skipMap.SetBounds(16,23,205,26);
        showMap.SetBounds(239,23,205,26);
        skipMap.TabIndex=0;
        showMap.TabIndex=1;
        hint.Font=Font;
        hint.SetBounds(13,54,586,25);
        mapOptions.Controls.AddRange(new Control[]{skipMap,showMap,hint});
        Add(mapOptions,20,122,615,86);
        var patches=new GroupBox {Name="patchOptions",Text="Optional patches",Font=new Font(Font,FontStyle.Bold)};
        life.Font=board.Font=Font;
        life.SetBounds(16,24,205,25);
        board.SetBounds(239,24,348,25);
        life.TabIndex=0;
        board.TabIndex=1;
        patches.Controls.AddRange(new Control[]{life,board});
        Add(patches,20,215,615,60);
        Add(include,20,294,605,26);
        Add(new Label {Text="FM27 graphics folder (extracted picture packs)"},20,322,500,23);
        Add(graphics,20,347,502,28);
        Add(picBrowse,530,344,105,31);
        Add(install,20,394,152,36);
        Add(restore,182,394,161,36);
        Add(credits,530,394,105,36);
        Add(pics,20,438,184,34);
        Add(undo,214,438,222,34);
        Add(status,20,486,615,44);
        foreach(var option in new[]{skipMap,showMap}) {
            option.CheckedChanged+=delegate {
                if(!detecting)mapChosen=true;
                UpdateHint();
            };
            // A click on the already selected item is also an explicit preference.
            option.Click+=delegate { mapChosen=true; };
        }
        include.Click+=delegate { picturesChosen=true; };
        game.Text=Installer.FindGame();
        graphics.Text=Pictures.LastFolder();
        DetectEdition();
        UpdateHint();

        game.Validated+=delegate {if(!busy)DetectEdition();};
        gameBrowse.Click+=delegate {
            using(var f=new OpenFileDialog {Title="Select fm.exe",Filter="Football Manager (fm.exe)|fm.exe",FileName="fm.exe"}) {
                if(Directory.Exists(game.Text))f.InitialDirectory=game.Text;
                if(f.ShowDialog(this)==DialogResult.OK) {
                    game.Text=Path.GetDirectoryName(f.FileName);
                    DetectEdition();
                }
            }
        };
        picBrowse.Click+=delegate {
            using(var f=new FolderBrowserDialog {Description="Select your FM27 graphics folder", SelectedPath=graphics.Text}) {
                if(f.ShowDialog(this)==DialogResult.OK)graphics.Text=f.SelectedPath;
            }
        };
        credits.Click+=delegate {UserPackage.About(this);};
        install.Click+=delegate {Run(0);};
        restore.Click+=delegate {Run(1);};
        pics.Click+=delegate {Run(2);};
        undo.Click+=delegate {Run(3);};
        FormClosing+=delegate(object o,FormClosingEventArgs e){e.Cancel=busy;};
        ResumeLayout(true);
    }

    protected override void OnLoad(EventArgs e) {
        base.OnLoad(e);
        var area=Screen.FromControl(this).WorkingArea;
        if(Width>area.Width || Height>area.Height) {
            Size=new Size(Math.Min(Width,area.Width),Math.Min(Height,area.Height));
            CenterToScreen();
        }
    }

    void UpdateHint() {
        hint.Text=showMap.Checked ? "Show the travel map before team selection."
                                  : "Go straight to team selection.";
    }

    bool ChooseMegapack(string gameDir,out string source) {
        source=null;
        if(Options.HasPack(gameDir))return true;
        var question=MessageBox.Show(this,
            "The Megapack plugins were not found in BepInEx\\plugins.\n\n"+
            "Yes: select FMScoreboards.dll in your extracted Megapack to copy both DLLs and BroadcastAssets. Only use a pack you trust.\n\n"+
            "No: install only the skin compatibility patch.\n\n"+
            "The original plugins and assets stay installed if you later clear this option.",
            "Import FMScoreboard Megapack?",MessageBoxButtons.YesNoCancel,MessageBoxIcon.Question);
        if(question==DialogResult.Cancel)return false;
        if(question==DialogResult.No)return true;
        using(var f=new OpenFileDialog {Title="Select FMScoreboards.dll in the original Megapack folder",
            Filter="FMScoreboards.dll|FMScoreboards.dll",FileName="FMScoreboards.dll",CheckFileExists=true}) {
            string candidate=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),@"Downloads\Compressed\FMScoreboard Megapack");
            if(Directory.Exists(candidate))f.InitialDirectory=candidate;
            if(f.ShowDialog(this)!=DialogResult.OK)return false;
            source=Path.GetDirectoryName(f.FileName);
            return true;
        }
    }

    void DetectEdition() {
        // This is a preference hint. The installer still verifies all 14 files.
        string folder=game.Text.Trim();
        if(string.Equals(detectedFolder,folder,StringComparison.OrdinalIgnoreCase))return;
        detectedFolder=folder;
        string hash=null;
        var catalog=Array.Find(Catalog.Files,e=>e.Path.EndsWith("/catalog.hash",StringComparison.Ordinal));
        try {
            if(Directory.Exists(folder)) {
                var file=new FileInfo(Path.Combine(folder,catalog.Path));
                if(file.Exists && file.Length==32)hash=Installer.Hash(file.FullName);
            }
        } catch(IOException){} catch(UnauthorizedAccessException){} catch(SecurityException){}
        bool activeBoard=hash==BoardData.Map || hash==BoardData.NoMap;
        bool current=activeBoard || hash==catalog.Skin || hash==catalog.NoMap;
        bool withMap=hash==BoardData.Map || hash==catalog.Skin || hash=="671421e53d43fed245f8175102b5dacb10e4b44c70476828d10257790667e55b" || hash=="bf7707517c8ed49ee1ace3de510b4470bfe63cb4efe18f00df44414894e578be" || hash==OriginalWithMap || hash==Fix1WithMap;
        bool installed=activeBoard || withMap || hash=="235a72b9df509cd078ea664f125aa348b657f4132a9c98356dc8f06cec8b0196" || hash==catalog.NoMap || hash=="e8c451310cfce3f84d4a40d0cbb61f36720bfe281b0a9e448ae0aa6959275e51" || hash==OriginalNoMap || hash==Fix1NoMap;
        detecting=true;
        try {
            if(!mapChosen)(withMap ? showMap : skipMap).Checked=true;
            if(!picturesChosen)include.Checked=!installed;
        } finally { detecting=false; }
        status.Text=installed ? (current?"Detected R7.6.2 ":"Detected previous skin ")+(withMap?"with map.":"without map.")+" Select an option and click Install Skin."
                              : "Close FM27 before installing or switching versions.";
    }

    void Run(int mode) {
        if(busy)return;
        bool skin=mode<2, adding=mode==0||mode==2, images=mode>=2||include.Checked;
        bool withMap=showMap.Checked, fullWidth=mode==0 && life.Checked, scoreboard=mode==0 && board.Checked;
        string import=null;
        string gameDir=game.Text.Trim(), root=graphics.Text.Trim(), pack=AppDomain.CurrentDomain.BaseDirectory;
        if(skin && (gameDir.Length==0 || !File.Exists(Path.Combine(gameDir,"fm.exe")))) {
            MessageBox.Show(this,"Select the game folder containing fm.exe.");return;
        }
        if(images && root.Length==0){MessageBox.Show(this,"Select your FM27 graphics folder.");return;}
        if(images && !Directory.Exists(root) && !string.Equals(root,Pictures.DefaultFolder(),StringComparison.OrdinalIgnoreCase)) {
            MessageBox.Show(this,"The selected graphics folder does not exist.");return;
        }
        if(scoreboard && !ChooseMegapack(gameDir,out import))return;
        if(!adding && MessageBox.Show(this,skin?("Restore the original game files and undo the two compatibility patches? Original plugins stay installed."+(images?"\nAlso restore picture mappings.":"")):"Restore the picture mappings that existed before this installer?",Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question)!=DialogResult.Yes)return;
        busy=true;
        foreach(Control c in Controls)if(c!=status)c.Enabled=false;
        var worker=new BackgroundWorker {WorkerReportsProgress=true};
        string finished="";
        worker.DoWork+=delegate(object sender,DoWorkEventArgs e) {
            Action<string> log=s=>worker.ReportProgress(0,s);
            if(!string.IsNullOrWhiteSpace(gameDir))Installer.Closed(Path.GetFullPath(Path.Combine(gameDir,"fm.exe")));
            if(skin) {
                int count=Installer.Apply(gameDir,adding,withMap,fullWidth,scoreboard,import,log);
                finished=adding ? "R7.6.2 is installed "+(withMap?"with the pre-match map.":"without the pre-match map.")
                                : "The original game files are restored.";
                if(fullWidth)finished+="\nFMLife full width and bookmark are on.";
                if(scoreboard)finished+="\nFMScoreboard compatibility is on.";
                if(import!=null)finished+="\nMegapack plugin files verified and imported.";
                else if(scoreboard && !Options.HasPack(gameDir))finished+="\nAdd the original two DLLs and BroadcastAssets to BepInEx\\plugins before playing.";
                if(count==0)finished+=" Game files were already in the requested state.";
            }
            if(images) {
                if(!Directory.Exists(root)&&!adding){e.Result=(finished+" No picture mappings to restore.").Trim();return;}
                if(!Directory.Exists(root))Directory.CreateDirectory(root);
                string result=Pictures.Apply(pack,root,!adding,log);
                Pictures.Remember(root);
                finished=(finished+" "+result).Trim();
            }
            e.Result=finished;
        };
        worker.ProgressChanged+=delegate(object sender,ProgressChangedEventArgs e){status.Text=(string)e.UserState;};
        worker.RunWorkerCompleted+=delegate(object sender,RunWorkerCompletedEventArgs e) {
            busy=false;
            foreach(Control c in Controls)c.Enabled=true;
            if(e.Error!=null) {
                status.Text=finished.Length==0?"Setup did not finish.":finished;
                MessageBox.Show(this,(finished.Length==0?"":finished+"\n\n")+e.Error.Message,Text,MessageBoxButtons.OK,MessageBoxIcon.Warning);
            } else {
                if(mode==0)include.Checked=false;
                if(mode==1){life.Checked=false;board.Checked=false;}
                if(mode<2)detectedFolder=gameDir;
                status.Text=mode==0?(withMap?"Installed with the pre-match map.":"Installed without the pre-match map."):"Done.";
                MessageBox.Show(this,(string)e.Result,Text,MessageBoxButtons.OK,MessageBoxIcon.Information);
            }
            worker.Dispose();
        };
        worker.RunWorkerAsync();
    }

    [STAThread] public static void Main() {
        AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling",false);
        AppContext.SetSwitch("Switch.System.IO.BlockLongPaths",false);
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new SetupUI());
    }
}
