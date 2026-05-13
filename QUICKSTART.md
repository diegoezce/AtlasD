# ⚡ INICIO RÁPIDO - 5 MINUTOS

Todo lo que necesitás para empezar **AHORA MISMO**.

---

## 🎯 TL;DR (Muy Largo; No Leo)

**Opción 1: Docker (1 minuto)**
```bash
docker-compose up -d
# ✅ Todo listo en http://localhost:5000
```

**Opción 2: Manual (5 minutos)**
```bash
bash setup.sh
make run
# ✅ API en http://localhost:5000
```

---

## 📦 Qué hay en esta carpeta

```
├── plc_audit_system.py      ← Motor principal (850 líneas)
├── api_plc_audit.py         ← API REST (400 líneas)
├── dashboard.jsx            ← Frontend React (500 líneas)
├── requirements.txt         ← Dependencias
├── docker-compose.yml       ← Deploy rápido
├── setup.sh                 ← Instalación automática
├── Makefile                 ← Comandos rápidos
│
├── README.md                ← Documentación completa
├── DEVELOPMENT.md           ← Guía para desarrolladores
├── CLAUDE_CODE.md           ← Cómo usar Claude Code
│
└── test_plc_simulator.py    ← Demo interactiva
```

---

## 🚀 Opción 1: Docker (RECOMENDADO - 30 segundos)

```bash
# Copiar archivos
git clone https://github.com/tuusuario/plc-audit-system.git
cd plc-audit-system

# Iniciar todo
docker-compose up -d

# Verificar
curl http://localhost:5000/api/health

# Ver logs
docker-compose logs -f

# Para en cualquier momento
docker-compose down
```

**¿Qué se inicia?**
- ✅ API en `http://localhost:5000`
- ✅ PostgreSQL en `localhost:5432`
- ✅ pgAdmin en `http://localhost:5050` (usuario: admin@example.com / password: admin)

---

## 🛠️ Opción 2: Manual (5 minutos)

### Paso 1: Requisitos
```bash
# Verificar
python3 --version    # Debe ser 3.9+
psql --version       # PostgreSQL 12+
```

### Paso 2: Instalar
```bash
# Clonar
git clone https://github.com/tuusuario/plc-audit-system.git
cd plc-audit-system

# Instalación automática (recomendado)
bash setup.sh

# O manual:
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

### Paso 3: Configurar BD
```bash
# Crear base de datos
psql -U postgres -c "CREATE DATABASE plc_audit;"

# Editar .env con tus credenciales
nano .env  # Cambiar: DB_PASSWORD, PLC_HOST

# Inicializar esquema
python api_plc_audit.py  # Crea tablas automáticamente
```

### Paso 4: Ejecutar
```bash
# Terminal 1: API
python api_plc_audit.py
# ✅ Escucha en http://localhost:5000

# Terminal 2: Demo
python test_plc_simulator.py
```

---

## 🎮 Primeros Comandos

### Verificar que funciona

```bash
# Health check
curl http://localhost:5000/api/health

# Dashboard (necesita API Key)
curl -H "X-API-Key: sk-default-key-change-in-production" \
  http://localhost:5000/api/dashboard | jq

# Ver variables
curl -H "X-API-Key: sk-..." http://localhost:5000/api/variables | jq
```

### Usar Makefile (más fácil)

```bash
# Ver ayuda
make help

# Instalar todo
make install

# Iniciar API
make run

# Ejecutar demo
make test

# Iniciar Docker
make docker

# Ver logs
make docker-logs
```

---

## 📊 Verificar que funciona

### Dashboard

1. Abre navegador: `http://localhost:3000` (si tienes React)
   - O accede a endpoints directo: `http://localhost:5000/api/dashboard`

2. Debería ver:
   - Variables monitoreadas (temperatura, velocidad, etc)
   - Alertas recientes
   - Gráficos en tiempo real

### Terminal

```bash
# Ver si API responde
curl http://localhost:5000/api/health
# Debe retornar: {"status": "ok", ...}

# Ver base de datos
psql -h localhost -U postgres -d plc_audit -c "SELECT * FROM plc_variables;"

# Ver logs
tail -f /tmp/plc_audit.log
```

---

## 🔧 Configurar tu PLC

### En `.env`

```bash
# Para Modbus TCP
PLC_HOST=192.168.1.100    # IP de tu PLC
PLC_PORT=502               # Puerto Modbus

# Para OPC-UA (comentar Modbus)
# PLC_ENDPOINT=opc.tcp://192.168.1.100:4840
```

### Registrar variables

En `api_plc_audit.py`, función `init_system()`:

```python
variables = [
    PLCVariable(
        name="temperatura",
        address="holding:100",    # Dirección Modbus
        data_type="FLOAT",
        unit="°C",
        min_value=20,
        max_value=300
    ),
    # Agregar más...
]
```

Guardar y reiniciar API.

---

## ⚡ Cambios Rápidos Sin Reiniciar

### Cambiar intervalo de captura

