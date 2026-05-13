"""
API REST para Sistema de Auditoría PLC
======================================
Endpoints para dashboard, reportes y control remoto
Compatible con React/Vue/Angular
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime, timedelta
import json
import logging
from functools import wraps
import os
from dotenv import load_dotenv
load_dotenv()

# Importar el motor de auditoría
from plc_audit_system import (
    AuditEngine, DatabaseManager, ModbusConnector, 
    PLCVariable, AuditLog, AuditAction, DataType
)

app = Flask(__name__)
CORS(app)

# Configuración
app.config['JSON_SORT_KEYS'] = False
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Variables globales
db = None
engine = None
api_key = os.getenv('API_KEY', 'sk-default-key-change-in-production')

# ============================================================================
# AUTENTICACIÓN
# ============================================================================

def require_api_key(f):
    """Decorador para requerir API key"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        key = request.headers.get('X-API-Key')
        if not key or key != api_key:
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated_function


# ============================================================================
# ENDPOINTS - DASHBOARD Y MONITOREO
# ============================================================================

@app.route('/api/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "plc_connected": engine.plc.is_connected() if (engine and engine.plc) else False
    })


@app.route('/api/dashboard', methods=['GET'])
@require_api_key
def get_dashboard():
    """Obtiene datos completos del dashboard"""
    if not engine:
        return jsonify({"error": "Sistema no inicializado"}), 503

    try:
        data = engine.get_dashboard_data()
        alerts = db.get_recent_alerts(limit=20)

        return jsonify({
            "timestamp": datetime.utcnow().isoformat(),
            "variables": data['variables'],
            "recent_alerts": alerts,
            "unacknowledged_alerts": len([a for a in alerts if not a.get('acknowledged')]),
            "plc_status": {
                "connected": engine.plc.is_connected() if engine.plc else False,
                "host": getattr(engine.plc, 'host', 'demo')
            }
        })
    except Exception as e:
        logger.error(f"Error en dashboard: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/variables', methods=['GET'])
@require_api_key
def get_variables():
    """Obtiene lista de variables monitoreadas"""
    if not engine:
        return jsonify({"error": "Sistema no inicializado"}), 503

    variables = []
    for name, var in engine.variables.items():
        variables.append({
            "name": name,
            "address": var.address,
            "data_type": var.data_type,
            "current_value": var.value,
            "unit": var.unit,
            "min_value": var.min_value,
            "max_value": var.max_value,
            "last_update": var.timestamp.isoformat(),
            "in_range": var.is_in_range()
        })

    return jsonify({"variables": variables})


@app.route('/api/variables/<var_name>/history', methods=['GET'])
@require_api_key
def get_variable_history(var_name):
    """Obtiene histórico de una variable"""
    if not db:
        return jsonify({"error": "Base de datos no disponible"}), 503

    hours = request.args.get('hours', 24, type=int)
    history = db.get_variable_history(var_name, hours)

    return jsonify({
        "variable": var_name,
        "hours": hours,
        "data_points": len(history),
        "history": history
    })


@app.route('/api/variables/<var_name>/stats', methods=['GET'])
@require_api_key
def get_variable_stats(var_name):
    """Obtiene estadísticas de una variable"""
    if not db:
        return jsonify({"error": "Base de datos no disponible"}), 503

    hours = request.args.get('hours', 24, type=int)
    history = db.get_variable_history(var_name, hours)

    if not history:
        return jsonify({"error": "Sin datos"}), 404

    values = [float(h['value']) for h in history if h['value'].replace('.', '').replace('-', '').isdigit()]

    if not values:
        return jsonify({"variable": var_name, "error": "No numeric data"}), 400

    return jsonify({
        "variable": var_name,
        "hours": hours,
        "count": len(values),
        "min": min(values),
        "max": max(values),
        "avg": sum(values) / len(values),
        "latest": values[0] if values else None
    })


# ============================================================================
# ENDPOINTS - ALERTAS
# ============================================================================

@app.route('/api/alerts', methods=['GET'])
@require_api_key
def get_alerts():
    """Obtiene alertas"""
    if not db:
        return jsonify({"error": "Base de datos no disponible"}), 503

    limit = request.args.get('limit', 50, type=int)
    unacknowledged_only = request.args.get('unacknowledged', False, type=bool)

    alerts = db.get_recent_alerts(limit=limit, unacknowledged_only=unacknowledged_only)

    return jsonify({
        "count": len(alerts),
        "alerts": alerts
    })


@app.route('/api/alerts/<alert_id>/acknowledge', methods=['POST'])
@require_api_key
def acknowledge_alert(alert_id):
    """Marca una alerta como reconocida"""
    if not db:
        return jsonify({"error": "Base de datos no disponible"}), 503

    data = request.get_json()
    user = data.get('user', 'SYSTEM')

    success = db.acknowledge_alert(int(alert_id), user)

    return jsonify({
        "alert_id": alert_id,
        "acknowledged": success,
        "acknowledged_by": user,
        "timestamp": datetime.utcnow().isoformat()
    })


@app.route('/api/alerts/summary', methods=['GET'])
@require_api_key
def get_alerts_summary():
    """Obtiene resumen de alertas"""
    if not db:
        return jsonify({"error": "Base de datos no disponible"}), 503

    alerts = db.get_recent_alerts(limit=1000)

    summary = {
        "total": len(alerts),
        "by_severity": {},
        "by_type": {},
        "unacknowledged": len([a for a in alerts if not a.get('acknowledged')])
    }

    for alert in alerts:
        severity = alert.get('severity', 'UNKNOWN')
        alert_type = alert.get('alert_type', 'UNKNOWN')

        summary['by_severity'][severity] = summary['by_severity'].get(severity, 0) + 1
        summary['by_type'][alert_type] = summary['by_type'].get(alert_type, 0) + 1

    return jsonify(summary)


# ============================================================================
# ENDPOINTS - AUDITORÍA
# ============================================================================

@app.route('/api/audit-log', methods=['GET'])
@require_api_key
def get_audit_log():
    """Obtiene registro de auditoría"""
    if not db:
        return jsonify({"error": "Base de datos no disponible"}), 503

    # TODO: Implementar query en DB
    return jsonify({"message": "Endpoint disponible próximamente"})


@app.route('/api/audit-log/variable/<var_name>', methods=['GET'])
@require_api_key
def get_variable_audit(var_name):
    """Obtiene auditoría de una variable específica"""
    if not db:
        return jsonify({"error": "Base de datos no disponible"}), 503

    # TODO: Implementar query en DB
    return jsonify({
        "variable": var_name,
        "message": "Endpoint disponible próximamente"
    })


# ============================================================================
# ENDPOINTS - CONTROL
# ============================================================================

@app.route('/api/variables/<var_name>/write', methods=['POST'])
@require_api_key
def write_variable(var_name):
    """Escribe una variable en el PLC"""
    if not engine:
        return jsonify({"error": "Sistema no inicializado"}), 503

    data = request.get_json()
    new_value = data.get('value')
    user = data.get('user', 'API_USER')
    reason = data.get('reason', '')

    if new_value is None:
        return jsonify({"error": "Valor requerido"}), 400

    if var_name not in engine.variables:
        return jsonify({"error": "Variable no encontrada"}), 404

    success = engine.write_variable(var_name, new_value, user, reason)

    return jsonify({
        "variable": var_name,
        "success": success,
        "new_value": new_value,
        "user": user,
        "timestamp": datetime.utcnow().isoformat()
    })


# ============================================================================
# ENDPOINTS - REPORTES
# ============================================================================

@app.route('/api/reports/daily', methods=['GET'])
@require_api_key
def get_daily_report():
    """Obtiene reporte diario de producción"""
    if not db:
        return jsonify({"error": "Base de datos no disponible"}), 503

    # TODO: Implementar generación de reporte
    return jsonify({
        "period": "daily",
        "date": datetime.utcnow().date().isoformat(),
        "message": "Endpoint disponible próximamente"
    })


@app.route('/api/reports/shift', methods=['GET'])
@require_api_key
def get_shift_report():
    """Obtiene reporte de turno"""
    if not db:
        return jsonify({"error": "Base de datos no disponible"}), 503

    shift = request.args.get('shift', '1')
    date = request.args.get('date', datetime.utcnow().date().isoformat())

    # TODO: Implementar generación de reporte
    return jsonify({
        "period": "shift",
        "shift": shift,
        "date": date,
        "message": "Endpoint disponible próximamente"
    })


# ============================================================================
# ENDPOINTS - CONFIGURACIÓN
# ============================================================================

@app.route('/api/config/capture-interval', methods=['GET', 'POST'])
@require_api_key
def config_capture_interval():
    """Obtiene/configura intervalo de captura"""
    if not engine:
        return jsonify({"error": "Sistema no inicializado"}), 503

    if request.method == 'GET':
        return jsonify({"capture_interval": engine.capture_interval})

    data = request.get_json()
    interval = data.get('interval')

    if not interval or interval < 1:
        return jsonify({"error": "Intervalo inválido"}), 400

    engine.capture_interval = interval
    return jsonify({"capture_interval": interval, "updated": True})


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Endpoint no encontrado"}), 404


@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "Error interno del servidor"}), 500


