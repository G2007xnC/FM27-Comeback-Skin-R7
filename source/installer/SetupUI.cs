using System;
using System.IO;
using System.Windows.Forms;
using System.Drawing;
using System.ComponentModel;
internal sealed class SetupUI:Form {
    TextBox game=new TextBox(),graphics=new TextBox(); Label status=new Label();
    CheckBox include=new CheckBox{Text="Also set up club, city, stadium and trophy pictures",Checked=true,AutoSize=true};
    Button gameBrowse=new Button{Text="Browse..."},picBrowse=new Button{Text="Browse..."},install=new Button{Text="Install Skin"},restore=new Button{Text="Restore Original"},pics=new Button{Text="Set Up Pictures Only"},undo=new Button{Text="Restore Picture Mappings"};
    bool busy;
    void Add(Control c,int x,int y,int width,int height){c.SetBounds(x,y,width,height);Controls.Add(c);}
    internal SetupUI(){
        Text="FM27 Comeback Skin Setup";AutoScaleMode=AutoScaleMode.Dpi;Font=new Font("Segoe UI",10);StartPosition=FormStartPosition.CenterScreen;ClientSize=new Size(650,375);FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=false;
        Add(new Label{Text="Comeback Skin 1.9.6  |  Windows Steam 27.2.0  |  R7"},20,16,605,25);
        Add(new Label{Text="Game folder (contains fm.exe)"},20,52,610,23);Add(game,20,77,496,30);Add(gameBrowse,524,75,103,31);
        Add(include,20,118,605,28);Add(new Label{Text="FM27 graphics folder (contains your extracted picture packs)"},20,152,610,23);
        Add(graphics,20,178,496,30);Add(picBrowse,524,176,103,31);
        Add(install,20,224,141,35);Add(restore,169,224,145,35);Add(pics,322,224,179,35);Add(undo,20,267,200,32);
        var credits=new Button{Text="Credits"};Add(credits,527,267,92,32);credits.Click+=delegate{UserPackage.About(this);};
        Add(status,20,315,605,48);status.Text="Exit FM27 before installing. External picture packs are optional.";
        game.Text=Installer.FindGame();graphics.Text=Pictures.LastFolder();
        gameBrowse.Click+=delegate{using(var f=new OpenFileDialog{Title="Select fm.exe",Filter="Football Manager (fm.exe)|fm.exe",FileName="fm.exe"}){if(Directory.Exists(game.Text))f.InitialDirectory=game.Text;if(f.ShowDialog(this)==DialogResult.OK)game.Text=Path.GetDirectoryName(f.FileName);}};
        picBrowse.Click+=delegate{using(var f=new FolderBrowserDialog{Description="Select your FM27 graphics folder",SelectedPath=graphics.Text}){if(f.ShowDialog(this)==DialogResult.OK)graphics.Text=f.SelectedPath;}};
        install.Click+=delegate{Run(0);};restore.Click+=delegate{Run(1);};pics.Click+=delegate{Run(2);};undo.Click+=delegate{Run(3);};
        FormClosing+=delegate(object o,FormClosingEventArgs e){e.Cancel=busy;};
    }
    void Run(int mode){
        bool skin=mode<2,adding=mode==0||mode==2,images=mode>=2||include.Checked;
        string gameDir=game.Text.Trim(),root=graphics.Text.Trim(),pack=AppDomain.CurrentDomain.BaseDirectory;
        if(skin && !File.Exists(Path.Combine(gameDir,"fm.exe"))){MessageBox.Show(this,"Select the game folder containing fm.exe.");return;}
        if(images && root.Length==0){MessageBox.Show(this,"Select your FM27 graphics folder.");return;}
        if(images && !Directory.Exists(root) && !(string.Equals(root,Pictures.DefaultFolder(),StringComparison.OrdinalIgnoreCase))){MessageBox.Show(this,"The selected graphics folder does not exist.");return;}
        if(!adding && MessageBox.Show(this,skin?(images?"Restore the original game files and reverse the picture mappings made by this installer?":"Restore the original game files?"):"Restore the picture mappings that existed before this installer?",Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question)!=DialogResult.Yes)return;
        busy=true;foreach(Control c in Controls)if(c!=status)c.Enabled=false;
        var worker=new BackgroundWorker{WorkerReportsProgress=true};string finished="";
        worker.DoWork+=delegate(object sender,DoWorkEventArgs e){
            Action<string> log=s=>worker.ReportProgress(0,s);
            if(!string.IsNullOrWhiteSpace(gameDir))Installer.Closed(Path.GetFullPath(Path.Combine(gameDir,"fm.exe")));
            if(skin){int count=Installer.Apply(pack,gameDir,adding,log);finished=adding?"The skin is installed.":"The original game files are restored.";if(count==0)finished+=" Game files were already in the requested state.";}
            if(images){if(!Directory.Exists(root)&&!adding){e.Result=(finished+" No picture mappings to restore.").Trim();return;}
                if(!Directory.Exists(root))Directory.CreateDirectory(root);string result=Pictures.Apply(pack,root,!adding,log);Pictures.Remember(root);finished=(finished+" "+result).Trim();}
            e.Result=finished;
        };
        worker.ProgressChanged+=delegate(object sender,ProgressChangedEventArgs e){status.Text=(string)e.UserState;};
        worker.RunWorkerCompleted+=delegate(object sender,RunWorkerCompletedEventArgs e){
            busy=false;foreach(Control c in Controls)c.Enabled=true;
            if(e.Error!=null){status.Text=finished.Length==0?"Setup did not finish.":finished;MessageBox.Show(this,(finished.Length==0?"":finished+"\n\n")+e.Error.Message,Text,MessageBoxButtons.OK,MessageBoxIcon.Warning);}
            else{status.Text="Done.";MessageBox.Show(this,(string)e.Result,Text,MessageBoxButtons.OK,MessageBoxIcon.Information);}worker.Dispose();
        };worker.RunWorkerAsync();
    }
    [STAThread] public static void Main(){AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling",false);AppContext.SetSwitch("Switch.System.IO.BlockLongPaths",false);Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);Application.Run(new SetupUI());}
}
