# Lists the models your LiteLLM key can use. PowerShell version of getModels.sh.
# Run it from the folder that holds your .env file (copy .env.template to .env first).
# Works in Windows PowerShell 5.1 and PowerShell 7.

$ErrorActionPreference = 'Stop'

# Ensure your local environment parameters load
$envFile = '.env'
if (-not (Test-Path -LiteralPath $envFile -PathType Leaf)) {
    [Console]::Error.WriteLine("Error: $envFile file not found.")
    exit 1
}

# Reads NAME=value lines like a shell would: blank lines and # comments are
# skipped, "export " is allowed, and one pair of surrounding quotes is removed.
foreach ($line in Get-Content -LiteralPath $envFile) {
    $line = $line.Trim()
    if ($line -eq '' -or $line.StartsWith('#')) { continue }
    if ($line -match '^export\s+') { $line = $line -replace '^export\s+', '' }
    $equals = $line.IndexOf('=')
    if ($equals -lt 1) { continue }
    $name = $line.Substring(0, $equals).Trim()
    $value = $line.Substring($equals + 1).Trim()
    if ($value -match '^"(.*)"' -or $value -match "^'(.*)'") { $value = $Matches[1] }
    else { $value = $value -replace '\s+#.*$', '' }   # a trailing comment on an unquoted value
    Set-Item -Path "Env:$name" -Value $value
}

if (-not $env:LITELLM_BASE_URL -or -not $env:LITELLM_API_KEY) {
    [Console]::Error.WriteLine("Error: LITELLM_BASE_URL and LITELLM_API_KEY must be set in $envFile.")
    exit 1
}

# Windows PowerShell 5.1 may not offer TLS 1.2 by default.
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }

$url = "$($env:LITELLM_BASE_URL.TrimEnd('/'))/v1/models"
$headers = @{ Authorization = "Bearer $($env:LITELLM_API_KEY)"; 'Content-Type' = 'application/json' }

$failed = $false
try {
    $response = (Invoke-WebRequest -Uri $url -Headers $headers -TimeoutSec 15 -UseBasicParsing -Method Get).Content
    # Without a text content type, PowerShell returns raw bytes.
    if ($response -is [byte[]]) { $response = [System.Text.Encoding]::UTF8.GetString($response) }
}
catch {
    # Like curl --fail-with-body: show what the server said.
    $failed = $true
    $response = $_.ErrorDetails.Message
    if (-not $response) { $response = $_.Exception.Message }
}

"GET $url"
'RESPONSE:'
'-------------------------------------------'
$response
if ($failed) { exit 1 }