```bash
# En .env
CAPTURE_INTERVAL=10  # Segundos (default: 5)

# O via API (próximamente)
```

### Ver y editar en vivo

```bash
# Editar archivo
nano api_plc_audit.py

# Con debug=True, Flask auto-recarga
# (editar api_plc_audit.py, línea final)
if __name__ == '__main__':
    app.run(debug=True)

# Guardar → actualizar navegador → cambios aplicados
```

---

## 📱 Acceder desde otra máquina

```bash
# En la máquina servidor
# 1. Editar .env
API_HOST=0.0.0.0  # Escuchar en todas las interfaces

# 2. Reiniciar
python api_plc_audit.py

# 3. Desde otra máquina
curl http://IP_SERVIDOR:5000/api/health
```

---

## 🧪 Probar sin PLC Real

```bash
# Usar PLC simulado
python test_plc_simulator.py

# Genera datos ficticios
# - Temperatura: 20-300°C
# - Velocidad: 0-3000 RPM
# - Contador de piezas: incrementa
# - Estados ON/OFF
```

---

## 🆘 Si algo no funciona

### Error: Connection refused (BD)

```bash
# Iniciar PostgreSQL
docker run -d -p 5432:5432 \
  -e POSTGRES_PASSWORD=password \
  postgres:16-alpine

# O Docker Compose
docker-compose up -d postgres
```

### Error: Port 5000 already in use

```bash
# Ver qué usa puerto 5000
lsof -i :5000

# Matar proceso
kill -9 <PID>

# O cambiar puerto en .env
API_PORT=5001
```

### Error: ModuleNotFoundError

```bash
# Reinstalar dependencias
pip install -r requirements.txt

# O en venv
source venv/bin/activate
pip install -r requirements.txt
```

### BD sin datos

```bash
# Inicializar esquema
python -c "from plc_audit_system import DatabaseManager; db = DatabaseManager(); db.connect(); db.init_schema()"

# O usar Docker
docker-compose exec postgres psql -U postgres -d plc_audit -c "
CREATE TABLE IF NOT EXISTS plc_variables (...);
"
```

---

## 📚 Documentación Completa

- **README.md** - Guía completa (200 líneas)
- **DEVELOPMENT.md** - Para programadores
- **CLAUDE_CODE.md** - Cómo usar Claude Code
- **Makefile** - Todos los comandos

Ver:
```bash
cat README.md | less
```

---

## 🎯 Próximos Pasos

### 1️⃣ Ahora

```bash
make docker      # O: docker-compose up -d
curl http://localhost:5000/api/health
```

### 2️⃣ Luego

```bash
# Editar .env con tu PLC
nano .env
# Cambiar: PLC_HOST, PLC_PORT

# Registrar variables
nano api_plc_audit.py
# Agregar en init_system()
```

### 3️⃣ Testing

```bash
python test_plc_simulator.py   # Ver datos
curl http://localhost:5000/api/dashboard  # Ver dashboard
```

### 4️⃣ Producción

```bash
# Ver guía de seguridad en README.md
# - Cambiar contraseñas
# - Habilitar HTTPS
# - Backups automáticos
# - Monitoring
```

---

## 🎓 Próximo Nivel

Cuando quieras profundizar:

```bash
# Leer código
less plc_audit_system.py

# Agregar features
# - Notificaciones por email
# - Integraciones Slack
# - Machine learning
# - Mobile app

# Ver DEVELOPMENT.md para workflow
```

---

## 💬 Preguntas Frecuentes

**P: ¿Necesito un PLC real para empezar?**
R: No, usa `test_plc_simulator.py` para probar todo.

**P: ¿Funciona con mi PLC?**
R: Si soporta Modbus TCP u OPC-UA, sí. (Siemens, AB, Mitsubishi, etc)

**P: ¿Cuánto cuesta?**
R: Es open source (MIT License). Libre para usar, modificar, vender.

**P: ¿Puedo agregar más máquinas?**
R: Sí, escalable a 100+ máquinas. Ver README.md

**P: ¿Y la seguridad?**
R: Auditoría completa, API key, logs inmutables. Listo para ISO 27001.

---

## 📞 Soporte

```bash
# Ver logs detallados
docker-compose logs -f api

# Debug activado
DEBUG=True python api_plc_audit.py

# Conectar a BD directamente
psql -h localhost -U postgres -d plc_audit

# Ver requests HTTP
curl -v http://localhost:5000/api/health
```

---

## ✅ Checklist Inicial

- [ ] Docker o Python 3.9+ instalado
- [ ] Archivos descargados
- [ ] `docker-compose up -d` O `bash setup.sh`
- [ ] `curl http://localhost:5000/api/health` retorna OK
- [ ] `python test_plc_simulator.py` genera datos
- [ ] `.env` configurado con tu PLC
- [ ] Variables registradas en `init_system()`
- [ ] BD con datos

---

**¡LISTO! Ya estás corriendo.** 🚀

Próximo paso: Abrir `README.md` para guía completa.

```bash
cat README.md
```
