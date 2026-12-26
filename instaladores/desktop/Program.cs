using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Text.Json;
using System.Runtime.InteropServices;

namespace MrcDesktop;
static class Program
{
    [STAThread]
    static void Main(string[] args)
    {
        ApplicationConfiguration.Initialize();
        using var mutex = new Mutex(false, "MRC.Desktop.Active.v1");
        Application.Run(new MainWindow(args.Contains("--smoke"), args.Contains("--vincular-projeto")));
    }
}
sealed class MainWindow : ChromeWindow
{
    readonly WebView2 view = new() { Dock = DockStyle.Fill };
    readonly bool smoke, reselect;
    readonly string localRoot, data;
    Process? backend;
    string? origin;
    bool closing;
    public MainWindow(bool smoke, bool reselect)
    {
        this.smoke=smoke; this.reselect=reselect;
        localRoot=smoke?Path.Combine(Path.GetTempPath(),"MRC-smoke-"+Guid.NewGuid().ToString("N")):Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        data=Path.Combine(localRoot,"MRC","dados");
        Text="MRC — Laboratório de Padrões | "+Application.ProductVersion;
        Icon=System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Width=1400; Height=950; MinimumSize=new Size(880,650);
        BackColor=Color.FromArgb(0x16,0x1c,0x23);
        view.DefaultBackgroundColor=Color.FromArgb(0x16,0x1c,0x23);
        Controls.Add(view);
        Shown+=async (_,_)=>{var qa=Environment.GetEnvironmentVariable("MRC_WINDOW_QA");if(!string.IsNullOrEmpty(qa))await ShellQa(view,Path.Combine(Path.GetDirectoryName(qa)!,"profile-mrc"),qa);else await Start();};
        FormClosed+=(_,_)=>Stop();
    }
    static string? MegaFolder(string root)
    {
        foreach(var f in new[]{Path.Combine(root,"MEGA_REAL"),Path.Combine(root,"programa","pesquisas","MEGA_REAL"),root})
            if(File.Exists(Path.Combine(f,"entradas","real","sorteios.csv")))return Path.GetFullPath(f);
        return null;
    }
    (string mega,string root) Workspace()
    {
        Directory.CreateDirectory(data);
        var config=Path.Combine(data,"workspace.txt");
        string root="";
        if(!smoke&&!reselect&&File.Exists(config))
        {
            root=File.ReadAllText(config).Trim();
            if(MegaFolder(root)==null)throw new IOException("Pasta vinculada indisponível. Use o atalho Vincular projeto existente.");
        }
        else if(!smoke&&MessageBox.Show("Possui uma pasta original do MRC com resultados e filas? Sim: vincular sem copiar nem substituir. Não: criar espaço local novo.","MRC — projeto Mega",MessageBoxButtons.YesNo,MessageBoxIcon.Question)==DialogResult.Yes)
        {
            using var picker=new FolderBrowserDialog(){Description="Selecione a pasta original do MRC ou MEGA_REAL",UseDescriptionForTitle=true};
            if(picker.ShowDialog()!=DialogResult.OK)throw new OperationCanceledException("Vinculação cancelada.");
            root=picker.SelectedPath;
            if(MegaFolder(root)==null)throw new IOException("A pasta não contém a base Mega.");
        }
        if(root.Length==0)
        {
            root=Path.Combine(localRoot,"MRC","workspace");
            var destination=Path.Combine(root,"MEGA_REAL","entradas","real","sorteios.csv");
            Directory.CreateDirectory(Path.GetDirectoryName(destination)!);
            if(!File.Exists(destination))File.Copy(Path.Combine(AppContext.BaseDirectory,"seed","sorteios.csv"),destination,false);
        }
        var mega=MegaFolder(root)??throw new IOException("Base Mega ausente.");
        if(!smoke){var tmp=config+".tmp";File.WriteAllText(tmp,root);File.Move(tmp,config,true);}
        return(mega,root);
    }
    async Task<string> StartBackend()
    {
        var (mega,root)=Workspace();
        var listener=new TcpListener(IPAddress.Loopback,0);
        listener.Start(); var port=((IPEndPoint)listener.LocalEndpoint).Port;listener.Stop();
        var instance=Guid.NewGuid().ToString("N");
        var executable=Path.Combine(AppContext.BaseDirectory,"motor","MrcBackend.exe");
        if(!File.Exists(executable))throw new IOException("Motor ausente. Instale o pacote completo.");
        var info=new ProcessStartInfo(executable){UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=AppContext.BaseDirectory};
        info.Environment["LOCALAPPDATA"]=localRoot;
        info.Environment["MRC_PROGRAM_ROOT"]=AppContext.BaseDirectory;
        info.Environment["MRC_INTERFACE_DIR"]=Path.Combine(AppContext.BaseDirectory,"painel");
        info.Environment["MRC_MEGA_DATA"]=mega;
        info.Environment["MRC_PROJECT_ROOT"]=root;
        info.Environment["MRC_PORT"]=port.ToString();
        info.Environment["MRC_INSTANCE"]=instance;
        if(smoke)info.Environment["MRC_DISABLE_AUTOMATIC"]="1";
        backend=Process.Start(info)??throw new IOException("Motor não iniciou.");
        var address=$"http://127.0.0.1:{port}";
        using var http=new HttpClient(){Timeout=TimeSpan.FromSeconds(2)};
        for(var i=0;i<120;i++)
        {
            if(closing)throw new OperationCanceledException();
            if(backend.HasExited)throw new IOException("Motor encerrou. Consulte MRC/calculos/desktop-server.log em LOCALAPPDATA.");
            try
            {
                using var doc=JsonDocument.Parse(await http.GetStringAsync(address+"/api/session"));
                if(doc.RootElement.GetProperty("instance").GetString()==instance)return address;
            }
            catch(HttpRequestException){}catch(TaskCanceledException){}catch(JsonException){}catch(KeyNotFoundException){}
            await Task.Delay(250);
        }
        throw new IOException("Motor local não respondeu.");
    }
    async Task Start()
    {
        try
        {
            origin=await StartBackend(); if(closing)return;
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(data,"webview"));
            await view.EnsureCoreWebView2Async(env);
            var core=view.CoreWebView2;
            core.Settings.AreDevToolsEnabled=false;
            core.Settings.IsStatusBarEnabled=false;
            await BindChrome(core,source=>source.StartsWith(origin+"/",StringComparison.Ordinal));
            core.NavigationStarting+=(_,e)=>{if(!e.Uri.StartsWith(origin+"/",StringComparison.Ordinal))e.Cancel=true;};
            core.NewWindowRequested+=(_,e)=>e.Handled=true;
            core.WebMessageReceived+=(_,e)=>{
                try
                {
                    using var doc=JsonDocument.Parse(e.WebMessageAsJson);
                    if(doc.RootElement.TryGetProperty("barra",out var b)&&doc.RootElement.TryGetProperty("texto",out var t))
                    {
                        var fundo=ColorTranslator.FromHtml(b.GetString()!);var tx=ColorTranslator.FromHtml(t.GetString()!);
                        BackColor=fundo;view.DefaultBackgroundColor=fundo;
                    }
                }
                catch(Exception ex){Debug.WriteLine(ex);}
            };
            core.AddWebResourceRequestedFilter("*",CoreWebView2WebResourceContext.All);
            core.WebResourceRequested+=(_,e)=>{
                if(Uri.TryCreate(e.Request.Uri,UriKind.Absolute,out var uri)&&(uri.Scheme=="http"||uri.Scheme=="https")&&!e.Request.Uri.StartsWith(origin+"/",StringComparison.Ordinal))
                    e.Response=env.CreateWebResourceResponse(null,403,"Blocked","Content-Type: text/plain");
            };
            if(smoke)
            {
                await core.AddScriptToExecuteOnDocumentCreatedAsync("localStorage.setItem('mcr3_tour_ok','true')");
                core.NavigationCompleted+=async (_,e)=>{
                    try
                    {
                        if(!e.IsSuccess)throw new IOException("Navegação: "+e.WebErrorStatus);
                        bool ok=false;
                        for(var i=0;i<120;i++){await Task.Delay(200);if(await core.ExecuteScriptAsync("Boolean(window.MRC_PROJECTS && window.MCR && !document.querySelector('#inicio').hidden)")=="true"){ok=true;break;}}
                        if(!ok)throw new IOException("Tela inicial ausente.");
                        await core.ExecuteScriptAsync("document.querySelector('#bt-continuar').click();window.__smoke='pending';window.MRC_API('projects').then(p=>window.__smoke=p.some(x=>x.id==='mega')?'ok':'missing').catch(e=>window.__smoke=e.message);");
                        ok=false;
                        for(var i=0;i<120;i++){await Task.Delay(200);if(await core.ExecuteScriptAsync("Boolean(window.__smoke==='ok' && !document.querySelector('#pj-detalhe #pj-instrucoes'))")=="true"){ok=true;break;}}
                        if(!ok)throw new IOException("Mega, API ou importador ausente.");
                        await core.ExecuteScriptAsync("window.MCR.irPara('hipoteses');window.__rr='pending';window.MRC_API('receitas-rastreio?project=mega').then(r=>window.__rr=r.recipes.some(x=>x.id==='mega-rastreio-integrado-r1')?'ok':'missing').catch(e=>window.__rr=e.message)");
                        ok=false;
                        for(var i=0;i<80;i++){await Task.Delay(200);if(await core.ExecuteScriptAsync("Boolean(window.__rr==='ok' && !document.querySelector('#app').hidden && document.querySelector('#rr-workspace .rr-item')?.getBoundingClientRect().width>0)")=="true"){ok=true;break;}}
                        if(!ok)throw new IOException("Receita ou bancada de hipoteses ausente.");
                        await core.ExecuteScriptAsync("window.MCR.irPara('varredura');");
                        if(await core.ExecuteScriptAsync("Boolean(document.querySelector('#rr-workspace .rr-scan')?.getBoundingClientRect().width>0)")!="true")throw new IOException("Bancada de varredura ausente.");
                        await core.ExecuteScriptAsync("document.querySelector('#rr-workspace + details.rr-legacy').open=true;");
                        ok=false;
                        for(var i=0;i<40;i++){await Task.Delay(150);if(await core.ExecuteScriptAsync("Boolean(document.querySelector('#vr-padroes-painel #pj-importar-padroes') && document.querySelector('#vr-padroes-painel #pj-calcular-lote') && document.querySelector('#vr-padroes-painel #pj-baixar-todos'))")=="true"){ok=true;break;}}
                        if(!ok)throw new IOException("Ferramentas anteriores ausentes.");
                        await core.ExecuteScriptAsync("document.querySelector('#rr-workspace + details.rr-legacy').open=false;");
                        if(await core.ExecuteScriptAsync("Boolean(document.querySelector('#topo > .mrc-shell-controls')?.getBoundingClientRect().width>0 && document.querySelectorAll('#topo > .mrc-shell-controls button').length===3)")!="true")throw new IOException("Controles integrados da janela ausentes.");
                        ok=false;
                        for(var i=0;i<60;i++){await Task.Delay(200);if(await core.ExecuteScriptAsync("Boolean(document.querySelector('#topo .rr-global-progress[data-state=idle]') && document.querySelector('#topo .rr-global-label')?.textContent.includes('Nenhum cálculo ativo'))")=="true"){ok=true;break;}}
                        if(!ok)throw new IOException("Indicador global de progresso não confirmou o estado ocioso.");
                        var print=Environment.GetEnvironmentVariable("MRC_SMOKE_PRINT");
                        if(!string.IsNullOrEmpty(print)){await Task.Delay(500);using var stream=File.Create(print);await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,stream);}
                        Environment.ExitCode=0;Close();
                    }
                    catch(Exception ex){Fail(ex);}
                };
            }
            core.Navigate(origin+"/index.html");
        }
        catch(Exception ex){Fail(ex);}
    }
    void Stop()
    {
        closing=true;
        try{if(backend!=null&&!backend.HasExited){backend.Kill();backend.WaitForExit(3000);}}
        catch(Exception ex){Debug.WriteLine(ex);}
        finally{backend?.Dispose();}
        // Nunca encerra a árvore inteira: os workers independentes continuam.
    }
    void Fail(Exception ex)
    {
        Environment.ExitCode=1;
        try{Directory.CreateDirectory(data);File.AppendAllText(Path.Combine(data,"desktop-error.log"),DateTime.Now+" "+ex+Environment.NewLine);}catch{}
        if(!smoke)MessageBox.Show(ex.Message,"MRC — falha de inicialização",MessageBoxButtons.OK,MessageBoxIcon.Error);
        Close();
    }
}
