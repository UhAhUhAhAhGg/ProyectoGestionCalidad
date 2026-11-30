# Jenkins: integración continua de TicketGo

TicketGo no genera un ejecutable de escritorio: es una aplicación de microservicios. El **"ejecutable"** son las **imágenes Docker** de los 5 servicios, que el pipeline construye con los `Dockerfile` del repositorio, y el **ambiente destino** es **localhost (QA)**, donde el pipeline instala la aplicación con `docker compose`.

El pipeline está definido en el archivo [`Jenkinsfile`](../../Jenkinsfile) de la raíz del repositorio y usa los scripts de la carpeta [`jenkins/`](../../jenkins/).

---

## 1. Qué hace el pipeline

| # | Etapa | Qué hace |
|---|---|---|
| 1 | **Checkout** | Descarga el código del repositorio |
| 2 | **Preparar entorno** | Crea `.env` a partir de `.env.example` (si no existe), crea la carpeta `reportes/` y verifica Docker |
| 3 | **Pruebas unitarias** | Crea un entorno Python (`.venv_ci`), instala dependencias y ejecuta las **75 pruebas unitarias** (`pytest`). Publica el resultado en **Test Result** |
| 4 | **Construir ejecutable** | `docker compose build`: construye las imágenes de los 5 servicios y registra la hora de inicio y fin en `reportes/imagenes_construidas.txt` |
| 5 | **Limpiar despliegue anterior** | Baja el despliegue previo, elimina contenedores con el mismo nombre y borra la caché del frontend (`frontend/.next`) |
| 6 | **Desplegar en localhost (QA)** | `docker compose up -d`: instala la aplicación en el ambiente destino y agrega al reporte la lista de imágenes y su fecha de creación registrada por Docker (UTC) |
| 7 | **Esperar servicios** | Espera a que respondan los 5 servicios (`jenkins/esperar_servicio.ps1`) |
| 8 | **Cargar datos de prueba** | Ejecuta los seeds: roles, usuarios de prueba y categorías |
| 9 | **Verificar aplicación** | Prueba de humo (`jenkins/prueba_humo.ps1`): frontend responde, login real de un comprador y Swagger disponible |

Si fallan las pruebas unitarias, la construcción o la verificación, el pipeline se detiene y termina en **FAILURE**.

Al final se archivan como artefactos `docker-compose.yml` y la carpeta `reportes/` (reporte JUnit de las pruebas y lista de imágenes construidas).

---

## 2. Requisitos de la máquina donde se instala Jenkins

| Requisito | Detalle |
|---|---|
| **Windows 10/11** | El `Jenkinsfile` usa comandos `bat` y PowerShell |
| **Java 21** (recomendado) o 17 | Requisito de Jenkins LTS. Ej.: *Eclipse Temurin 21* (adoptium.net) |
| **Jenkins LTS** para Windows | Instalador `.msi` desde jenkins.io/download |
| **Docker Desktop** | Iniciado y con Docker Compose v2 (`docker compose`) |
| **Python 3.10+** | Disponible como `python` en el `PATH` (para las pruebas unitarias) |
| **Git** | Para que Jenkins descargue el repositorio |
| **Internet** | `docker compose build` descarga las imágenes base (`python:3.11-slim`, `node:20-slim`) y `pip` instala dependencias |
| **Puertos libres** | 8080 (Jenkins), 3000 (frontend), 8000–8003 (APIs), 5432–5435 (bases de datos) |

---

## 3. Instalar Jenkins

1. Instalar **Java 21**.
2. Ejecutar el instalador de **Jenkins LTS** (`.msi`):
   - **Cuenta del servicio:** elegir **"Run service as local or domain user"** e ingresar **el usuario y la contraseña de Windows** de la persona que tiene Docker Desktop. ⚠️ Con la cuenta por defecto (LocalSystem) Jenkins **no** tendrá acceso a Docker Desktop ni a Python.
   - **Puerto:** `8080`.
   - **Java:** seleccionar la carpeta de Java 21.
3. Abrir **http://localhost:8080**, pegar la contraseña inicial (el asistente indica la ruta, normalmente `C:\ProgramData\Jenkins\.jenkins\secrets\initialAdminPassword`).
4. Elegir **"Install suggested plugins"** (incluye **Git**, **Pipeline** y **JUnit**) y crear el usuario administrador.

---

## 4. Crear el job

