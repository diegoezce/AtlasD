# 🚀 GUÍA DE DESARROLLO - PLC Audit System

Instrucciones para trabajar en el proyecto localmente con tu IDE favorito.

---

## 🏠 Configuración Inicial

### Opción 1: Setup Automático (Recomendado)

```bash
# Clonar proyecto
git clone https://github.com/tuusuario/plc-audit-system.git
cd plc-audit-system

# Setup automático (instala todo)
bash setup.sh

# O manual:
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

### Opción 2: Docker (Más fácil)

```bash
# Un comando para todo
docker-compose up -d

# Verificar
curl http://localhost:5000/api/health
```

---

## 📝 Flujo de Desarrollo

### 1️⃣ Estructura del Proyecto

```
.
├── plc_audit_system.py      ← Motor principal (edita aquí)
├── api_plc_audit.py         ← API REST (edita aquí)
├── dashboard.jsx            ← Frontend React (edita aquí)
├── requirements.txt         ← Dependencias Python
├── docker-compose.yml       ← Despliegue
├── .env                     ← Configuración (copia de .env.example)
└── README.md                ← Documentación
```

### 2️⃣ Editar en VS Code / Cursor

Abre la carpeta del proyecto:

```bash
code .
```

**Extensiones recomendadas:**
- Python (Microsoft)
- Pylance (Microsoft)
- Prettier (formato código)
- Docker (Microsoft)

### 3️⃣ Iniciar desarrollo

```bash
# Terminal 1: API
source venv/bin/activate
python api_plc_audit.py

# Terminal 2: Dashboard (si tienes Node.js)
cd dashboard
npm start

# Terminal 3: Ver logs
docker-compose logs -f
```

---

## 🔧 Editar el Código

### Agregar una Nueva Variable PLC

En `api_plc_audit.py`, función `init_system()`:

```python
# Agregar aquí:
PLCVariable(
    name="presion_sistema",
    address="holding:103",
    data_type="FLOAT",
    value=0,
    unit="bar",
    min_value=1,
    max_value=10
)
```

Guardar y reiniciar API.

---

### Cambiar Intervalo de Captura

En `.env`:
```
CAPTURE_INTERVAL=5  # segundos
```

---

### Agregar un Endpoint API

En `api_plc_audit.py`:

```python
@app.route('/api/custom/endpoint', methods=['GET'])
@require_api_key
def custom_endpoint():
    return jsonify({
        "message": "Tu endpoint aquí"
    })
```

---

## 🧪 Testing

### Demo Interactiva

```bash
python test_plc_simulator.py
```

Esto simula un PLC y muestra datos en tiempo real.

---

### Probar Endpoints API

```bash
# Health check
curl http://localhost:5000/api/health

# Dashboard
curl -H "X-API-Key: sk-default-key-change-in-production" \
  http://localhost:5000/api/dashboard | jq

# Escribir variable
curl -X POST \
  -H "X-API-Key: sk-..." \
  -H "Content-Type: application/json" \
  -d '{
    "value": 250,
    "user": "dev",
    "reason": "Testing"
  }' \
  http://localhost:5000/api/variables/temperatura_horno/write
```

---

## 🗄️ Base de Datos

### Conectar a PostgreSQL

```bash
# Con psql
psql -h localhost -U postgres -d plc_audit

# Ver tablas
\dt

# Query de ejemplo
SELECT * FROM plc_variables;
SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT 10;
```

### Resetear BD (CUIDADO)

```bash
# Borrar todos los datos
psql -U postgres -d plc_audit -c "
DROP TABLE IF EXISTS alerts CASCADE;
DROP TABLE IF EXISTS audit_logs CASCADE;
DROP TABLE IF EXISTS production_data CASCADE;
DROP TABLE IF EXISTS machine_states CASCADE;
DROP TABLE IF EXISTS variable_history CASCADE;
DROP TABLE IF EXISTS plc_variables CASCADE;
DROP TABLE IF EXISTS config CASCADE;
"

