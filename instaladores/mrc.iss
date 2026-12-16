#ifndef PackageVersion
  #define ArquivoVersao FileOpen(AddBackslash(SourcePath) + "versao.txt")
  #define PackageVersion Trim(FileRead(ArquivoVersao))
  #expr FileClose(ArquivoVersao)
#endif
#ifndef OutputFile
  #define OutputFile "Instalar_Windows"
#endif
[Setup]
AppId=DouglasCorreaCavasso.MRC
AppName=MRC
AppVersion={#PackageVersion}
AppPublisher=Douglas Correa Cavasso
DefaultDirName={localappdata}\Programs\MRC
DefaultGroupName=MRC
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UsePreviousAppDir=yes
DisableDirPage=auto
DisableReadyPage=no
UsePreviousTasks=yes
DisableProgramGroupPage=yes
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
CloseApplications=no
AppMutex=MRC.Desktop.Active.v1
RestartApplications=no
UninstallDisplayIcon={app}\MRC.exe
SetupIconFile=desktop\MRC.ico
OutputDir=..\dist\installer
OutputBaseFilename={#OutputFile}
[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "autoatualizar"; Description: "Verificar e instalar atualizações automaticamente (diariamente, só com o MRC fechado)"; GroupDescription: "Atualizações:"
[Files]
Source: "..\dist\publish\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "atualizador\atualizador.ps1"; DestDir: "{app}\_atualizador"; Flags: ignoreversion
Source: "atualizador\atualizacao.json"; DestDir: "{app}\_atualizador"; Flags: ignoreversion
[Icons]
Name: "{group}\Verificar atualizações do MRC"; Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\_atualizador\atualizador.ps1"""; IconFilename: "{app}\MRC.exe"
Name: "{group}\MRC"; Filename: "{app}\MRC.exe"
Name: "{group}\Vincular projeto existente"; Filename: "{app}\MRC.exe"; Parameters: "--vincular-projeto"
Name: "{userdesktop}\MRC"; Filename: "{app}\MRC.exe"; Tasks: desktopicon
[Run]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\_atualizador\atualizador.ps1"" -Registrar"; Flags: runhidden waituntilterminated; Tasks: autoatualizar
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\_atualizador\atualizador.ps1"" -Remover"; Flags: runhidden waituntilterminated; Tasks: not autoatualizar
Filename: "{app}\MRC.exe"; Description: "{cm:LaunchProgram,MRC}"; Flags: nowait postinstall skipifsilent
[UninstallRun]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\_atualizador\atualizador.ps1"" -Remover"; Flags: runhidden waituntilterminated; RunOnceId: "RemoverTarefaAtualizacao"
[UninstallDelete]
Type: filesandordirs; Name: "{app}\_atualizador"
[Code]
const
  UninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\DouglasCorreaCavasso.MRC_is1';
var
  IsUpdate: Boolean;
  OldVersion: String;
function ParsePart(var S: String; var Value: Integer; NeedDot: Boolean): Boolean;
var P, I: Integer; Part: String;
begin
  P := Pos('.', S); Result := False;
  if NeedDot then begin
    if P < 2 then Exit;
    Part := Copy(S, 1, P - 1); Delete(S, 1, P);
  end else begin
    if P <> 0 then Exit;
    Part := S; S := '';
  end;
  if Length(Part) = 0 then Exit;
  for I := 1 to Length(Part) do
    if (Part[I] < '0') or (Part[I] > '9') then Exit;
  Value := StrToIntDef(Part, -1);
  Result := (Value >= 0) and (Value <= 9999);
end;
function ParseVersion(S: String; var A, B, C: Integer): Boolean;
begin
  Result := ParsePart(S, A, True) and ParsePart(S, B, True) and ParsePart(S, C, False);
end;
function InitializeSetup(): Boolean;
var Current: String; CA, CB, CC, NA, NB, NC: Integer;
begin
  Result := True;
  if RegQueryStringValue(HKCU64, UninstallKey, 'DisplayVersion', Current) then begin
    if (not ParseVersion(Current, CA, CB, CC)) or
       (not ParseVersion('{#PackageVersion}', NA, NB, NC)) then begin
      Log('MRC: unknown version; blocked.');
      if not WizardSilent then MsgBox('Versao instalada desconhecida. Nenhuma alteracao realizada.', mbError, MB_OK);
      Result := False; Exit;
    end;
    if (CA > NA) or ((CA = NA) and (CB > NB)) or
       ((CA = NA) and (CB = NB) and (CC > NC)) then begin
      Log('MRC: downgrade blocked.');
      if not WizardSilent then MsgBox('Uma versao superior ja esta instalada. Downgrade bloqueado.', mbInformation, MB_OK);
      Result := False; Exit;
    end;
    if (CA = NA) and (CB = NB) and (CC = NC) then begin
      Log('MRC: same version installed; repair only if confirmed.');
      if (not WizardSilent) and (MsgBox('MRC ' + Current + ' ja esta instalado. Reinstalar mesmo assim (reparar)?', mbConfirmation, MB_YESNO) = IDNO) then begin
        Result := False; Exit;
      end;
    end;
    IsUpdate := True; OldVersion := Current;
    Log('MRC: existing installation detected; update in place without wizard pages.');
  end;
end;
{ 0.1.13: atualizacao detectada pula pasta, tarefas e confirmacao; instala direto na mesma pasta. }
function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := IsUpdate and ((PageID = wpWelcome) or (PageID = wpSelectDir) or (PageID = wpSelectProgramGroup) or (PageID = wpSelectTasks) or (PageID = wpReady));
end;
procedure InitializeWizard();
begin
  if IsUpdate then WizardForm.Caption := 'Atualizar MRC ' + OldVersion + ' para {#PackageVersion}';
end;

const
  WebView2Id = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
function WebView2Instalado(): Boolean;
var V: String;
begin
  Result :=
    (RegQueryStringValue(HKLM, 'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\' + WebView2Id, 'pv', V) and (V <> '') and (V <> '0.0.0.0')) or
    (RegQueryStringValue(HKLM, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\' + WebView2Id, 'pv', V) and (V <> '') and (V <> '0.0.0.0')) or
    (RegQueryStringValue(HKCU, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\' + WebView2Id, 'pv', V) and (V <> '') and (V <> '0.0.0.0'));
end;
function PrepareToInstall(var NeedsRestart: Boolean): String;
var Codigo: Integer;
begin
  Result := '';
  if WebView2Instalado() then Exit;
  Log('WebView2 ausente: baixando bootstrapper oficial.');
  try
    DownloadTemporaryFile('https://go.microsoft.com/fwlink/p/?LinkId=2124703', 'MicrosoftEdgeWebview2Setup.exe', '', nil);
    if Exec(ExpandConstant('{tmp}\MicrosoftEdgeWebview2Setup.exe'), '/silent /install', '', SW_HIDE, ewWaitUntilTerminated, Codigo) then
      Log('Instalador do WebView2 retornou ' + IntToStr(Codigo));
  except
    Log('Falha ao baixar WebView2: ' + GetExceptionMessage);
  end;
  if (not WebView2Instalado()) and (not WizardSilent) then
    MsgBox('O MRC precisa do WebView2. Instale o runtime oficial da Microsoft caso o programa não abra.', mbInformation, MB_OK);
end;
