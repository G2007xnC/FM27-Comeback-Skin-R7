using System;
using System.IO;
using System.Windows.Forms;
using System.Drawing;
using System.ComponentModel;
using System.Security;

internal sealed class SetupUI : Form {
    readonly TextBox game = new TextBox(), graphics = new TextBox();
    readonly Label status = new Label(), hint = new Label();
    readonly CheckBox showMap = new CheckBox { Name="showMap", Text="Show pre-match map", Checked=true, AutoSize=true };
    readonly CheckBox include = new CheckBox { Name="includePictures", Text="Also set up club, city, stadium and trophy pictures", Checked=true, AutoSize=true };
    readonly Button install = new Button { Name="install", Text="Install Skin" };
    bool busy;
    string detectedFolder;

    void Add(Control c, int x, int y, int w, int h) {
        c.SetBounds(x,y,w,h);
        c.TabIndex=Controls.Count;
        Controls.Add(c);
    }

    internal SetupUI() {
        SuspendLayout();
        Text="FM27 Comeback Skin Setup  |  R7.6";
        AutoScaleDimensions=new SizeF(96F,96F);
        AutoScaleMode=AutoScaleMode.Dpi;
        Font=new Font("Segoe UI",10);
        StartPosition=FormStartPosition.CenterScreen;
        ClientSize=new Size(656,435);
        FormBorderStyle=FormBorderStyle.FixedDialog;
        MaximizeBox=false;

        var gameBrowse=new Button {Text="Browse..."};
        var picBrowse=new Button {Text="Browse..."};
        var restore=new Button {Text="Restore Original"};
        var pics=new Button {Text="Set Up Pictures Only"};
        var undo=new Button {Text="Restore Picture Mappings"};
        var credits=new Button {Text="Credits"};
        Add(new Label {Text="Comeback Skin 1.9.6",Font=new Font("Segoe UI",13,FontStyle.Bold)},20,15,300,30);
        Add(new Label {Text="Windows Steam 27.2.0  |  R7.6",TextAlign=ContentAlignment.MiddleRight},333,16,300,25);
        Add(new Label {Text="Game folder (contains fm.exe)"},20,57,500,23);
        Add(game,20,82,502,28);
        Add(gameBrowse,530,79,105,31);
        Add(showMap,20,124,605,26);
        Add(hint,40,150,590,25);
        Add(include,20,190,605,26);
        Add(new Label {Text="FM27 graphics folder (extracted picture packs)"},20,220,500,23);
        Add(graphics,20,245,502,28);
        Add(picBrowse,530,242,105,31);
        Add(install,20,292,152,36);
        Add(restore,182,292,161,36);
        Add(credits,530,292,105,36);
        Add(pics,20,336,184,34);
        Add(undo,214,336,222,34);
        Add(status,20,387,615,44);
        status.Text="Close FM27 before installing or switching versions.";
        showMap.CheckedChanged+=delegate { UpdateHint(); };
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

    void UpdateHint() {
        hint.Text=showMap.Checked ? "The travel map appears before team selection."
                                  : "Go straight to team selection.";
    }

    void DetectEdition() {
        // This is a preference hint. The installer still verifies all 14 files.
        string folder=game.Text.Trim();
        if(string.Equals(detectedFolder,folder,StringComparison.OrdinalIgnoreCase))return;
        detectedFolder=folder;
        status.Text="Close FM27 before installing or switching versions.";
        if(!Directory.Exists(folder))return;
        try {
            var catalog=Array.Find(Catalog.Files,e=>e.Path.EndsWith("/catalog.hash",StringComparison.Ordinal));
            var file=new FileInfo(Path.Combine(folder,catalog.Path));
            if(!file.Exists || file.Length!=32)return;
            string hash=Installer.Hash(file.FullName);
            if(hash==catalog.Skin || hash==catalog.NoMap) {
                showMap.Checked=hash==catalog.Skin;
                include.Checked=false;
                status.Text="R7.6 detected. To switch versions, change the map option and click Install Skin.";
            }
        } catch(IOException){} catch(UnauthorizedAccessException){} catch(SecurityException){}
    }

    void Run(int mode) {
        if(busy)return;
        bool skin=mode<2, adding=mode==0||mode==2, images=mode>=2||include.Checked;
        bool withMap=showMap.Checked;
        string gameDir=game.Text.Trim(), root=graphics.Text.Trim(), pack=AppDomain.CurrentDomain.BaseDirectory;
        if(skin && (gameDir.Length==0 || !File.Exists(Path.Combine(gameDir,"fm.exe")))) {
            MessageBox.Show(this,"Select the game folder containing fm.exe.");return;
        }
        if(images && root.Length==0){MessageBox.Show(this,"Select your FM27 graphics folder.");return;}
        if(images && !Directory.Exists(root) && !string.Equals(root,Pictures.DefaultFolder(),StringComparison.OrdinalIgnoreCase)) {
            MessageBox.Show(this,"The selected graphics folder does not exist.");return;
        }
        if(!adding && MessageBox.Show(this,skin?(images?"Restore the original game files and reverse the picture mappings made by this installer?":"Restore the original game files?"):"Restore the picture mappings that existed before this installer?",Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question)!=DialogResult.Yes)return;
        busy=true;
        foreach(Control c in Controls)if(c!=status)c.Enabled=false;
        var worker=new BackgroundWorker {WorkerReportsProgress=true};
        string finished="";
        worker.DoWork+=delegate(object sender,DoWorkEventArgs e) {
            Action<string> log=s=>worker.ReportProgress(0,s);
            if(!string.IsNullOrWhiteSpace(gameDir))Installer.Closed(Path.GetFullPath(Path.Combine(gameDir,"fm.exe")));
            if(skin) {
                int count=Installer.Apply(gameDir,adding,withMap,log);
                finished=adding ? "R7.6 is installed "+(withMap?"with the pre-match map.":"without the pre-match map.")
                                : "The original game files are restored.";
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
