# Espera hasta que una URL responda (cualquier código HTTP cuenta como "servicio arriba").
param(
    [Parameter(Mandatory = $true)][string]$Url,
    [string]$Nombre = "servicio",
    [int]$TimeoutSeg = 240
)

$limite = (Get-Date).AddSeconds($TimeoutSeg)
Write-Host "Esperando a $Nombre en $Url (máximo $TimeoutSeg s)..."

while ((Get-Date) -lt $limite) {
    try {
        $respuesta = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 5
        Write-Host "[OK] $Nombre responde (HTTP $($respuesta.StatusCode))"
        exit 0
    }
    catch {
        # Un 404/405/500 también significa que el servidor ya está escuchando
        if ($_.Exception.Response) {
            $codigo = [int]$_.Exception.Response.StatusCode
            Write-Host "[OK] $Nombre responde (HTTP $codigo)"
            exit 0
        }
    }
    Start-Sleep -Seconds 5
}

Write-Host "[ERROR] $Nombre no respondió en $TimeoutSeg segundos: $Url"
exit 1