# Reinicializar
python -c "from plc_audit_system import DatabaseManager; db = DatabaseManager(...); db.init_schema()"
```

---

## 🐛 Debug

### Habilitar modo debug

En `.env`:
```
DEBUG=True
```

En `api_plc_audit.py`, última línea:
```python
app.run(debug=True)  # Auto-reload cuando cambies código
```

---

### Ver logs detallados

```bash
# Terminal 1: API con logs
DEBUG=True python api_plc_audit.py

# Terminal 2: Logs de Docker
docker-compose logs -f api
docker-compose logs -f postgres
```

---

### Debugger Python

En VS Code, agrega `.vscode/launch.json`:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "PLC API",
      "type": "python",
      "request": "launch",
      "program": "${workspaceFolder}/api_plc_audit.py",
      "console": "integratedTerminal"
    }
  ]
}
```

Luego: F5 para iniciar con debugger.

---

## 🚀 Hacer Cambios sin Parar el Servidor

### Opción 1: Auto-reload (Dev)

```bash
# En api_plc_audit.py
if __name__ == '__main__':
    app.run(debug=True)  # Auto-reload

# Simplemente guardar el archivo y actualizar navegador
```

### Opción 2: Reiniciar con Docker

```bash
docker-compose restart api
docker-compose logs -f api
```

---

## 📊 Mejorar el Dashboard

En `dashboard.jsx`:

```jsx
// Agregar gráfico de producción
<div className="bg-gray-800 rounded-lg p-6">
  <h3 className="text-lg font-bold mb-4">Piezas Producidas</h3>
  <ResponsiveContainer width="100%" height={300}>
    <BarChart data={production_data}>
      <CartesianGrid strokeDasharray="3 3" />
      <XAxis dataKey="date" />
      <YAxis />
      <Tooltip />
      <Bar dataKey="pieces" fill="#3b82f6" />
    </BarChart>
  </ResponsiveContainer>
</div>
```

---

## 🔐 Cambiar API Key

### Generar nueva clave

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

En `.env`:
```
API_KEY=sk-nuevo-token-aleatorio
```

En código:
```python
# En api_plc_audit.py
api_key = os.getenv('API_KEY', 'sk-...')
```

---

## 📈 Optimizaciones Comunes

### 1. Reducir volumen de datos (guardar menos)

En `plc_audit_system.py`:

```python
# Guardar solo cada N lecturas
if read_count % 10 == 0:  # Guardar cada 50 segundos en lugar de 5
    self.db.save_variable_value(variable)
```

### 2. Aumentar índices BD

```sql
CREATE INDEX idx_audit_user ON audit_logs(user_name);
CREATE INDEX idx_var_hist_recent ON variable_history(variable_id, timestamp DESC);
```

### 3. Cachear datos

En `api_plc_audit.py`:

```python
from functools import lru_cache

@lru_cache(maxsize=32)
def get_dashboard():
    # Se cachea durante 5 segundos
    return {...}
```

---

## 🆘 Troubleshooting Dev

| Problema | Solución |
|----------|----------|
| `ModuleNotFoundError` | `pip install -r requirements.txt` |
| `Connection refused (BD)` | Iniciar BD: `docker-compose up postgres` |
| `Port 5000 already in use` | `lsof -i :5000` y matar proceso |
| `API Key inválida` | Verificar `.env` con `cat .env` |
| Dashboard no actualiza | Borrar caché: Ctrl+Shift+Delete en navegador |

---

## 📝 Commits y Versionado

```bash
# Ver cambios
git diff

# Commit
git add .
git commit -m "feat: agregar variable presión"

# Push
git push origin main
```

---

## 🎯 Checklist Pre-Deploy

- [ ] Cambié contraseñas en `.env`
- [ ] Probé todos los endpoints con API Key
- [ ] Verifiqué conexión al PLC
- [ ] Creé backup de BD
- [ ] Pasé tests: `python test_plc_simulator.py`
- [ ] Revisé logs sin errores
- [ ] Actualicé documentación

---

## 🆘 Más ayuda

- **Docs**: Ver `README.md`
- **Logs**: `docker-compose logs -f`
- **Debug**: Habilitar `DEBUG=True` en `.env`
- **Issues**: Abrir issue en GitHub

---

**¡Listo para desarrollar! 🚀**
