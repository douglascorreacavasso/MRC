#requires -Version 5.1
<#
  Atualizador automático — instalador universal (DOCUMENTA-O-BASE/instalador-universal).
  Fica em {app}\_atualizador\ junto com atualizacao.json.

  atualizador.ps1                    interativo: pergunta antes de atualizar (atalho "Verificar atualizações")
  atualizador.ps1 -Silencioso        tarefa agendada: só atualiza se o programa estiver FECHADO; sem janelas
  atualizador.ps1 -SomenteVerificar  imprime JSON com versão instalada x disponível; não muda nada
  atualizador.ps1 -Registrar         cria a tarefa agendada (diária + ao entrar no Windows) do usuário atual
  atualizador.ps1 -Remover           remove a tarefa agendada (usado na desinstalação)

  Segurança: baixa só da Release oficial do repositório configurado, confere o SHA-256 publicado
  (SHA256.txt) antes de executar, nunca faz downgrade e nunca fecha o programa sem perguntar
  (fecha só pela janela; se algo continuar rodando, cancela em vez de forçar).
#>
[CmdletBinding()]
param([switch]$Silencioso, [switch]$SomenteVerificar, [switch]$Registrar, [switch]$Remover)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}

$cfg = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'atualizacao.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$pastaApp = Split-Path -Parent $PSScriptRoot
$pastaDados = Join-Path $env:LOCALAPPDATA (Join-Path $cfg.pasta 'atualizador')
$logArquivo = Join-Path $pastaDados 'atualizador.log'
$tarefaNome = "Atualizar $($cfg.nome)"
$tarefaPasta = '\Douglas Cavasso\'
$chaveRegistro = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$($cfg.app_id)_is1"

function Escrever-Log([string]$Mensagem) {
    try {
        New-Item -ItemType Directory -Force -Path $pastaDados | Out-Null
        if ((Test-Path $logArquivo) -and (Get-Item $logArquivo).Length -gt 512KB) { Move-Item $logArquivo "$logArquivo.1" -Force }
        Add-Content -LiteralPath $logArquivo -Value ("{0:yyyy-MM-dd HH:mm:ss}  {1}" -f (Get-Date), $Mensagem) -Encoding UTF8
    } catch {}
}

function Perguntar([string]$Texto, [string]$Icone = 'Information', [string]$Botoes = 'OK') {
    if ($Silencioso -or $SomenteVerificar) { return 'None' }
    Add-Type -AssemblyName System.Windows.Forms
    return [string][System.Windows.Forms.MessageBox]::Show($Texto, "$($cfg.nome) — atualização", $Botoes, $Icone)
}

# Escreve direto no stdout: não pode virar valor de retorno das funções.
function Emitir([hashtable]$Dados) { [Console]::Out.WriteLine(([pscustomobject]$Dados | ConvertTo-Json -Compress)) }

