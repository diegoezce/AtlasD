# 🎯 GUÍA - Trabajar con Claude Code

## ¿Qué es Claude Code?

Claude Code es una herramienta que te permite:
- ✅ Escribir y editar código en la terminal
- ✅ Ejecutar comandos bash/shell
- ✅ Debuggear en tiempo real
- ✅ Hacer cambios rápidos sin IDE pesado
- ✅ Versionar con Git

---

## 🚀 Quick Start - 3 Opciones

### Opción 1: Terminal + VS Code (MEJOR)

```bash
# 1. Descargar proyecto
git clone https://github.com/tuusuario/plc-audit-system.git
cd plc-audit-system

# 2. Abrir en VS Code
code .

# 3. Abrir terminal integrada (Ctrl + `)
make install
make run

# 4. En otra terminal:
make test
```

### Opción 2: Terminal Sola (Claude Code)

```bash
# 1. Descargar proyecto
curl -O https://github.com/tuusuario/plc-audit-system/archive/main.zip
unzip main.zip
cd plc-audit-system

# 2. Instalar
bash setup.sh

# 3. Ver archivos
ls -la

# 4. Editar directamente
nano api_plc_audit.py

# 5. Ejecutar
python api_plc_audit.py
```

### Opción 3: Docker (MÁS FÁCIL)

```bash
# Un comando para todo
docker-compose up -d

# Verificar
docker-compose logs -f

# Para en cualquier momento
docker-compose down
```

---

## 📝 Editar Código en Terminal

### Ver archivo

```bash
# Ver completo
cat plc_audit_system.py

# Ver con números de línea
cat -n plc_audit_system.py

# Ver solo primeras líneas
head -20 api_plc_audit.py

# Ver últimas líneas
tail -20 api_plc_audit.py

# Buscar en archivo
grep "def " plc_audit_system.py
grep "temperatura" api_plc_audit.py
```

### Editar archivo

```bash
# Editor fácil (recomendado)
nano api_plc_audit.py

# Editor avanzado (si sabes vim)
vim api_plc_audit.py

# Reemplazar texto en archivo
sed -i 's/localhost/192.168.1.100/g' .env
```

### Cambios rápidos

```bash
# Agregar línea al final
echo "print('nuevo')" >> api_plc_audit.py

# Reemplazar en todas partes
sed -i 's/PLC_HOST/NEW_HOST/g' *.py

# Ver diferencias
diff plc_audit_system.py plc_audit_system.py.bak
```

---

## 🔄 Flujo de Trabajo en Claude Code

### 1. Mirar estructura

```bash
tree -L 2 -I '__pycache__'
# O si no tienes tree:
find . -type f -name "*.py" | head -20
```

### 2. Entender el código

```bash
# Ver funciones principales
grep "def " plc_audit_system.py | head -20

# Ver clases
grep "^class " plc_audit_system.py

# Ver imports
head -50 api_plc_audit.py | grep import
```

### 3. Hacer cambios

```bash
# Ejemplo: Cambiar intervalo de captura de 5 a 10 segundos
sed -i 's/capture_interval = 5/capture_interval = 10/g' plc_audit_system.py

# Ver cambio
grep "capture_interval" plc_audit_system.py
```

### 4. Probar cambios

```bash
# Verificar sintaxis
python -m py_compile api_plc_audit.py

# Ejecutar
python api_plc_audit.py

# Ver logs
tail -f /tmp/plc_audit.log
```

### 5. Confirmar con Git

```bash
# Ver cambios
git diff

# Agregar archivos
git add .

# Commit
git commit -m "feat: cambiar intervalo de captura a 10s"

# Push
git push origin main
```

---

## 🎮 Comandos Útiles en Terminal

### Información del Sistema

```bash
# Ver Python
python --version
which python

# Ver dependencias instaladas
pip list | grep -E "flask|psycopg2|pymodbus"

# Verificar puertos en uso
lsof -i :5000    # API
lsof -i :5432    # BD
lsof -i :3000    # Dashboard

# Matar proceso en puerto
kill -9 $(lsof -t -i :5000)
```

### Trabajar con BD

```bash
# Conectar a PostgreSQL
psql -h localhost -U postgres -d plc_audit

# Ver tablas
psql -h localhost -U postgres -d plc_audit -c "\dt"

# Query rápida
psql -h localhost -U postgres -d plc_audit -c "SELECT COUNT(*) FROM audit_logs;"

# Backup
pg_dump -h localhost -U postgres plc_audit > backup.sql

# Restaurar
psql -h localhost -U postgres plc_audit < backup.sql
```

### Monitoreo en Tiempo Real

```bash
# Ver logs de API
tail -f logs/api.log

# Ver logs de Docker
docker-compose logs -f api

# Monitorear recursos
watch -n 1 'docker stats plc-audit-api'

# Ver requests HTTP
curl -v http://localhost:5000/api/health

