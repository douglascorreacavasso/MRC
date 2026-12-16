#requires -Version 5.1
# Executa as funções reais extraídas da AST, sem executar a inicialização do atualizador.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$e=$null;$tokens=$null
$ast=[System.Management.Automation.Language.Parser]::ParseFile((Join-Path $PSScriptRoot 'atualizador.ps1'),[ref]$tokens,[ref]$e)
if($e.Count){throw ($e|Out-String)}
foreach($nome in @('Converter-Versao','Validar-Asset','Validar-SHA256')){
    $n=@($ast.FindAll({param($x) $x -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $x.Name -eq $nome},$true))
    if($n.Count -ne 1){throw "Função ausente/duplicada: $nome"}
    . ([scriptblock]::Create($n[0].Extent.Text))
}
function Rejeitar([scriptblock]$Acao,[string]$Rotulo){
    $rejeitado=$false
    try { & $Acao | Out-Null } catch {$rejeitado=$true}
    if(!$rejeitado){throw "Entrada indevida aceita: $Rotulo"}
    Write-Host "OK rejeitado: $Rotulo"
}
if((Converter-Versao 'v2.4.24-windows') -ne [version]'2.4.24' -or (Converter-Versao '1.0.1') -ne [version]'1.0.1'){throw 'Versões estáveis válidas recusadas'}
foreach($v in @('v2.0.0-alpha.8','v2.0.0-rc.1','1.2','1.2.3.4','01.2.3','1.2.3+build','10000.2.3')){
    Rejeitar {Converter-Versao $v} $v
}
$cfg=[pscustomobject]@{repo='douglascorreacavasso/Exemplo'}
$nome='Exemplo-Setup-Windows-x64.exe'
$url="https://github.com/$($cfg.repo)/releases/download/v1.0.1/$nome"
$a=[pscustomobject]@{name=$nome;browser_download_url=$url;size=7}
$rel=[pscustomobject]@{tag_name='v1.0.1';assets=@($a)}
if((Validar-Asset $rel $nome).browser_download_url -ne $url){throw 'Asset oficial recusado'}
$a.browser_download_url='https://example.org/setup.exe'
Rejeitar {Validar-Asset $rel $nome} 'URL externa'
$a.browser_download_url=$url
$rel.assets=@($a,$a)
Rejeitar {Validar-Asset $rel $nome} 'asset duplicado'
$rel.assets=@()
Rejeitar {Validar-Asset $rel $nome} 'asset ausente'
$temp=Join-Path ([IO.Path]::GetTempPath()) ('updater-test-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $temp|Out-Null
try{
    $exe=Join-Path $temp $nome
    $lista=Join-Path $temp 'SHA256.txt'
    Set-Content $exe 'fixture' -Encoding ascii
    $hash=(Get-FileHash $exe -Algorithm SHA256).Hash.ToLowerInvariant()
    Set-Content $lista "$hash  $nome" -Encoding ascii
    if((Validar-SHA256 $exe $lista $nome) -ne $hash){throw 'Hash válido recusado'}
    Set-Content $lista "$hash  outro.exe" -Encoding ascii
    Rejeitar {Validar-SHA256 $exe $lista $nome} 'hash para outro nome'
    Set-Content $lista @("$hash  $nome","$hash  $nome") -Encoding ascii
    Rejeitar {Validar-SHA256 $exe $lista $nome} 'hash duplicado'
    Set-Content $lista "$hash  $nome" -Encoding ascii
    Set-Content $exe 'adulterado' -Encoding ascii
    Rejeitar {Validar-SHA256 $exe $lista $nome} 'arquivo alterado'
}finally{Remove-Item $temp -Recurse -Force}
Write-Host 'PASS: funções reais do atualizador — versões, assets e SHA256.'
exit 0
