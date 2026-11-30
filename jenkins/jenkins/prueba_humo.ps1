# Prueba de humo: comprueba que el despliegue en localhost quedó funcional.
$ErrorActionPreference = "Stop"
$fallos = 0

# 1) Frontend sirve la página principal
try {
    $front = Invoke-WebRequest -Uri "http://localhost:3000" -UseBasicParsing -TimeoutSec 90
    if ($front.StatusCode -eq 200) { Write-Host "[OK] Frontend responde 200 en http://localhost:3000" }
    else { Write-Host "[ERROR] Frontend respondió $($front.StatusCode)"; $fallos++ }
}
catch { Write-Host "[ERROR] Frontend no disponible: $($_.Exception.Message)"; $fallos++ }

# 2) Login real contra la API con el usuario creado por los seeds
try {
    $cuerpo = @{ email = "comprador@ticketproject.com"; password = "Comprador1234!" } | ConvertTo-Json
    $login = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/v1/users/login/" `
        -ContentType "application/json" -Body $cuerpo -TimeoutSec 30
    if ($login.access) { Write-Host "[OK] Login de Comprador correcto: la API entregó el token de acceso" }
    else { Write-Host "[ERROR] El login no devolvió token"; $fallos++ }
}
catch { Write-Host "[ERROR] Login falló: $($_.Exception.Message)"; $fallos++ }

# 3) Documentación de la API disponible
try {
    $swagger = Invoke-WebRequest -Uri "http://localhost:8000/api/v1/schema/swagger-ui/" -UseBasicParsing -TimeoutSec 30
    Write-Host "[OK] Swagger disponible (HTTP $($swagger.StatusCode))"
}
catch { Write-Host "[ERROR] Swagger no disponible: $($_.Exception.Message)"; $fallos++ }

if ($fallos -gt 0) { Write-Host "Prueba de humo FALLIDA ($fallos error(es))"; exit 1 }
Write-Host "Prueba de humo EXITOSA: la aplicación está funcional en localhost"
exit 0