# Usar jq para parsear JSON
curl -s http://localhost:5000/api/dashboard | jq '.variables'
```

---

## 🐛 Debuggear en Claude Code

### Verificar Errores

```bash
# Ejecutar con debug verbose
DEBUG=1 python api_plc_audit.py

# Ver stack trace completo
python -c "from plc_audit_system import *; engine = AuditEngine(...)"

# Validar JSON
python -m json.tool archivo.json
```

### Pruebas Rápidas

```bash
# Probar conexión a BD
python -c "import psycopg2; psycopg2.connect('dbname=plc_audit user=postgres password=password')"

# Probar conexión a PLC
python -c "from plc_audit_system import ModbusConnector; plc = ModbusConnector('192.168.1.100'); plc.connect()"

# Listar variables del PLC
python test_plc_simulator.py
```

---

## 📊 Workflow Recomendado

### Sesión típica de trabajo

```bash
# 1. Abrir terminal
cd plc-audit-system

# 2. Ver cambios pendientes
git status
git diff

# 3. Crear rama para trabajo
git checkout -b feature/nueva-variable

# 4. Editar código
nano api_plc_audit.py
# Agregaste una variable llamada "presion"

# 5. Probar
make test
# ✅ Demo funciona

# 6. Validar
python -m py_compile api_plc_audit.py
# ✅ Sintaxis OK

# 7. Hacer commit
git add .
git commit -m "feat: agregar variable presion"

# 8. Push
git push origin feature/nueva-variable

# 9. Abrir Pull Request (en GitHub)
# https://github.com/tuusuario/plc-audit-system/pull/new/feature/nueva-variable
```

---

## 🔧 Configurar Claude Code

### Variables de entorno para Claude Code

```bash
# Crear archivo .env local
cat > .env << EOF
DB_HOST=localhost
DB_PORT=5432
DB_NAME=plc_audit
DB_USER=postgres
DB_PASSWORD=password
PLC_HOST=192.168.1.100
PLC_PORT=502
API_PORT=5000
DEBUG=False
EOF

# Verificar
cat .env
```

### Alias útiles (agregar a ~/.bashrc o ~/.zshrc)

```bash
# Agregar estas líneas
alias plc='cd ~/plc-audit-system && source venv/bin/activate'
alias api='python api_plc_audit.py'
alias db='psql -h localhost -U postgres -d plc_audit'
alias test='python test_plc_simulator.py'
alias docker-start='docker-compose up -d'
alias docker-stop='docker-compose down'

# Usar así:
plc      # Te lleva a carpeta + activa venv
api      # Inicia API
db       # Abre PostgreSQL
```

---

## 📱 Usar Claude Code desde móvil

Si accedes desde Claude app en móvil:

```bash
# Comando simple para verificar estado
curl http://localhost:5000/api/health

# Ver logs remotos (si server está en red)
ssh usuario@192.168.1.100 'docker-compose logs -f api'
```

---

## 🎯 Checklist Diario

```bash
# Al empezar sesión:
[ ] git pull origin main              # Actualizar código
[ ] make status                       # Ver estado
[ ] make health                       # Verificar API
[ ] tail -f logs/api.log             # Ver logs

# Al hacer cambios:
[ ] nano archivo.py                  # Editar
[ ] python -m py_compile archivo.py  # Validar sintaxis
[ ] make test                        # Probar
[ ] git diff                         # Ver cambios

# Al terminar:
[ ] git add .
[ ] git commit -m "mensaje"
[ ] git push
[ ] make docker-stop                 # Si usaste containers
```

---

## 🆘 Problemas Comunes

| Problema | Solución |
|----------|----------|
| `No such file` | `ls -la` para verificar archivo existe |
| `Permission denied` | `chmod +x setup.sh` para ejecutable |
| `Port already in use` | `lsof -i :5000` y `kill -9 <PID>` |
| `Connection refused` | `docker-compose up -d` para BD |
| `ModuleNotFoundError` | `pip install -r requirements.txt` |
| `Syntax error` | `python -m py_compile archivo.py` |

---

## 🎓 Próximo Nivel

Cuando te sientas cómodo:

```bash
# Crear tests automáticos
pytest test_plc_simulator.py

# Usar git hooks
echo 'make lint' > .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit

# CI/CD con GitHub Actions
# Crear archivo .github/workflows/test.yml

# Logging centralizado
docker run -d -p 5601:5601 docker.elastic.co/kibana/kibana:latest
```

---

## 📚 Recursos

- **Terminal commands**: `man bash`
- **Python debugging**: `python -m pdb api_plc_audit.py`
- **Git**: `git help`
- **Docker**: `docker --help`

---

**¡Ya estás listo para trabajar con Claude Code!** 🎉

Si necesitas ayuda:
```bash
# Ver todos los comandos disponibles
make help

# Ver documentación
cat README.md | less
```
