using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using System.Runtime.InteropServices;
using System.Text.Json;
using System.Drawing.Drawing2D;
internal abstract class ChromeWindow : Form {
  const int WM_NCHITTEST=0x84, WM_NCLBUTTONDOWN=0xA1, HTCAPTION=2;
  [DllImport("user32.dll")] static extern bool ReleaseCapture();
  [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h,int msg,IntPtr w,IntPtr l);
  [DllImport("user32.dll",EntryPoint="GetWindowLongW")] static extern int GetWindowLong(IntPtr h,int n);
  [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr h,IntPtr dc,uint flags);
  ContextMenuStrip? keyboardMenu;
  [DllImport("gdi32.dll")] static extern IntPtr CreateRoundRectRgn(int x1,int y1,int x2,int y2,int w,int h);
  [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr h);
  protected ChromeWindow(){
    FormBorderStyle=FormBorderStyle.None; Padding=new Padding(3); KeyPreview=true;
    Resize+=(_,_)=>ApplyShape();
    HandleCreated+=(_,_)=>ApplyShape();
  }
  protected override CreateParams CreateParams {get{var p=base.CreateParams; p.Style|=0x00040000|0x00010000|0x00020000|0x00080000; p.Style&=~0x00C00000;return p;}}
  void ApplyShape(){
    if(IsDisposed||!IsHandleCreated)return;
    var old=Region;
    if(WindowState==FormWindowState.Maximized){Region=null;Padding=new Padding(0);}
    else if(WindowState==FormWindowState.Normal){
      Padding=new Padding(3);
      int w=Width,h=Height,r=Math.Min(18,Math.Min(w/2,h/2)),d=r*2;
      if(r>0){
        using var shape=new GraphicsPath();
        shape.AddArc(0,0,d,d,180,90);
        shape.AddArc(w-d,0,d,d,270,90);
        shape.AddLine(w,r,w,h);shape.AddLine(w,h,0,h);shape.AddLine(0,h,0,r);
        shape.CloseFigure();Region=new Region(shape);
      }
    }
    if(old!=Region)old?.Dispose();
  }
  protected override void WndProc(ref Message m){
    // A moldura é desenhada pelo cliente. Evitar a faixa clara de ativação do Windows 10.
    if(m.Msg==0x85 || m.Msg==0xAE || m.Msg==0xAF){m.Result=IntPtr.Zero;return;}
    if(m.Msg==0x86){m.Result=(IntPtr)1;return;}
    if(m.Msg==0x83){m.Result=IntPtr.Zero;return;}
    if(m.Msg==WM_NCHITTEST&&WindowState==FormWindowState.Normal){
      long v=m.LParam.ToInt64();var p=PointToClient(new Point((short)(v&0xffff),(short)((v>>16)&0xffff)));
      bool l=p.X<3,r=p.X>=ClientSize.Width-3,t=p.Y<3,b=p.Y>=ClientSize.Height-3;
      int hit=t?(l?13:r?14:12):b?(l?16:r?17:15):l?10:r?11:0;
      if(hit!=0){m.Result=(IntPtr)hit;return;}
    }
    base.WndProc(ref m);
  }
  void Toggle(){if(WindowState==FormWindowState.Maximized){WindowState=FormWindowState.Normal;}else{MaximizedBounds=Screen.FromHandle(Handle).WorkingArea;WindowState=FormWindowState.Maximized;}}
  protected override bool ProcessCmdKey(ref Message msg,Keys key){
    if(key==(Keys.Alt|Keys.Space)){
      if(keyboardMenu==null){var menu=new ContextMenuStrip();keyboardMenu=menu;menu.Items.Add("Restaurar / maximizar",null,(_,_)=>Toggle());menu.Items.Add("Minimizar",null,(_,_)=>WindowState=FormWindowState.Minimized);menu.Items.Add("Fechar",null,(_,_)=>Close());FormClosed+=(_,_)=>menu.Dispose();}keyboardMenu.Show(this,new Point(12,12));return true;
    }
    return base.ProcessCmdKey(ref msg,key);
  }
  protected async Task BindChrome(CoreWebView2 core,Func<string,bool> allowed){
    core.WebMessageReceived+=(_,e)=>{
      if(!allowed(e.Source))return;
      try{
        using var doc=JsonDocument.Parse(e.WebMessageAsJson);
        if(!doc.RootElement.TryGetProperty("shellWindow",out var action)||action.ValueKind!=JsonValueKind.String)return;
        switch(action.GetString()){
          case "min":WindowState=FormWindowState.Minimized;break;
          case "max":Toggle();break;
          case "close":Close();break;
          case "drag":ReleaseCapture();SendMessage(Handle,WM_NCLBUTTONDOWN,(IntPtr)HTCAPTION,IntPtr.Zero);break;
        }
      }catch(JsonException){}
    };
    await core.AddScriptToExecuteOnDocumentCreatedAsync(Js);
  }
  const string Js="""
  (()=>{if(window.top!==window)return;
  const send=x=>window.chrome.webview.postMessage({shellWindow:x});
  const start=()=>{
    if(document.getElementById('mrc-shell-style'))return;
    let css=document.createElement('style');css.id='mrc-shell-style';
    css.textContent='.mrc-shell-controls{display:inline-flex;align-items:center;gap:2px;margin-left:4px;flex-shrink:0;align-self:center;float:right;position:relative;z-index:9999}.mrc-shell-controls button{font:16px system-ui!important;line-height:1!important;width:35px;height:32px;margin:0!important;padding:0!important;border:1px solid transparent!important;border-radius:6px!important;background:transparent!important;color:inherit!important;cursor:pointer}.mrc-shell-controls button:hover{background:rgba(128,160,190,.22)!important}.mrc-shell-controls button:last-child:hover{background:#b83c55!important;color:white!important}#topo,.inicio-topo{position:relative;padding-right:145px!important}.inicio-topo{min-height:44px}.inicio-topo>.mrc-shell-controls,#topo>.mrc-shell-controls{position:absolute;right:4px;top:50%;transform:translateY(-50%);margin-left:0;float:none}.mrc-shell-controls button:focus-visible{outline:2px solid #81adf0!important}.mrc-shell-fallback{position:fixed;right:12px;top:12px;z-index:2147483647}.mrc-shell-drag{cursor:grab;min-width:20px;min-height:28px;flex:none;display:inline-block}.mrc-shell-drag:active{cursor:grabbing}body>header.mrc-shell-header,body>h1.mrc-shell-header{position:sticky;top:0;z-index:10000;padding-right:165px;box-sizing:border-box}body>header.mrc-shell-header>.mrc-shell-controls,body>h1.mrc-shell-header>.mrc-shell-controls{position:absolute;float:none;right:0;top:0}';
    document.head.append(css);
    const add=(h,fallback=false)=>{
      if(h.querySelector(':scope > .mrc-shell-controls'))return;
      let c=document.createElement('span');c.className='mrc-shell-controls'+(fallback?' mrc-shell-fallback':'');c.setAttribute('role','group');c.setAttribute('aria-label','Controles da janela');
      for(const [label,caption,x] of [['Minimizar','−','min'],['Maximizar ou restaurar','□','max'],['Fechar','×','close']]){let b=document.createElement('button');b.type='button';b.title=label;b.setAttribute('aria-label',label);b.textContent=caption;b.dataset.action=x;b.onclick=()=>send(x);c.append(b);}
      let drag=document.createElement('span');drag.className='mrc-shell-drag';drag.title='Arrastar janela';drag.setAttribute('aria-hidden','true');drag.onpointerdown=e=>{if(e.button===0&&e.detail<2)send('drag');};drag.ondblclick=()=>send('max');c.prepend(drag);
      if(!fallback&&h.parentElement===document.body&&(h.tagName==="HEADER"||h.tagName==="H1")){h.classList.add("mrc-shell-header");h.style.backgroundColor=getComputedStyle(document.documentElement).backgroundColor;}
      h.append(c);
      if(!fallback){h.addEventListener('pointerdown',e=>{if(e.button===0&&!e.target.closest("button,a,input,select,textarea"))send('drag');});h.addEventListener('dblclick',e=>{if(!e.target.closest("button,a,input,select,textarea"))send('max');});}
    };
    const headers=document.querySelectorAll('.inicio-topo,#topo,body > header,body > h1');headers.forEach(h=>add(h));
    if(!headers.length)add(document.body,true);
    const splash=document.querySelector('#splash');if(splash)add(splash,true);
  };
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
  })();
  """;
  protected async Task ShellQa(WebView2 view,string profile,string output){
    var env=await CoreWebView2Environment.CreateAsync(null,profile);await view.EnsureCoreWebView2Async(env);
    var core=view.CoreWebView2;await BindChrome(core,s=>s=="about:blank");
    core.NavigationCompleted+=async (_,e)=>{
      try{
        await Task.Delay(250);
        bool dom=await core.ExecuteScriptAsync("document.querySelectorAll('.mrc-shell-controls button').length===3")=="true";
        bool aria=await core.ExecuteScriptAsync("[...document.querySelectorAll('.mrc-shell-controls button')].every(b=>b.getAttribute('aria-label'))")=="true";
        bool round=Region!=null&&!Region.IsVisible(0,0)&&!Region.IsVisible(Width-1,0)&&Region.IsVisible(0,Height-1)&&Region.IsVisible(Width-1,Height-1)&&Region.IsVisible(Width/2,Height/2);
        bool frameless=FormBorderStyle==FormBorderStyle.None&&(GetWindowLong(Handle,-16)&0x00C00000)==0;
        bool dragBound=await core.ExecuteScriptAsync("typeof document.querySelector('.mrc-shell-drag').onpointerdown==='function'")=="true";
        var km=Message.Create(Handle,0x100,IntPtr.Zero,IntPtr.Zero);bool keyboard=ProcessCmdKey(ref km,Keys.Alt|Keys.Space)&&keyboardMenu?.Items.Count==3;if(keyboardMenu is {IsDisposed:false,Visible:true})keyboardMenu.Close();
        using(var screenshot=File.Create(output+".webview.png"))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,screenshot);
        using(var bm=new Bitmap(Width,Height)){using(var g=Graphics.FromImage(bm)){var dc=g.GetHdc();try{PrintWindow(Handle,dc,2);}finally{g.ReleaseHdc(dc);}}bm.Save(output+".native.png");}
        var p=PointToScreen(new Point(1,1));var m=Message.Create(Handle,WM_NCHITTEST,IntPtr.Zero,(IntPtr)((p.X&0xffff)|((p.Y&0xffff)<<16)));WndProc(ref m);bool resize=m.Result==(IntPtr)13;
        await core.ExecuteScriptAsync("document.querySelector('[data-action=max]').click()");await Task.Delay(200);bool max=WindowState==FormWindowState.Maximized&&Region==null;bool workArea=Screen.FromHandle(Handle).WorkingArea.Contains(Bounds);
        await core.ExecuteScriptAsync("document.querySelector('[data-action=max]').click()");await Task.Delay(200);bool restore=WindowState==FormWindowState.Normal&&Region!=null;
        // Minimize and restore through window state; click actual DOM control, close schedules normal cleanup.
        await core.ExecuteScriptAsync("document.querySelector('[data-action=min]').click()");await Task.Delay(200);bool min=WindowState==FormWindowState.Minimized;WindowState=FormWindowState.Normal;
        File.WriteAllText(output,JsonSerializer.Serialize(new{dom,aria,round,frameless,resize,max,restore,min,dragBound,keyboard,workArea,scope="shell fixture only, drag event binding not physical gesture"}));
        await core.ExecuteScriptAsync("document.querySelector('[data-action=close]').click()");
      }catch(Exception ex){File.WriteAllText(output,ex.ToString());Close();}
    };
    core.NavigateToString("<!doctype html><html><head><meta charset='utf-8'></head><body style='background:#182333;color:#dfebfa'><header><h1>Janela QA sintética</h1></header><button id='native'>Controle original</button></body></html>");
  }
}
