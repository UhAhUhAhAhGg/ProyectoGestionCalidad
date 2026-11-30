// ============================================================================
// Pipeline CI/CD de TicketGo (Jenkins en Windows + Docker Desktop)
//   1. Construye el "ejecutable": las imágenes Docker de los 5 servicios
//   2. Lo instala en el ambiente destino QA/DEV: localhost (docker compose up)
//   3. Verifica que la aplicación quedó funcionando
// ============================================================================
pipeline {
    agent any

    options {
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    parameters {
        booleanParam(
            name: 'EJECUTAR_PRUEBAS_UNITARIAS',
            defaultValue: true,
            description: 'Ejecuta pytest (requiere Python en el PATH de Jenkins). Desmarcar si no está disponible.'
        )
    }

    environment {
        // Nombre propio del proyecto Docker: separa volúmenes/redes del stack que se levanta a mano
        COMPOSE_PROJECT_NAME = 'ticketgo_qa'
        URL_FRONTEND = 'http://localhost:3000'
        URL_AUTH     = 'http://localhost:8000'
        URL_PERFILES = 'http://localhost:8001'
        URL_EVENTOS  = 'http://localhost:8002'
        URL_COLA     = 'http://localhost:8003'
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Preparar entorno') {
            steps {
                bat 'if not exist .env copy .env.example .env'
                bat 'if not exist reportes mkdir reportes'
                bat 'docker --version'
                bat 'docker compose version'
            }
        }

        stage('Pruebas unitarias') {
            when { expression { params.EJECUTAR_PRUEBAS_UNITARIAS } }
            steps {
                bat 'python -m venv .venv_ci'
                bat '.venv_ci\\Scripts\\python -m pip install -q -r pruebas_unitarias\\requirements-test.txt'
                bat '.venv_ci\\Scripts\\python -m pytest --junitxml=reportes\\pruebas_unitarias.xml'
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reportes/pruebas_unitarias.xml'
                }
            }
        }

        stage('Construir ejecutable (imágenes Docker)') {
            steps {
                script {
                    def buildStartedAt = new Date().format('yyyy-MM-dd HH:mm:ss z')
                    try {
                        bat 'docker compose build'
                    } finally {
                        def buildFinishedAt = new Date().format('yyyy-MM-dd HH:mm:ss z')
                        writeFile(
                            file: 'reportes/imagenes_construidas.txt',
                            text: "Inicio de construccion (hora Jenkins): ${buildStartedAt}\r\n" +
                                "Fin de construccion (hora Jenkins): ${buildFinishedAt}\r\n"
                        )
                    }
                }
            }
        }

        stage('Limpiar despliegue anterior') {
            steps {
                bat 'docker compose down --remove-orphans'
                // Los contenedores tienen nombre fijo: si quedaron de una ejecución manual, se eliminan
                bat 'docker rm -f auth_db profiles_db events_db queue_db service_auth service_profiles service_events service_queue frontend 2>nul & exit /b 0'
                // La caché de Next.js (frontend/.next) queda en el workspace entre builds y, si se
                // desactualiza, el frontend responde 404 en todas las páginas: se borra antes de desplegar
                bat 'if exist frontend\\.next rmdir /s /q frontend\\.next'
            }
        }

        stage('Desplegar en localhost (QA)') {
            steps {
                bat 'docker compose up -d'
                script {
                    def images = bat(script: '@docker compose images', returnStdout: true).trim()
                    def imageIds = bat(script: '@docker compose images --quiet', returnStdout: true)
                        .trim()
                        .readLines()
                        .unique()
                    def imageCreationTimes = imageIds.collect { imageId ->
                        bat(
                            script: "@docker image inspect --format \"{{.RepoTags}} | Creada (UTC): {{.Created}}\" ${imageId}",
                            returnStdout: true
                        ).trim()
                    }
                    def report = readFile('reportes/imagenes_construidas.txt')
                    report += "\r\nImagenes desplegadas:\r\n${images}\r\n" +
                        "Fechas de creacion registradas por Docker (UTC):\r\n" +
                        "${imageCreationTimes.join('\r\n')}\r\n"
                    writeFile(file: 'reportes/imagenes_construidas.txt', text: report)
                }
            }
        }

        stage('Esperar servicios') {
            steps {
                bat 'powershell -NoProfile -ExecutionPolicy Bypass -File jenkins\\esperar_servicio.ps1 -Url %URL_AUTH%/api/v1/schema/ -Nombre service-auth -TimeoutSeg 300'
                bat 'powershell -NoProfile -ExecutionPolicy Bypass -File jenkins\\esperar_servicio.ps1 -Url %URL_PERFILES%/ -Nombre service-profiles -TimeoutSeg 300'
                bat 'powershell -NoProfile -ExecutionPolicy Bypass -File jenkins\\esperar_servicio.ps1 -Url %URL_EVENTOS%/ -Nombre service-events -TimeoutSeg 300'
                bat 'powershell -NoProfile -ExecutionPolicy Bypass -File jenkins\\esperar_servicio.ps1 -Url %URL_COLA%/ -Nombre service-queue -TimeoutSeg 300'
                bat 'powershell -NoProfile -ExecutionPolicy Bypass -File jenkins\\esperar_servicio.ps1 -Url %URL_FRONTEND%/ -Nombre frontend -TimeoutSeg 300'
            }
        }

        stage('Cargar datos de prueba (seeds)') {
            steps {
                // El orden importa: primero el rol SuperAdmin y luego los usuarios
                bat 'docker compose exec -T service-auth python seed_superadmin_role.py'
                bat 'docker compose exec -T service-auth python seed_users.py'
                bat 'docker compose exec -T service-events python seed_categories.py'
            }
        }

        stage('Verificar aplicación (prueba de humo)') {
            steps {
                bat 'powershell -NoProfile -ExecutionPolicy Bypass -File jenkins\\prueba_humo.ps1'
            }
        }
    }

    post {
        always {
            bat 'docker compose ps'
            archiveArtifacts artifacts: 'docker-compose.yml, reportes/**', allowEmptyArchive: true
        }
        success {
            echo 'Despliegue correcto. Frontend: http://localhost:3000  |  API: http://localhost:8000/api/v1/schema/swagger-ui/'
        }
        failure {
            echo 'El pipeline falló. Se muestran los últimos logs de los contenedores.'
            bat 'docker compose logs --tail=80'
        }
    }
}
