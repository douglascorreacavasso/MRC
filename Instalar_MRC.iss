#define AppVersion "0.1.1"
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
Name: "en"; MessagesFile: "compiler:Default.isl"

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
const K = 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
var V: String;
begin
  Result := (RegQueryStringValue(HKLM32,K,'pv',V) and (V<>'') and (V<>'0.0.0.0')) or
            (RegQueryStringValue(HKCU32,K,'pv',V) and (V<>'') and (V<>'0.0.0.0')) or
            (RegQueryStringValue(HKLM64,K,'pv',V) and (V<>'') and (V<>'0.0.0.0')) or
            (RegQueryStringValue(HKCU64,K,'pv',V) and (V<>'') and (V<>'0.0.0.0'));
end;
function VersionPart(var S: String): Integer;
var P: Integer; Part: String;
begin
  P := Pos('.', S);
  if P = 0 then begin Part := S; S := ''; end
  else begin Part := Copy(S,1,P-1); Delete(S,1,P); end;
  Result := StrToIntDef(Part,-1);
end;

function CompareVersion(A,B: String): Integer;
var I,X,Y: Integer;
begin
  Result := 0;
  for I:=1 to 3 do begin
    X:=VersionPart(A); Y:=VersionPart(B);
    if (X<0) or (Y<0) then begin Result:=2; Exit; end;
    if (X>Y) and (Result=0) then Result:=1;
    if (X<Y) and (Result=0) then Result:=-1;
  end;
  if (A<>'') or (B<>'') then Result:=2;
end;

function InitializeSetup(): Boolean;
var Installed: String; C: Integer;
begin
  Result := HasWebView2;
  if not Result then
    MsgBox('Instale o Microsoft Edge WebView2 Runtime oficial antes de instalar o MRC. Os dados existentes nao foram alterados.', mbError, MB_OK);
  if not Result then Exit;
  if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{61D71C49-3CE3-4956-8C0B-B1F8925AB490}_is1', 'DisplayVersion', Installed) then begin
    C := CompareVersion(Installed, '{#AppVersion}');
    if C>0 then begin
      MsgBox('Versao instalada superior ou desconhecida. Atualizacao bloqueada para proteger os dados.', mbError, MB_OK);
      Result:=False;
    end;
  end;
end;
