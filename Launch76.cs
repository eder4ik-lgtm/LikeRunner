using System;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Threading;
using System.Windows.Forms;
using System.Reflection;
class Launch {
 static string local=Environment.GetEnvironmentVariable("LOCALAPPDATA");
 static string home=Path.Combine(local,"LikeRunner");
 static string app=Path.Combine(home,"app76");
 static void Run(string path,string args){
  var si=new ProcessStartInfo(path,args){WorkingDirectory=app,UseShellExecute=false,CreateNoWindow=true};
  using(var proc=Process.Start(si)){
   proc.WaitForExit();
   if(proc.ExitCode!=0) throw new Exception("Ошибка запуска компонента "+Path.GetFileName(path)+" ("+proc.ExitCode+"). Проверь установку Python и подключение к интернету.");
  }
 }
 [STAThread] static int Main(string[] args){
 bool test=args.Length==1&&args[0]=="--self-test";
 try{
  bool first;
  using(var guard=new Mutex(true,test?@"Local\LikeRunner76Test":@"Local\LikeRunner76",out first)){
   if(test) {home=Path.Combine(Path.GetTempPath(),"LRCheck-"+Guid.NewGuid());app=Path.Combine(home,"app76");}
   if(!first){if(!test)File.WriteAllText(Path.Combine(home,"show7"),"");return 0;}
   Mutex old;
   if(!test&&(Mutex.TryOpenExisting(@"Local\LikeRunner7",out old)||Mutex.TryOpenExisting(@"Local\LikeRunner71",out old)||Mutex.TryOpenExisting(@"Local\LikeRunner72",out old)||Mutex.TryOpenExisting(@"Local\LikeRunner73",out old)||Mutex.TryOpenExisting(@"Local\LikeRunner74",out old)||Mutex.TryOpenExisting(@"Local\LikeRunner75",out old)||Mutex.TryOpenExisting(@"Local\LikeRunner751",out old))){
    old.Dispose();throw new Exception("Старая версия ещё работает. В её панели нажми «Закрыть приложение», подожди несколько секунд и запусти 7.6 снова. Временная ссылка с телефона отключится.");
   }
   Directory.CreateDirectory(app);
   using(var zip=new ZipArchive(Assembly.GetExecutingAssembly().GetManifestResourceStream("payload"),ZipArchiveMode.Read)){
    foreach(var item in zip.Entries)using(var input=item.Open())using(var file=File.Create(Path.Combine(app,item.Name)))input.CopyTo(file);
   }
   var py=Path.Combine(local,@"LikeRunner\env\Scripts\python.exe");
   if(!File.Exists(py)){
    if(test)return 3;
    MessageBox.Show("Подготовка первого запуска может занять несколько минут. После установки компонентов панель откроется автоматически.","LikeRunner 7.6");
    var python=Path.Combine(local,@"Programs\Python\Python312\python.exe");
    if(!File.Exists(python))Run(Path.Combine(local,@"Microsoft\WindowsApps\winget.exe"),"install --exact --id Python.Python.3.12 --source winget --silent --disable-interactivity --scope user");
    Run(python,"-I -m venv \""+Path.Combine(home,"env")+"\"");
   }
   Run(py,"-E -s -X utf8 start76.py"+(test?" --self-test":""));
   return 0;
  }
 }catch(Exception e){if(!test)MessageBox.Show(e.Message,"LikeRunner 7.6");return 1;}
 }
}
