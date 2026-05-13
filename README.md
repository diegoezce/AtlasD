# 🤖 Sistema de Control y Auditoría para Robots PLC

**Solución enterprise-grade para monitoreo, control y auditoría en tiempo real de máquinas industriales.**

Diseñado para **Industria 4.0**, compatible con Siemens, Allen-Bradley, Mitsubishi y cualquier PLC con Modbus/OPC-UA.

---

## 📋 Características Principales

✅ **Captura de datos en tiempo real**
- Variables de proceso (temperatura, presión, velocidad)
- Estados de máquinas (encendido/apagado, alarmas)
- Datos de producción (contadores, ciclos)

✅ **Auditoría completa y trazabilidad**
- Registro inmutable de todos los cambios
- Quién, qué, cuándo, por qué, dónde
- Cumplimiento normativo (ISO 27001, GDPR)

✅ **Alertas inteligentes**
- Rangos de valores configurable
- Cambios de estado
- Fallos de comunicación
- Alertas de mantenimiento preventivo

✅ **Dashboard profesional**
- Visualización en tiempo real
- Gráficos históricos (Recharts)
- Control remoto seguro
- Reconocimiento de alertas

✅ **Base de datos relacional**
- PostgreSQL con índices optimizados
- Series temporales eficientes
- Reportes y análisis
- Exportación de datos

✅ **API REST completa**
- 20+ endpoints documentados
- Autenticación con API Key
- CORS habilitado
- Documentación automática

---

## 🚀 Instalación Rápida

### Opción 1: Docker Compose (Recomendado)

```bash
# Clonar o descargar los archivos
git clone https://github.com/tuusuario/plc-audit-system.git
cd plc-audit-system

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tus valores (PLC_HOST, contraseñas, etc)

# Iniciar sistema
docker-compose up -d

# Verificar salud
curl http://localhost:5000/api/health
```

El sistema estará disponible en:
- **API**: http://localhost:5000
- **pgAdmin**: http://localhost:5050
- **Dashboard**: http://localhost:3000 (si lo despliegas)

---

### Opción 2: Instalación Manual

#### 1. Requisitos
- Python 3.9+
- PostgreSQL 12+
- Node.js 16+ (para dashboard)

#### 2. Instalar dependencias Python

```bash
# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# Instalar paquetes
pip install -r requirements.txt
```

#### 3. Crear base de datos

```bash
# Conectar a PostgreSQL
psql -U postgres

# Crear base de datos
CREATE DATABASE plc_audit;
CREATE USER plc_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE plc_audit TO plc_user;
```

#### 4. Configurar variables de entorno

```bash
cp .env.example .env
# Editar .env con tus valores
```

#### 5. Iniciar API

```bash
python api_plc_audit.py
```

#### 6. Dashboard (React)

```bash
# En carpeta frontend
npm install
npm start
```

---

## 🔧 Configuración

### Variables de Entorno (.env)

```bash
# Base de datos
DB_HOST=localhost
DB_PORT=5432
DB_NAME=plc_audit
DB_USER=postgres
DB_PASSWORD=your_secure_password

# PLC - Modbus TCP
PLC_HOST=192.168.1.100
PLC_PORT=502

# PLC - OPC-UA (alternativa)
# PLC_ENDPOINT=opc.tcp://192.168.1.100:4840

# API
API_HOST=0.0.0.0
API_PORT=5000
API_KEY=sk-your-secure-api-key
DEBUG=False
```

### Registrar Variables del PLC

En `api_plc_audit.py`, función `init_system()`:

```python
variables = [
    PLCVariable(
        name="temperatura_horno",
        address="holding:100",      # Dirección Modbus
        data_type="FLOAT",
        value=0,
        unit="°C",
        min_value=20,
        max_value=300
    ),
    # Agregar más...
]
```

**Direcciones Modbus:**
- `coil:0` - Bobina digital
- `holding:100` - Registro holding
- `input:50` - Registro de entrada

---

## 📡 API REST - Endpoints

### Autenticación
Todos los endpoints requieren header:
```
X-API-Key: sk-your-secure-api-key
```

### Health Check
```bash
GET /api/health
```

### Dashboard
```bash
GET /api/dashboard
# Retorna estado completo del sistema
```

