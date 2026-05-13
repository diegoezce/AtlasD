# =============================================================================
# MAKEFILE - PLC Audit System
# =============================================================================
# Uso: make [comando]
#
# Ejemplo:
#   make install    # Instala todo
#   make run        # Inicia API en desarrollo
#   make docker     # Inicia con Docker
#   make test       # Ejecuta tests

.PHONY: help install run docker docker-logs docker-stop clean test lint format db-init db-reset

# Variables
PYTHON := python3
VENV := venv
ACTIVATE := . $(VENV)/bin/activate

help:
	@echo "╔════════════════════════════════════════════════════════════════╗"
	@echo "║         PLC AUDIT SYSTEM - COMANDOS DISPONIBLES                 ║"
	@echo "╚════════════════════════════════════════════════════════════════╝"
	@echo ""
	@echo "INSTALACIÓN:"
	@echo "  make setup          Instala todo (Python + dependencias)"
	@echo "  make install        Solo instala dependencias"
	@echo ""
	@echo "DESARROLLO:"
	@echo "  make run            Inicia API (desarrollo)"
	@echo "  make test           Ejecuta demo/tests"
	@echo "  make lint           Verifica código"
	@echo "  make format         Formatea código"
	@echo ""
	@echo "DOCKER:"
	@echo "  make docker         Inicia con Docker Compose"
	@echo "  make docker-logs    Ver logs del contenedor"
	@echo "  make docker-stop    Detiene contenedores"
	@echo ""
	@echo "BASE DE DATOS:"
	@echo "  make db-init        Inicializa esquema"
	@echo "  make db-reset       Borra todo y reinicia"
	@echo "  make db-shell       Abre shell de PostgreSQL"
	@echo ""
	@echo "LIMPIEZA:"
	@echo "  make clean          Elimina archivos temporales"
	@echo ""

# ============================================================================
# INSTALACIÓN
# ============================================================================

setup:
	@echo "🔧 Setup automático..."
	@bash setup.sh

install:
	@echo "📦 Instalando dependencias Python..."
	@if [ ! -d "$(VENV)" ]; then \
		$(PYTHON) -m venv $(VENV); \
		echo "✅ Entorno virtual creado"; \
	fi
	@$(ACTIVATE) && pip install --upgrade pip > /dev/null
	@$(ACTIVATE) && pip install -r requirements.txt
	@echo "✅ Dependencias instaladas"
	@if [ ! -f ".env" ]; then \
		cp .env.example .env; \
		echo "📝 Creado .env (edita con tus valores)"; \
	fi

# ============================================================================
# DESARROLLO
# ============================================================================

run:
	@echo "🚀 Iniciando API en desarrollo..."
	@$(ACTIVATE) && python api_plc_audit.py

run-daemon:
	@echo "🚀 Iniciando API en background..."
	@$(ACTIVATE) && python api_plc_audit.py &
	@echo "API corriendo en http://localhost:5000"

test:
	@echo "🧪 Ejecutando demo del sistema..."
	@$(ACTIVATE) && python test_plc_simulator.py

lint:
	@echo "🔍 Verificando código Python..."
	@$(ACTIVATE) && pylint plc_audit_system.py api_plc_audit.py || true
	@echo "✅ Linting completado"

format:
	@echo "🎨 Formateando código..."
	@$(ACTIVATE) && black plc_audit_system.py api_plc_audit.py
	@echo "✅ Código formateado"

# ============================================================================
# DOCKER
# ============================================================================

docker:
	@echo "🐳 Iniciando con Docker Compose..."
	@docker-compose up -d
	@echo "✅ Servicios iniciados:"
	@echo "   - API: http://localhost:5000"
	@echo "   - pgAdmin: http://localhost:5050"
	@docker-compose ps

docker-logs:
	@docker-compose logs -f

docker-stop:
	@echo "⛔ Deteniendo contenedores..."
	@docker-compose down
	@echo "✅ Contenedores detenidos"

docker-clean:
	@echo "🗑️  Limpiando volúmenes de Docker..."
	@docker-compose down -v
	@echo "✅ Volúmenes eliminados"

# ============================================================================
# BASE DE DATOS
# ============================================================================