# ============================================================================
# INICIALIZACIÓN
# ============================================================================

def init_system():
    """Inicializa el sistema al arrancar"""
    global db, engine

    # Conectar BD
    db = DatabaseManager(
        host=os.getenv('DB_HOST', 'localhost'),
        database=os.getenv('DB_NAME', 'plc_audit'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', 'password'),
        port=int(os.getenv('DB_PORT', 5432))
    )

    if not db.connect():
        logger.error("No se pudo conectar a BD")
        return False

    db.init_schema()

    # Conectar PLC
    plc = ModbusConnector(
        host=os.getenv('PLC_HOST', '192.168.1.100'),
        port=int(os.getenv('PLC_PORT', 502))
    )

    if not plc.connect():
        if os.getenv('DEMO_MODE', 'False') == 'True':
            logger.warning("PLC no disponible — arrancando en modo demo (sin PLC real)")
            plc = None
        else:
            logger.error("No se pudo conectar al PLC. Usa DEMO_MODE=True para arrancar sin PLC.")
            return False

    # Iniciar motor
    engine = AuditEngine(db, plc)

    # Registrar variables (desde archivo de config)
    variables = [
        PLCVariable(
            name="temperatura_horno",
            address="holding:100",
            data_type="FLOAT",
            value=0,
            unit="°C",
            min_value=20,
            max_value=300
        ),
        PLCVariable(
            name="velocidad_motor",
            address="holding:101",
            data_type="FLOAT",
            value=0,
            unit="RPM",
            min_value=0,
            max_value=3000
        ),
        PLCVariable(
            name="contador_piezas",
            address="holding:102",
            data_type="INT",
            value=0,
            unit="piezas"
        ),
    ]

    for var in variables:
        engine.register_variable(var)

    engine.start_capture()
    logger.info("Sistema inicializado correctamente")
    return True


if __name__ == '__main__':
    if init_system():
        app.run(
            host=os.getenv('API_HOST', '0.0.0.0'),
            port=int(os.getenv('API_PORT', 5000)),
            debug=os.getenv('DEBUG', 'False') == 'True'
        )
    else:
        logger.error("No se pudo inicializar el sistema")