### Variables
```bash
# Listar todas
GET /api/variables

# Histórico de variable (últimas 24h)
GET /api/variables/{var_name}/history?hours=24

# Estadísticas
GET /api/variables/{var_name}/stats?hours=24

# Escribir variable (AUDITORÍA)
POST /api/variables/{var_name}/write
{
  "value": 250,
  "user": "operador_1",
  "reason": "Ajuste de temperatura para lote 5432"
}
```

### Alertas
```bash
# Listar alertas
GET /api/alerts?limit=50&unacknowledged=false

# Resumen de alertas
GET /api/alerts/summary

# Reconocer alerta
POST /api/alerts/{alert_id}/acknowledge
{
  "user": "operador_1"
}
```

### Reportes
```bash
# Reporte diario
GET /api/reports/daily

# Reporte de turno
GET /api/reports/shift?shift=1&date=2024-01-15
```

### Configuración
```bash
# Ver intervalo de captura
GET /api/config/capture-interval

# Cambiar intervalo
POST /api/config/capture-interval
{
  "interval": 5
}
```

---

## 📊 Dashboard React

### Características

- **Monitoreo en tiempo real**: Actualización cada 5 segundos
- **Gráficos históricos**: Líneas interactivas (recharts)
- **Estadísticas**: Min, Max, Promedio
- **Control remoto**: Escribir valores con auditoría
- **Alertas**: Tabla con severidad y estado
- **Estado PLC**: Indicador de conexión

### Instalación

```bash
# Crear proyecto React
npx create-react-app plc-dashboard
cd plc-dashboard

# Instalar dependencias
npm install recharts lucide-react

# Copiar dashboard.jsx a src/components/
cp dashboard.jsx src/components/

# En src/App.js
import PLCDashboard from './components/dashboard';
export default PLCDashboard;

# Iniciar
npm start
```

---

## 🗄️ Estructura de Base de Datos

### Tablas Principales

**plc_variables**
```sql
id INTEGER PRIMARY KEY
name VARCHAR(255) UNIQUE
address VARCHAR(255)
data_type VARCHAR(50)
current_value TEXT
unit VARCHAR(50)
min_value FLOAT
max_value FLOAT
last_update TIMESTAMP
```

**variable_history** (Series temporales)
```sql
id BIGSERIAL PRIMARY KEY
variable_id INTEGER (FK)
value TEXT
timestamp TIMESTAMP
quality VARCHAR(50)
```

**audit_logs** (Inmutable)
```sql
id BIGSERIAL PRIMARY KEY
action VARCHAR(50)
user_name VARCHAR(255)
timestamp TIMESTAMP
variable_name VARCHAR(255)
old_value TEXT
new_value TEXT
description TEXT
ip_address VARCHAR(45)
success BOOLEAN
```

**alerts**
```sql
id BIGSERIAL PRIMARY KEY
alert_type VARCHAR(50)
severity VARCHAR(20)
variable_name VARCHAR(255)
current_value TEXT
timestamp TIMESTAMP
acknowledged BOOLEAN
acknowledged_by VARCHAR(255)
```

### Consultas Útiles

```sql
-- Últimas 10 cambios
SELECT * FROM audit_logs 
ORDER BY timestamp DESC LIMIT 10;

-- Alertas no reconocidas
SELECT * FROM alerts 
WHERE acknowledged = FALSE;

-- Promedio de variable
SELECT AVG(CAST(value AS FLOAT)) FROM variable_history 
WHERE variable_id = 1 
AND timestamp > NOW() - INTERVAL '24 hours';

-- Tiempo de inactividad de máquina
SELECT COUNT(*) as uptime_hours FROM variable_history 
WHERE variable_id = 1 
AND value = 'ON' 
AND timestamp > NOW() - INTERVAL '24 hours';
```

---

## 🔐 Seguridad

### Buenas Prácticas Implementadas

✅ **Auditoría completa**: Cada acción se registra
✅ **API Key**: Autenticación en todos los endpoints
✅ **Logs inmutables**: Audit logs no pueden modificarse
✅ **Encriptación**: HTTPS en producción
✅ **CORS**: Configurado para dominios autorizados
✅ **Validación**: Rango de valores, tipos de datos

