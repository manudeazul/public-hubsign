Param(
    [string]$ClientId = "95694fac-867c-4e5c-bfa3-74cad2b8d366",
    [string]$ClientSecret = "1e580d79-f98d-46f2-9bf5-0dccc74a66f7",
    [string]$RedirectUri = "http://localhost:8000/hubspot/oauth/callback",
    [string]$ClicksignToken = "9c44749b-f945-4218-a85a-f8ed1bb34d82"
)

Write-Host "=== HubSign runner ==="

# 1) Definir variáveis de ambiente para esta sessão
$env:HUBSPOT_CLIENT_ID   = $ClientId
$env:HUBSPOT_CLIENT_SECRET = $ClientSecret
$env:HUBSPOT_REDIRECT_URI  = $RedirectUri
$env:CLICKSIGN_TOKEN     = $ClicksignToken

Write-Host ">> HUBSPOT_CLIENT_ID: $ClientId"
Write-Host ">> HUBSPOT_REDIRECT_URI: $RedirectUri"

# 2) Verificar se Python 3.11 existe
Write-Host "Verificando Python 3.11..."
py -3.11 --version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Python 3.11 não encontrado."
    Write-Host "Instale com: choco install python --version=3.11.6 -y"
    exit 1
}

# 3) Criar venv .venv311 se ainda não existir
if (-not (Test-Path ".venv311")) {
    Write-Host "Criando venv .venv311 com Python 3.11..."
    py -3.11 -m venv .venv311
} else {
    Write-Host "Usando venv existente .venv311"
}

# 4) Ativar venv
Write-Host "Ativando venv..."
& ".\.venv311\Scripts\Activate.ps1"

# 5) Instalar dependências
Write-Host "Instalando dependências (requirements.txt)..."
pip install --upgrade pip
pip install -r requirements.txt

# 6) Subir a API Flask em background
Write-Host "Subindo API Flask (main.py)..."
$pythonExe = ".\.venv311\Scripts\python.exe"
$apiProcess = Start-Process -FilePath $pythonExe -ArgumentList "main.py" -WorkingDirectory (Get-Location) -PassThru

Write-Host "API rodando com PID $($apiProcess.Id)"

# 7) Esperar alguns segundos para a API subir
Start-Sleep -Seconds 5

# 8) Abrir navegador na rota de instalação do OAuth
$installUrl = "http://localhost:8000/hubspot/oauth/install"
Write-Host "Abrindo navegador em $installUrl ..."
Start-Process $installUrl

Write-Host "✅ Pronto! Complete a autorização no HubSpot."
Write-Host "Quando terminar, a API já pode receber chamadas em /hubspot/clicksign/create-contract."
