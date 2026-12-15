using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace MrcDesktop;
static class Program
{
    [STAThread]
    static void Main(string[] args)
    {
        ApplicationConfiguration.Initialize();
        Application.Run(new MainWindow(args.Contains("--smoke")));
    }
}
sealed class MainWindow : Form
{
    readonly WebView2 view = new() { Dock = DockStyle.Fill };
    readonly bool smoke;
    readonly string data = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "MRC", "dados");
    const string Home = "https://mrc.local/index.html";
    public MainWindow(bool smoke)
    {
        this.smoke = smoke;
        Text = "MRC — Laboratório de Padrões";
        Icon = System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Width = 1400; Height = 950; MinimumSize = new Size(880, 650);
        Controls.Add(view);
        Shown += async (_, _) => await Start();
    }
    async Task Start()
    {
        try
        {
            var folder = Path.Combine(AppContext.BaseDirectory, "painel");
            if (!File.Exists(Path.Combine(folder, "index.html"))) throw new IOException("Painel ausente.");
            Directory.CreateDirectory(data);
            var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(data, "webview"));
            await view.EnsureCoreWebView2Async(env);
            var core = view.CoreWebView2;
            core.SetVirtualHostNameToFolderMapping("mrc.local", folder, CoreWebView2HostResourceAccessKind.DenyCors);
            core.Settings.AreDevToolsEnabled = false;
            core.Settings.IsStatusBarEnabled = false;
            core.NavigationStarting += (_, e) => { if (!e.Uri.StartsWith("https://mrc.local/", StringComparison.OrdinalIgnoreCase)) e.Cancel = true; };
            core.NewWindowRequested += (_, e) => e.Handled = true;
            core.AddWebResourceRequestedFilter("*", CoreWebView2WebResourceContext.All);
            core.WebResourceRequested += (_, e) =>
            {
                if (Uri.TryCreate(e.Request.Uri, UriKind.Absolute, out var uri) &&
                    (uri.Scheme == "http" || uri.Scheme == "https") &&
                    !uri.Host.Equals("mrc.local", StringComparison.OrdinalIgnoreCase))
                    e.Response = env.CreateWebResourceResponse(null, 403, "Blocked", "Content-Type: text/plain");
            };
            if (smoke)
            {
                core.NavigationCompleted += async (_, e) =>
                {
                    try
                    {
                        if (!e.IsSuccess) throw new IOException("Falha de navegação: " + e.WebErrorStatus);
                        bool ok = false;
                        for (var i = 0; i < 100; i++)
                        {
                            await Task.Delay(200);
                            var result = await core.ExecuteScriptAsync("Boolean(window.MCR && window.MCR_DADOS && document.querySelector('#inicio') && !document.querySelector('#inicio').hidden)");
                            if (result == "true") { ok = true; break; }
                        }
                        if (!ok) throw new IOException("Painel não atingiu a tela inicial.");
                        await core.ExecuteScriptAsync("document.getElementById('bt-continuar').click()");
                        var opened = await core.ExecuteScriptAsync("Boolean(!document.getElementById('app').hidden && document.querySelector('#conteudo').textContent.trim().length > 0)");
                        if (opened != "true") throw new IOException("Painel não abriu estudo.");
                        Environment.ExitCode = 0;
                        Close();
                    }
                    catch (Exception ex) { Fail(ex); }
                };
            }
            core.Navigate(Home);
        }
        catch (Exception ex) { Fail(ex); }
    }
    void Fail(Exception ex)
    {
        Environment.ExitCode = 1;
        if (!smoke) MessageBox.Show("Não foi possível abrir o MRC. Verifique o WebView2 Runtime.\n" + ex.Message, "MRC", MessageBoxButtons.OK, MessageBoxIcon.Error);
        Close();
    }
}