### Recomendaciones para Producción

```bash
# 1. Cambiar contraseñas por defecto
# En .env: DB_PASSWORD, API_KEY

# 2. Usar HTTPS
# Configurar certificados SSL/TLS en nginx/reverse proxy

# 3. Limitar acceso a BD
# postgres:password@localhost (no exponer públicamente)

# 4. Backup automático
cron: 0 2 * * * pg_dump plc_audit > backup_$(date +%Y%m%d).sql

# 5. Monitoreo
# Implementar alertas en BD, CPU, memoria

# 6. Firewall
# Permitir solo IPs autorizadas a API (5000) y BD (5432)
```

---

## 🚨 Troubleshooting

### Error: Connection refused to PostgreSQL

```bash
# Verificar que PostgreSQL está corriendo
sudo service postgresql status

# Verificar credenciales en .env
# Crear DB si no existe
psql -U postgres -c "CREATE DATABASE plc_audit;"
```

### Error: No PLC connection

```bash
# Verificar IP y puerto en .env
# Ping al PLC
ping 192.168.1.100

# Verificar puerto Modbus
telnet 192.168.1.100 502

# Revisar firewall
sudo ufw allow 502/tcp
```

### Dashboard no actualiza datos

```bash
# Verificar API corriendo
curl http://localhost:5000/api/health

# Verificar CORS
curl -H "X-API-Key: sk-..." http://localhost:5000/api/dashboard

# Revisar consola de navegador (F12)
```

### Base de datos lenta

```sql
-- Reindex tablas
REINDEX TABLE variable_history;
REINDEX TABLE audit_logs;

-- Vacío y análisis
VACUUM ANALYZE;

-- Verificar índices
\di variable_history
```

---

## 📈 Casos de Uso

### Caso 1: Monitoreo de Horno Industrial
```python
PLCVariable(
    name="temp_horno",
    address="holding:100",
    data_type="FLOAT",
    unit="°C",
    min_value=180,
    max_value=250,  # Alerta si sale del rango
)
```

### Caso 2: Contador de Producción
```python
PLCVariable(
    name="contador_piezas",
    address="holding:102",
    data_type="INT",
    unit="piezas",
)
# Si cambia → se registra en audit_logs
```

### Caso 3: Estado de Robot Cobot
```python
PLCVariable(
    name="robot_en_linea",
    address="coil:0",
    data_type="BOOL",
    unit="",
)
# ON/OFF → calcula tiempo de inactividad
```

---

## 💰 Monetización (Para Diego)

Este sistema es **producto digital premium** ideal para:

1. **Venta en Gumroad**: Template para integración PLC
2. **SaaS**: Hosting en AWS/Azure, cobrar por máquinas
3. **Consultoría**: Implementación + capacitación
4. **Mantenimiento**: Soporte técnico 24/7

**Precios sugeridos:**
- Licencia una máquina: $99/mes
- 5 máquinas: $399/mes
- Ilimitado: $999/mes

---

## 📚 Documentación Adicional

- [Modbus Protocol](https://en.wikipedia.org/wiki/Modbus)
- [OPC-UA Specification](https://opcfoundation.org/)
- [PostgreSQL Docs](https://www.postgresql.org/docs/)
- [Flask API Guide](https://flask.palletsprojects.com/)
- [React Hooks](https://react.dev/reference/react/hooks)

---

## 🤝 Contribuciones

¿Encontraste un bug? ¿Tienes una idea? 

Abre un issue o pull request.

---

## 📄 Licencia

MIT License - Libre para uso comercial

---

## 🆘 Soporte

- **Documentación**: Ver este README
- **Issues**: GitHub Issues
- **Email**: support@company.com

---

**Versión**: 1.0  
**Última actualización**: Enero 2024  
**Compatibilidad**: Python 3.9+, PostgreSQL 12+, Node.js 16+

---

### 🎯 Próximas Características

- [ ] Notificaciones por email/SMS
- [ ] Integraciones con Slack/Teams
- [ ] Análisis predictivo (ML)
- [ ] Exportación de reportes (PDF)
- [ ] Múltiples PLCs simultáneamente
- [ ] Interfaz de configuración visual
- [ ] Autenticación OAuth2
