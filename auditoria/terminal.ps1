# Auditoria de terminal do NexusGeo IA (kit criado na F0, plano v3).
#
# Roda os passos obrigatorios de uma fase e grava o relatorio em
# auditoria/relatorios/AAAA-MM-DD-<fase>.json e .md.
#
# Uso:
#   powershell -ExecutionPolicy Bypass -File .\auditoria\terminal.ps1 -Fase f1
#   powershell -ExecutionPolicy Bypass -File .\auditoria\terminal.ps1 -Fase f0 -ComOllama
#   powershell -ExecutionPolicy Bypass -File .\auditoria\terminal.ps1 -Fase f1 -ComOllama -Benchmark

param(
    [string]$Fase = "f0",
    [switch]$ComOllama,
    [switch]$Benchmark,
    [string]$Saida = ""
)

$ErrorActionPreference = "Continue"

$Raiz = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Raiz ".venv\Scripts\python.exe"
$PastaRelatorios = Join-Path $Raiz "auditoria\relatorios"
New-Item -ItemType Directory -Force -Path $PastaRelatorios | Out-Null

if (-not (Test-Path $Python)) {
    Write-Host "ERRO: Python do .venv nao encontrado em $Python" -ForegroundColor Red
    exit 1
}

# Banco e dados temporarios: nenhuma execucao toca o banco real.
$BaseTemporaria = Join-Path $env:TEMP ("nexusgeo_auditoria_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $BaseTemporaria | Out-Null
$env:ASSISTENTE_DATA_DIR = $BaseTemporaria
$env:NEXUSGEO_DB_PATH = Join-Path $BaseTemporaria "nexusgeoia.db"
$env:NEXUSGEO_TEST_MODE = "1"

$Etapas = New-Object System.Collections.ArrayList

function Invocar-Etapa {
    param([string]$Nome, [scriptblock]$Acao)

    Write-Host ""
    Write-Host ("== " + $Nome + " ==") -ForegroundColor Cyan
    $inicio = Get-Date
    $codigo = 0

    try {
        & $Acao
        $codigo = $LASTEXITCODE
        if ($null -eq $codigo) { $codigo = 0 }
    } catch {
        Write-Host $_.Exception.Message -ForegroundColor Red
        $codigo = 1
    }

    $duracao = ((Get-Date) - $inicio).TotalSeconds
    $ok = ($codigo -eq 0)

    [void]$Etapas.Add([pscustomobject]@{
        nome = $Nome
        duracao_s = [math]::Round($duracao, 1)
        codigo = $codigo
        ok = $ok
    })

    if (-not $ok) { Write-Host ("FALHOU: " + $Nome) -ForegroundColor Red }
    else { Write-Host ("OK: " + $Nome + " (" + [math]::Round($duracao, 1) + " s)") -ForegroundColor Green }

    return $ok
}

$Falhas = 0

if (-not (Invocar-Etapa "Testes offline (pytest)" {
    & $Python -m pytest -q
})) { $Falhas++ }

if (-not (Invocar-Etapa "Lint (ruff F, E9, B)" {
    & $Python -m ruff check --select F,E9,B .
})) { $Falhas++ }

if (-not (Invocar-Etapa "Dataset e guarda do banco" {
    & $Python -m finetuning.auditoria
})) { $Falhas++ }

$ArquivoLatencia = ""

if ($ComOllama) {
    $ArquivoLatencia = Join-Path $PastaRelatorios ((Get-Date -Format "yyyy-MM-dd") + "-" + $Fase + "-latencia.json")

    if (-not (Invocar-Etapa "Latencia com Ollama" {
        & $Python (Join-Path $Raiz "auditoria\medir_latencia.py") --repetir 3 --fase $Fase --saida $ArquivoLatencia
    })) { $Falhas++ }
}

if ($Benchmark) {
    if (-not (Invocar-Etapa "Benchmark comportamental" {
        & $Python -m finetuning.benchmark --preditor ollama
    })) { $Falhas++ }
}

$Agora = Get-Date
$Relatorio = [pscustomobject]@{
    fase = $Fase
    gerado_em = $Agora.ToString("yyyy-MM-dd HH:mm:ss")
    python = (& $Python --version)
    com_ollama = [bool]$ComOllama
    com_benchmark = [bool]$Benchmark
    banco = $env:NEXUSGEO_DB_PATH
    etapas = $Etapas
    falhas = $Falhas
    latencia = $ArquivoLatencia
}

if ($Saida -eq "") {
    $Saida = Join-Path $PastaRelatorios ($Agora.ToString("yyyy-MM-dd") + "-" + $Fase + ".json")
}

$Relatorio | ConvertTo-Json -Depth 6 | Set-Content -Path $Saida -Encoding UTF8

$Linhas = New-Object System.Collections.ArrayList
[void]$Linhas.Add("# Auditoria de terminal - fase " + $Fase)
[void]$Linhas.Add("")
[void]$Linhas.Add("- Gerado em: " + $Relatorio.gerado_em)
[void]$Linhas.Add("- Python: " + $Relatorio.python)
[void]$Linhas.Add("- Banco temporario: " + $Relatorio.banco)
[void]$Linhas.Add("- Com Ollama: " + $Relatorio.com_ollama)
[void]$Linhas.Add("")
[void]$Linhas.Add("| Etapa | Duracao | Codigo | Situacao |")
[void]$Linhas.Add("| --- | --- | --- | --- |")

foreach ($etapa in $Etapas) {
    $situacao = "ok"
    if (-not $etapa.ok) { $situacao = "falhou" }
    [void]$Linhas.Add("| " + $etapa.nome + " | " + $etapa.duracao_s + " s | " + $etapa.codigo + " | " + $situacao + " |")
}

if ($ArquivoLatencia -ne "") {
    [void]$Linhas.Add("")
    [void]$Linhas.Add("Latencia detalhada: " + $ArquivoLatencia)
}

$ArquivoMd = [System.IO.Path]::ChangeExtension($Saida, ".md")
$Linhas -join "`n" | Set-Content -Path $ArquivoMd -Encoding UTF8

Write-Host ""
Write-Host ("Relatorio: " + $Saida)
Write-Host ("Resumo:    " + $ArquivoMd)

if ($Falhas -gt 0) {
    Write-Host ("FALHAS: " + $Falhas) -ForegroundColor Red
    exit 1
}

Write-Host "Todas as etapas passaram." -ForegroundColor Green
exit 0
