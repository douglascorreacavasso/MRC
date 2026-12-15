#define AppVersion "0.1.0"
[Setup]
AppId={{61D71C49-3CE3-4956-8C0B-B1F8925AB490}
AppName=MRC - Laboratorio de Padroes
AppVersion={#AppVersion}
AppPublisher=Douglas Correa Cavasso
DefaultDirName={localappdata}\Programs\MRC
DefaultGroupName=MRC
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist
OutputBaseFilename=Instalar_MRC
SetupIconFile=desktop\mrc.ico
UninstallDisplayIcon={app}\MRC.exe
AppMutex=MRC.Desktop.Active.v1
SetupMutex=MRC.Desktop.Setup.v1
CloseApplications=no
RestartApplications=no
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupLogging=yes

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na area de trabalho"; Flags: unchecked

[Files]
Source: "dist\MRC\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\MRC"; Filename: "{app}\MRC.exe"
Name: "{group}\Vincular projeto existente"; Filename: "{app}\MRC.exe"; Parameters: "--selecionar-projeto"
Name: "{autodesktop}\MRC"; Filename: "{app}\MRC.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\MRC.exe"; Description: "Abrir MRC"; Flags: nowait postinstall skipifsilent

[Code]
function HasWebView2: Boolean;
var V: String;
const K = 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
begin
  Result := (RegQueryStringValue(HKLM32,K,'pv',V) and (V<>'') and (V<>'0.0.0.0')) or
            (RegQueryStringValue(HKCU32,K,'pv',V) and (V<>'') and (V<>'0.0.0.0')) or
            (RegQueryStringValue(HKLM64,K,'pv',V) and (V<>'') and (V<>'0.0.0.0')) or
            (RegQueryStringValue(HKCU64,K,'pv',V) and (V<>'') and (V<>'0.0.0.0'));
end;
function InitializeSetup(): Boolean;
begin
  Result := HasWebView2;
  if not Result then
    MsgBox('Instale o Microsoft Edge WebView2 Runtime oficial antes de instalar o MRC. Os dados existentes nao foram alterados.', mbError, MB_OK);
end;
