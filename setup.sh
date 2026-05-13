#!/bin/bash

# =============================================================================
# SETUP AUTOMÁTICO - Sistema de Auditoría PLC
# =============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🤖 === SETUP AUTOMÁTICO - PLC AUDIT SYSTEM ==="
echo ""

GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

# Portable sed -i (macOS requires '', Linux requires no argument)
sedi() {
    if sed --version 2>/dev/null | grep -q GNU; then
        sed -i "$@"
    else
        sed -i '' "$@"
    fi
}

# 1. Prerequisitos
echo -e "${BLUE}1️⃣  Verificando prerequisitos...${NC}"

if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 no está instalado"
    exit 1
fi
echo "✅ Python $(python3 --version)"

if ! command -v psql &> /dev/null; then
    echo "⚠️  PostgreSQL no está instalado (para desarrollo usa Docker)"
fi

if ! command -v docker &> /dev/null; then
    echo "⚠️  Docker no está instalado (recomendado)"
fi

if ! command -v npm &> /dev/null; then
    echo "⚠️  npm no está instalado (necesario para el dashboard)"
fi

# 2. Entorno virtual
echo ""
echo -e "${BLUE}2️⃣  Creando entorno virtual Python...${NC}"
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Entorno virtual creado"
else
    echo "✅ Entorno virtual ya existe"
fi

source venv/bin/activate

# 3. Dependencias Python
echo ""
echo -e "${BLUE}3️⃣  Instalando dependencias Python...${NC}"
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt
echo "✅ Dependencias Python instaladas"

# 4. Variables de entorno
echo ""
echo -e "${BLUE}4️⃣  Configurando variables de entorno...${NC}"

# Generate a secure API key
GENERATED_API_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")

if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        sedi "s/^API_KEY=.*/API_KEY=$GENERATED_API_KEY/" .env
    else
        cat > .env << EOF
# Base de datos PostgreSQL
DB_HOST=localhost
DB_NAME=plc_audit
DB_USER=postgres
DB_PASSWORD=password
DB_PORT=5432

# Conexión PLC
PLC_HOST=192.168.1.100
PLC_PORT=502

# API
API_HOST=0.0.0.0
API_PORT=5001
DEBUG=False

# Seguridad
API_KEY=$GENERATED_API_KEY

# Modo demo (sin PLC real)
DEMO_MODE=True
EOF
    fi
    echo "✅ Archivo .env creado (edita con tus valores)"
    echo "🔑 API Key generada: $GENERATED_API_KEY"
else
    echo "✅ Archivo .env ya existe"
    GENERATED_API_KEY=$(grep "^API_KEY=" .env | cut -d '=' -f2)
fi

# 5. Base de datos (opcional)
echo ""
echo -e "${BLUE}5️⃣  Base de datos${NC}"
read -p "¿Deseas iniciar PostgreSQL con Docker? (s/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Ss]$ ]]; then
    if ! command -v docker &> /dev/null; then
        echo "❌ Docker no está disponible"
    else
        DB_PORT=5432
        if lsof -i :5432 > /dev/null 2>&1; then
            echo "⚠️  Puerto 5432 ocupado, usando 5433..."
            DB_PORT=5433
        fi

        docker rm -f plc-audit-db > /dev/null 2>&1 || true

        docker run -d \
          --name plc-audit-db \
          -e POSTGRES_DB=plc_audit \
          -e POSTGRES_USER=postgres \
          -e POSTGRES_PASSWORD=password \
          -p "$DB_PORT":5432 \
          postgres:16-alpine > /dev/null

        sedi "s/^DB_PORT=.*/DB_PORT=$DB_PORT/" .env
        echo "✅ PostgreSQL iniciado en localhost:$DB_PORT"
        echo "✅ .env actualizado con DB_PORT=$DB_PORT"
        sleep 2
    fi
fi

# 6. Dashboard React (opcional)
echo ""
echo -e "${BLUE}6️⃣  Dashboard React${NC}"
read -p "¿Deseas instalar dependencias del dashboard? (s/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Ss]$ ]]; then
    if ! command -v npm &> /dev/null; then
        echo "❌ npm no está instalado"
    elif [ -d "dashboard" ] && [ -f "dashboard/package.json" ]; then
        cd dashboard
        npm install --ignore-scripts
        # Set the API key in dashboard/.env
        echo "VITE_API_KEY=$GENERATED_API_KEY" > .env
        cd "$SCRIPT_DIR"
        echo "✅ Dependencias del dashboard instaladas"
        echo "✅ dashboard/.env configurado con VITE_API_KEY"
    else
        echo "⚠️  Carpeta dashboard/ no encontrada. Ejecuta primero: npm create vite@latest dashboard -- --template react"
    fi
fi

# Resumen
API_PORT=$(grep "^API_PORT=" .env | cut -d '=' -f2)
API_PORT=${API_PORT:-5001}

echo ""
echo -e "${GREEN}=================================${NC}"
echo -e "${GREEN}✅ SETUP COMPLETADO${NC}"
echo -e "${GREEN}=================================${NC}"
echo ""
echo "Próximos pasos:"
echo ""
echo "1️⃣  Revisar configuración:"
echo "   nano .env"
echo ""
echo "2️⃣  Iniciar API:"
echo "   source venv/bin/activate && python api_plc_audit.py"
echo ""
echo "3️⃣  Iniciar dashboard (en otra terminal):"
echo "   cd dashboard && npm run dev"
echo ""
echo "4️⃣  Verificar salud:"
echo "   curl http://localhost:$API_PORT/api/health"
echo ""
echo "5️⃣  Ver demo:"
echo "   python test_plc_simulator.py"
echo ""
echo "📚 Documentación: cat README.md"
echo ""