function Converter-Versao([string]$Texto) {
    # Aceita as tags estáveis X.Y.Z e vX.Y.Z-windows (legado ESCRIBA).
    # Não interpreta alpha/beta/rc como se fossem a versão final.
    $m = [regex]::Match($Texto.Trim(), '^[vV]?((?:0|[1-9]\d{0,3})\.(?:0|[1-9]\d{0,3})\.(?:0|[1-9]\d{0,3}))(?:-windows)?$', [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
    if (-not $m.Success) { throw "Versão estável inválida: $Texto" }
    return [version]$m.Groups[1].Value
}

function Versao-Instalada {
    try { return Converter-Versao ((Get-ItemProperty -LiteralPath $chaveRegistro).DisplayVersion) }
    catch { return Converter-Versao ([string]$cfg.versao) }
}

function Validar-Asset($Release,[string]$Nome) {
    $ativos = @($Release.assets | Where-Object { $_.name -ceq $Nome })
    if ($ativos.Count -ne 1) { throw "Release $($Release.tag_name) sem asset único: $Nome." }
    $esperada = "https://github.com/$($cfg.repo)/releases/download/$($Release.tag_name)/$([uri]::EscapeDataString($Nome))"
    if ([string]$ativos[0].browser_download_url -cne $esperada) { throw "URL do asset divergente: $Nome." }
    if ([long]$ativos[0].size -le 0) { throw "Asset vazio: $Nome." }
    return $ativos[0]
}
function Validar-SHA256([string]$Arquivo,[string]$Lista,[string]$Nome) {
    $padrao = '^([0-9a-fA-F]{64})\s+\*?' + [regex]::Escape($Nome) + '\s*$'
    $linhas = @(Get-Content -LiteralPath $Lista | Where-Object { [regex]::IsMatch($_,$padrao) })
    if ($linhas.Count -ne 1) { throw "SHA256.txt precisa conter exatamente um hash para $Nome." }
    $esperado = [regex]::Match($linhas[0],$padrao).Groups[1].Value.ToLowerInvariant()
    $obtido = (Get-FileHash -LiteralPath $Arquivo -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($esperado -ne $obtido) { throw "SHA-256 divergente (esperado $esperado, obtido $obtido). Nada foi instalado." }
    return $obtido
}
function Programa-Aberto {
    $raiz = $pastaApp.TrimEnd('\') + '\'
    return @(Get-Process -ErrorAction SilentlyContinue | Where-Object {
        $caminho = $null
        try { $caminho = $_.Path } catch {}
        $caminho -and $caminho.StartsWith($raiz, [StringComparison]::OrdinalIgnoreCase)
    })
}

function Registrar-Tarefa {
    $acao = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ("-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"{0}`" -Silencioso" -f $PSCommandPath)
    $ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew
    $diario = New-ScheduledTaskTrigger -Daily -At '12:30'
    $usuario = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    try {
        $logon = New-ScheduledTaskTrigger -AtLogOn -User $usuario
        $logon.Delay = 'PT3M'
        Register-ScheduledTask -TaskName $tarefaNome -TaskPath $tarefaPasta -Action $acao -Trigger @($diario, $logon) -Settings $ajustes -Description "Verifica e instala atualizações de $($cfg.nome) a partir de github.com/$($cfg.repo)" -Force | Out-Null
        Escrever-Log 'Tarefa registrada (diária + logon).'
    } catch {
        # Sem permissão para gatilho de logon: mantém só a verificação diária.
        Register-ScheduledTask -TaskName $tarefaNome -TaskPath $tarefaPasta -Action $acao -Trigger $diario -Settings $ajustes -Force | Out-Null
        Escrever-Log "Tarefa registrada só diária ($($_.Exception.Message))."
    }
}

function Remover-Tarefa {
    Get-ScheduledTask -TaskPath $tarefaPasta -TaskName $tarefaNome -ErrorAction SilentlyContinue | Unregister-ScheduledTask -Confirm:$false
    Escrever-Log 'Tarefa removida.'
}

function Consultar-Release {
    $cabecalho = @{ 'User-Agent' = "atualizador-$($cfg.app_id)"; 'Accept' = 'application/vnd.github+json' }
    # Token efêmero do runner: somente na prova de consulta em CI. Nunca é gravado nem usado no PC do usuário.
    if ($SomenteVerificar -and $env:GITHUB_ACTIONS -eq 'true' -and $env:GH_TOKEN) { $cabecalho['Authorization'] = "Bearer $env:GH_TOKEN" }
    try {
        return Invoke-RestMethod -Uri "https://api.github.com/repos/$($cfg.repo)/releases/latest" -Headers $cabecalho -TimeoutSec 30
    } catch {
        $codigo = $null
        try { $codigo = [int]$_.Exception.Response.StatusCode } catch {}
        if ($codigo -eq 404) { return $null }
        throw
    }
}

function Atualizar {
    $instalada = Versao-Instalada
    $release = Consultar-Release
    if ($null -eq $release) {
        Escrever-Log "Sem release publicada em $($cfg.repo)."
        if ($SomenteVerificar) { Emitir @{ instalada = "$instalada"; disponivel = $null; atualizar = $false; estado = 'sem_release' } }
        else { Perguntar "Ainda não há versão publicada para $($cfg.nome)." | Out-Null }
        return 0
    }
    if ($release.draft -or $release.prerelease) { throw 'A Release não é estável; nada foi alterado.' }
    $disponivel = Converter-Versao ([string]$release.tag_name)
    $atualizar = $disponivel -gt $instalada
    if ($SomenteVerificar) {
        Emitir @{ instalada = "$instalada"; disponivel = "$disponivel"; atualizar = $atualizar; estado = 'ok' }
        return 0
    }
    if (-not $atualizar) {
        Escrever-Log "Em dia ($instalada; publicada $disponivel)."
        Perguntar "$($cfg.nome) $instalada já é a versão mais recente." | Out-Null
        return 0
    }

    $abertos = @(Programa-Aberto)
    if ($abertos.Count -gt 0) {
        if ($Silencioso) { Escrever-Log "Nova versão $disponivel, mas o programa está aberto; fica para a próxima verificação."; return 0 }
        $r = Perguntar "Nova versão $disponivel disponível (instalada: $instalada).`n`n$($cfg.nome) está aberto. Salve seu trabalho: o programa será fechado para atualizar.`n`nAtualizar agora?" 'Question' 'YesNo'
        if ($r -ne 'Yes') { Escrever-Log 'Usuário adiou.'; return 0 }
        # Fechamento normal (como clicar no X). Nunca força: processo que continuar rodando
        # (ex.: cálculo em andamento) cancela a atualização.
        foreach ($p in $abertos) { try { if ($p.MainWindowHandle -ne [IntPtr]::Zero) { [void]$p.CloseMainWindow() } } catch {} }
        for ($i = 0; $i -lt 30 -and @(Programa-Aberto).Count -gt 0; $i++) { Start-Sleep -Seconds 1 }
        $restantes = @(Programa-Aberto)
        if ($restantes.Count -gt 0) {
            $lista = ($restantes | ForEach-Object { $_.ProcessName } | Sort-Object -Unique) -join ', '
            Escrever-Log "Cancelado: processos ainda abertos ($lista)."
            Perguntar "Não atualizei: ainda há processos de $($cfg.nome) rodando ($lista).`nFeche o programa (ou aguarde o processamento terminar) e use 'Verificar atualizações' de novo." 'Warning' | Out-Null
            return 0
        }
    } elseif (-not $Silencioso) {
        $r = Perguntar "Nova versão $disponivel disponível (instalada: $instalada).`n`nAtualizar agora?" 'Question' 'YesNo'
        if ($r -ne 'Yes') { Escrever-Log 'Usuário adiou.'; return 0 }
    }

    $ativoSetup = Validar-Asset $release $cfg.instalador
    $ativoHash = Validar-Asset $release 'SHA256.txt'

    $temp = Join-Path $env:TEMP ("atualizacao-{0}-{1}" -f $cfg.pasta, [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path $temp | Out-Null
    try {
        $setup = Join-Path $temp $cfg.instalador
        $hashArq = Join-Path $temp 'SHA256.txt'
        Invoke-WebRequest -Uri $ativoHash.browser_download_url -OutFile $hashArq -UseBasicParsing -TimeoutSec 60
        Invoke-WebRequest -Uri $ativoSetup.browser_download_url -OutFile $setup -UseBasicParsing -TimeoutSec 1800
        if ((Get-Item -LiteralPath $setup).Length -ne [long]$ativoSetup.size -or (Get-Item -LiteralPath $hashArq).Length -ne [long]$ativoHash.size) { throw 'Tamanho de asset divergente.' }
        $obtido = Validar-SHA256 $setup $hashArq $cfg.instalador
        Escrever-Log "SHA-256 verificado: $obtido."

        # O programa pode ter sido reaberto enquanto o download estava em andamento.
        if (@(Programa-Aberto).Count -gt 0) {
            Escrever-Log 'Cancelado: programa reaberto durante o download.'
            Perguntar 'O programa foi reaberto. Feche-o para tentar atualizar novamente.' 'Warning' | Out-Null
            return 0
        }
        $logSetup = Join-Path $pastaDados ("setup-{0}.log" -f $disponivel)
        $argumentos = @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-', ('/LOG="{0}"' -f $logSetup))
        $argumentos += '/NOCLOSEAPPLICATIONS'
        Escrever-Log "Instalando $instalada -> $disponivel"
        $p = Start-Process -FilePath $setup -ArgumentList $argumentos -Wait -PassThru
        if ($p.ExitCode -ne 0) { throw "Instalador retornou $($p.ExitCode). Veja $logSetup" }
        $registro = Get-ItemProperty -LiteralPath $chaveRegistro
        if ((Converter-Versao ([string]$registro.DisplayVersion)) -ne $disponivel) { throw 'O instalador encerrou sem registrar a versão esperada.' }
        if (-not (Test-Path -LiteralPath (Join-Path $pastaApp $cfg.executavel) -PathType Leaf)) { throw 'Executável não encontrado após a atualização.' }
        Escrever-Log "Atualizado para $disponivel."
        if (-not $Silencioso) {
            Perguntar "$($cfg.nome) atualizado para $disponivel." | Out-Null
            $exe = Join-Path $pastaApp $cfg.executavel
            if ($abertos.Count -gt 0 -and (Test-Path $exe)) { Start-Process -FilePath $exe -WorkingDirectory $pastaApp }
        }
        return 0
    } finally {
        Remove-Item -LiteralPath $temp -Recurse -Force -ErrorAction SilentlyContinue
    }
}

$trava = $null
$possuiTrava = $false
try {
    # O setup disparado por Atualizar chama -Registrar/-Remover em outro processo.
    # O ciclo de vida da tarefa não pode ser bloqueado pela própria trava do update.
    if ($Registrar) { Registrar-Tarefa; exit 0 }
    if ($Remover) { Remover-Tarefa; exit 0 }
    $trava = New-Object System.Threading.Mutex($false, "Local\Atualizador.$($cfg.app_id)")
    try { $possuiTrava = $trava.WaitOne(0) }
    catch [System.Threading.AbandonedMutexException] { $possuiTrava = $true }
    if (-not $possuiTrava) {
        Escrever-Log 'Outra verificação/atualização em andamento.'
        if ($SomenteVerificar) {
            Emitir @{ instalada = $null; disponivel = $null; atualizar = $false; estado = 'ocupado' }
            exit 4
        }
        Perguntar 'Já existe uma atualização ou verificação em andamento.' | Out-Null
        exit 0
    }
    exit (Atualizar)
} catch {
    Escrever-Log "ERRO: $($_.Exception.Message)"
    if ($SomenteVerificar) {
        Emitir @{ instalada = $null; disponivel = $null; atualizar = $false; estado = 'erro'; erro = $_.Exception.Message }
        exit 3
    }
    Perguntar "Não foi possível atualizar:`n$($_.Exception.Message)" 'Error' | Out-Null
    exit 1
} finally {
    if ($possuiTrava) { $trava.ReleaseMutex() }
    if ($null -ne $trava) { $trava.Dispose() }
}