1. **New Item** → nombre: `TicketGo-CI` → tipo **Pipeline** → **OK**.
2. En la sección **Pipeline**:
   - **Definition:** `Pipeline script from SCM`
   - **SCM:** `Git`
   - **Repository URL:** URL del repositorio en GitHub.
   - **Credentials:** si el repositorio es privado, agregar usuario de GitHub + *Personal Access Token* (GitHub → Settings → Developer settings → Personal access tokens).
   - **Branch Specifier:** `*/main`
   - **Script Path:** `Jenkinsfile`
3. **Save**.

---

## 5. Ejecutar el job

1. Abrir **Docker Desktop** y esperar a que esté listo.
2. En el job: **Build with Parameters** → dejar marcado **`EJECUTAR_PRUEBAS_UNITARIAS`** → **Build**.
   - La primera ejecución tarda más (descarga y construye las imágenes).
3. Al terminar debe mostrar **SUCCESS**. Revisar:
   - **Console Output:** construcción de imágenes, despliegue y la prueba de humo con `Prueba de humo EXITOSA`.
   - **Test Result:** **75 pruebas**, 0 fallidas.
   - **Artifacts:** `reportes/pruebas_unitarias.xml` y `reportes/imagenes_construidas.txt`.
4. La aplicación queda instalada en el ambiente destino:
   - Frontend: http://localhost:3000
   - API (Swagger): http://localhost:8000/api/v1/schema/swagger-ui/
   - `docker compose ps` (desde el workspace del job) muestra los 9 contenedores activos.

> La evaluación revisa **las 5 últimas ejecuciones**: ejecutar el job al menos **5 veces** y verificar que las últimas terminen en **SUCCESS**.

---

## 6. Importante

- **El pipeline reemplaza el TicketGo que se haya levantado a mano.** La etapa *Limpiar despliegue anterior* elimina los contenedores con nombre fijo (`frontend`, `service_auth`, etc.) y despliega con el proyecto Docker `ticketgo_qa`, que usa **bases de datos propias y vacías**; los seeds crean solo las cuentas de prueba y categorías (no eventos ni compras).
- **Datos de prueba creados por los seeds:** `admin@ticketproject.com`, `admin2@ticketproject.com`, `promotor@ticketproject.com`, `comprador@ticketproject.com` (ver el README principal).
- **Para detener el ambiente QA**, desde el workspace del job: `docker compose -p ticketgo_qa down`.

---

## 7. Solución de problemas

| Síntoma en la consola | Causa | Solución |
|---|---|---|
| `'docker' no se reconoce...` o error de conexión con Docker | Jenkins corre con una cuenta sin acceso a Docker, o Docker Desktop está cerrado | Configurar el servicio Jenkins con el usuario de Windows (Servicios → Jenkins → Propiedades → Iniciar sesión) y abrir Docker Desktop |
| `'python' no se reconoce...` | Python no está en el `PATH` de la cuenta del servicio | Instalar Python para ese usuario y marcar "Add to PATH"; o desmarcar `EJECUTAR_PRUEBAS_UNITARIAS` temporalmente |
| `no such host` en `docker compose build` | Sin Internet / DNS | Revisar la conexión o reiniciar Docker Desktop |
| `[ERROR] ... no respondió en 300 segundos` | Un servicio no arrancó | Ver `docker compose logs` al final de la consola |
| `Frontend respondió 404` | Caché de Next.js desactualizada | El pipeline ya borra `frontend/.next`; volver a ejecutar el job |
| `port is already allocated` | Otro programa usa 3000/8000–8003/5432–5435 | Detener ese programa o el TicketGo levantado a mano con otro nombre de proyecto |

---

## 8. Evidencias para la entrega

Capturas reales de la máquina que ejecuta Jenkins:

- Jenkins funcionando en http://localhost:8080.
- Configuración del job (Pipeline script from SCM → repositorio y `Jenkinsfile`).
- **Historial con las 5 últimas ejecuciones** en verde (**SUCCESS**).
- **Stage View** con todas las etapas completadas.
- **Test Result** con las **75 pruebas** exitosas.
- **Console Output** mostrando la construcción de imágenes (`docker compose build`), el despliegue (`docker compose up -d`) y `Prueba de humo EXITOSA`.
- La aplicación abierta en http://localhost:3000 y `docker compose ps` con los contenedores activos (ambiente destino).