db-init:
	@echo "🗄️  Inicializando esquema de BD..."
	@$(ACTIVATE) && python -c "from plc_audit_system import DatabaseManager; db = DatabaseManager('localhost', 'plc_audit', 'postgres', 'password'); db.connect(); db.init_schema(); print('✅ Esquema creado')"

db-shell:
	@echo "🔌 Conectando a PostgreSQL..."
	@psql -h localhost -U postgres -d plc_audit

db-reset:
	@echo "⚠️  Borrando TODA la base de datos..."
	@read -p "¿Seguro? (s/n) " -n 1 -r; \
	if [ "$$REPLY" = "s" ] || [ "$$REPLY" = "S" ]; then \
		psql -h localhost -U postgres -d plc_audit -c "DROP TABLE IF EXISTS alerts CASCADE; DROP TABLE IF EXISTS audit_logs CASCADE; DROP TABLE IF EXISTS production_data CASCADE; DROP TABLE IF EXISTS machine_states CASCADE; DROP TABLE IF EXISTS variable_history CASCADE; DROP TABLE IF EXISTS plc_variables CASCADE; DROP TABLE IF EXISTS config CASCADE;" && \
		echo "✅ Tablas eliminadas"; \
		make db-init; \
	else \
		echo "Cancelado"; \
	fi

db-backup:
	@echo "💾 Haciendo backup de BD..."
	@mkdir -p backups
	@pg_dump -h localhost -U postgres plc_audit > backups/backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "✅ Backup creado en backups/"

db-restore:
	@echo "📥 Restaurando BD..."
	@read -p "Ingresa archivo de backup: " backup_file; \
	psql -h localhost -U postgres -d plc_audit < $$backup_file
	@echo "✅ BD restaurada"

# ============================================================================
# VERIFICACIÓN
# ============================================================================

health:
	@echo "🏥 Verificando salud del sistema..."
	@curl -s -H "X-API-Key: sk-default-key-change-in-production" \
		http://localhost:5000/api/health | jq .
	@echo "✅ API respondiendo"

status:
	@echo "📊 Estado del sistema:"
	@echo ""
	@echo "Servicios Docker:"
	@docker-compose ps 2>/dev/null || echo "  (Docker no disponible)"
	@echo ""
	@echo "Base de datos:"
	@pg_isready -h localhost 2>/dev/null || echo "  (PostgreSQL no disponible)"
	@echo ""
	@echo "API:"
	@curl -s http://localhost:5000/api/health > /dev/null && echo "  ✅ Disponible (localhost:5000)" || echo "  ❌ No disponible"

# ============================================================================
# LIMPIEZA
# ============================================================================

clean:
	@echo "🗑️  Limpiando archivos temporales..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@find . -type f -name ".DS_Store" -delete
	@echo "✅ Limpieza completada"

clean-venv:
	@echo "🗑️  Eliminando entorno virtual..."
	@rm -rf $(VENV)
	@echo "✅ Entorno virtual eliminado"

clean-all: clean clean-venv docker-clean
	@echo "✅ Limpieza total completada"

# ============================================================================
# UTILIDADES
# ============================================================================

docs:
	@echo "📚 Documentación:"
	@echo ""
	@echo "  README.md          - Guía completa"
	@echo "  DEVELOPMENT.md     - Guía de desarrollo"
	@echo "  .env.example       - Configuración"
	@echo ""
	@echo "Abre con: cat README.md"

logs:
	@tail -f /tmp/plc_audit.log 2>/dev/null || echo "Sin logs aún"

version:
	@echo "PLC Audit System v1.0"
	@echo "Python: $$($(PYTHON) --version)"
	@echo "Docker: $$(docker --version 2>/dev/null || echo 'No instalado')"

# ============================================================================
# DESARROLLO RÁPIDO
# ============================================================================

dev:
	@echo "🔄 Iniciando en modo desarrollo..."
	@echo "Terminal 1: make run"
	@echo "Terminal 2: make db-logs"
	@echo "Terminal 3: make test"

todo:
	@echo "📋 Tareas pendientes:"
	@grep -r "TODO\|FIXME\|XXX" --include="*.py" --include="*.jsx" . || echo "Sin TODOs"

# ============================================================================
# DEFAULT
# ============================================================================

.DEFAULT_GOAL := help
