"""
Sistema de Control y Auditoría para Robots PLC
==============================================
- Captura de variables de proceso, estados y producción
- Auditoría completa (quién, qué, cuándo, por qué)
- Base de datos relacional con trazabilidad
- Alertas y notificaciones en tiempo real
- Compatible con Siemens, Allen-Bradley, Mitsubishi

Autor: Automatización Industrial
Versión: 1.0
"""

import logging
import json
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import psycopg2
from psycopg2.extras import Json
import requests
from abc import ABC, abstractmethod

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# 1. MODELOS DE DATOS
# ============================================================================

class DataType(Enum):
    """Tipos de datos que captura el sistema"""
    PROCESS_VARIABLE = "process_var"      # Variables de proceso
    MACHINE_STATE = "machine_state"       # Estados de máquinas
    PRODUCTION_DATA = "production_data"   # Datos de producción
    ALARM = "alarm"                       # Alarmas
    EVENT = "event"                       # Eventos genéricos


class AuditAction(Enum):
    """Acciones auditables del sistema"""
    READ = "READ"
    WRITE = "WRITE"
    CONFIG_CHANGE = "CONFIG_CHANGE"
    ALARM_TRIGGERED = "ALARM_TRIGGERED"
    ALARM_CLEARED = "ALARM_CLEARED"
    STATE_CHANGE = "STATE_CHANGE"
    MANUAL_OVERRIDE = "MANUAL_OVERRIDE"


@dataclass
class PLCVariable:
    """Representa una variable del PLC"""
    name: str
    address: str
    data_type: str  # INT, FLOAT, BOOL, STRING
    value: Any
    unit: str = ""
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()

    def is_in_range(self) -> bool:
        """Valida si el valor está dentro del rango permitido"""
        if self.min_value is not None and self.value < self.min_value:
            return False
        if self.max_value is not None and self.value > self.max_value:
            return False
        return True


@dataclass
class AuditLog:
    """Registro de auditoría"""
    action: AuditAction
    user: str
    timestamp: datetime
    variable_name: str
    old_value: Any
    new_value: Any
    description: str
    data_type: DataType
    ip_address: str = ""
    success: bool = True
    error_message: str = ""

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


@dataclass
class Alert:
    """Alerta generada por condiciones anormales"""
    alert_type: str  # "RANGE", "STATE", "COMMUNICATION", "MAINTENANCE"
    severity: str    # "INFO", "WARNING", "CRITICAL"
    variable_name: str
    current_value: Any
    expected_value: Any
    timestamp: datetime
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    description: str = ""

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


# ============================================================================
# 2. CONECTORES PLC (Interfaces)
# ============================================================================

class PLCConnector(ABC):
    """Interface base para conectores PLC"""

    @abstractmethod
    def connect(self) -> bool:
        """Establece conexión con el PLC"""
        pass

    @abstractmethod
    def disconnect(self) -> bool:
        """Cierra la conexión"""
        pass

    @abstractmethod
    def read_variable(self, address: str) -> Optional[Any]:
        """Lee una variable del PLC"""
        pass

    @abstractmethod
    def write_variable(self, address: str, value: Any) -> bool:
        """Escribe una variable en el PLC"""
        pass

    @abstractmethod
    def read_multiple(self, addresses: List[str]) -> Dict[str, Any]:
        """Lee múltiples variables eficientemente"""
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """Verifica estado de conexión"""
        pass


class ModbusConnector(PLCConnector):
    """Conector Modbus TCP (para Siemens, Allen-Bradley, Mitsubishi)"""

    def __init__(self, host: str, port: int = 502, timeout: int = 5):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.connected = False
        self.client = None
        logger.info(f"Inicializando conector Modbus: {host}:{port}")

    def connect(self) -> bool:
        try:
            from pymodbus.client import ModbusTcpClient
            self.client = ModbusTcpClient(
                host=self.host,
                port=self.port,
                timeout=self.timeout
            )
            self.connected = self.client.connect()
            if self.connected:
                logger.info("Conexión Modbus establecida")
            else:
                logger.error("Fallo al conectar con Modbus")
            return self.connected
        except ImportError:
            logger.error("pymodbus no está instalado. Ejecuta: pip install pymodbus")
            return False
        except Exception as e:
            logger.error(f"Error al conectar Modbus: {e}")
            return False

    def disconnect(self) -> bool:
        if self.client:
            self.client.close()
            self.connected = False
            logger.info("Conexión Modbus cerrada")
        return True

    def read_variable(self, address: str) -> Optional[Any]:
        """Sintaxis: 'coil:0' o 'holding:100' o 'input:50'"""
        if not self.is_connected():
            return None

        try:
            parts = address.split(':')
            reg_type = parts[0]
            reg_addr = int(parts[1])

            if reg_type == "coil":
                result = self.client.read_coils(reg_addr, 1)
                return result.bits[0] if result else None
            elif reg_type == "holding":
                result = self.client.read_holding_registers(reg_addr, 1)
                return result.registers[0] if result else None
            elif reg_type == "input":
                result = self.client.read_input_registers(reg_addr, 1)
                return result.registers[0] if result else None
        except Exception as e:
            logger.error(f"Error leyendo {address}: {e}")
        return None

    def write_variable(self, address: str, value: Any) -> bool:
        if not self.is_connected():
            return False

        try:
            parts = address.split(':')
            reg_type = parts[0]
            reg_addr = int(parts[1])

            if reg_type == "coil":
                return self.client.write_coil(reg_addr, bool(value))
            elif reg_type == "holding":
                return self.client.write_register(reg_addr, int(value))
        except Exception as e:
            logger.error(f"Error escribiendo {address}: {e}")
        return False

    def read_multiple(self, addresses: List[str]) -> Dict[str, Any]:
        results = {}
        for addr in addresses:
            results[addr] = self.read_variable(addr)
        return results

    def is_connected(self) -> bool:
        return self.connected and self.client is not None


class OPCUAConnector(PLCConnector):
    """Conector OPC-UA (estándar industrial moderno)"""

    def __init__(self, endpoint: str):
        self.endpoint = endpoint
        self.connected = False
        self.client = None
        logger.info(f"Inicializando conector OPC-UA: {endpoint}")

    def connect(self) -> bool:
        try:
            from opcua import Client
            self.client = Client(self.endpoint)
            self.client.connect()
            self.connected = True
            logger.info("Conexión OPC-UA establecida")
            return True
        except ImportError:
            logger.error("python-opcua no está instalado. Ejecuta: pip install python-opcua")
            return False
        except Exception as e:
            logger.error(f"Error conectando OPC-UA: {e}")
            return False

    def disconnect(self) -> bool:
        if self.client and self.connected:
            self.client.disconnect()
            self.connected = False
            logger.info("Conexión OPC-UA cerrada")
        return True

    def read_variable(self, address: str) -> Optional[Any]:
        if not self.is_connected():
            return None
        try:
            node = self.client.get_node(address)
            return node.get_value()
        except Exception as e:
            logger.error(f"Error leyendo {address}: {e}")
            return None

    def write_variable(self, address: str, value: Any) -> bool:
        if not self.is_connected():
            return False
        try:
            node = self.client.get_node(address)
            node.set_value(value)
            return True
        except Exception as e:
            logger.error(f"Error escribiendo {address}: {e}")
            return False

    def read_multiple(self, addresses: List[str]) -> Dict[str, Any]:
        results = {}
        for addr in addresses:
            results[addr] = self.read_variable(addr)
        return results

    def is_connected(self) -> bool:
        return self.connected and self.client is not None


# ============================================================================
# 3. BASE DE DATOS
# ============================================================================

class DatabaseManager:
    """Gestiona toda la persistencia en PostgreSQL"""

    def __init__(self, host: str, database: str, user: str, password: str, port: int = 5432):
        self.host = host
        self.database = database
        self.user = user
        self.password = password
        self.port = port
        self.conn = None
        logger.info(f"Inicializando DatabaseManager: {host}:{port}/{database}")

    def connect(self) -> bool:
        """Establece conexión con PostgreSQL"""
        try:
            self.conn = psycopg2.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password,
                port=self.port
            )
            logger.info("Conexión a PostgreSQL establecida")
            return True
        except psycopg2.Error as e:
            logger.error(f"Error conectando a PostgreSQL: {e}")
            return False

    def init_schema(self):
        """Crea las tablas necesarias"""
        if not self.conn:
            logger.error("No hay conexión a la base de datos")
            return

        cursor = self.conn.cursor()
        try:
            # Tabla de variables PLC
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS plc_variables (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) UNIQUE NOT NULL,
                    address VARCHAR(255) NOT NULL,
                    data_type VARCHAR(50) NOT NULL,
                    current_value TEXT,
                    unit VARCHAR(50),
                    min_value FLOAT,
                    max_value FLOAT,
                    last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Tabla de valores históricos (series temporales)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS variable_history (
                    id BIGSERIAL PRIMARY KEY,
                    variable_id INTEGER REFERENCES plc_variables(id) ON DELETE CASCADE,
                    value TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    quality VARCHAR(50) DEFAULT 'GOOD'
                );
                CREATE INDEX IF NOT EXISTS idx_var_time ON variable_history(variable_id, timestamp DESC);
            """)

            # Tabla de auditoría
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id BIGSERIAL PRIMARY KEY,
                    action VARCHAR(50) NOT NULL,
                    user_name VARCHAR(255),
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    variable_name VARCHAR(255),
                    old_value TEXT,
                    new_value TEXT,
                    description TEXT,
                    data_type VARCHAR(50),
                    ip_address VARCHAR(45),
                    success BOOLEAN DEFAULT TRUE,
                    error_message TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_audit_time ON audit_logs(timestamp DESC);
                CREATE INDEX IF NOT EXISTS idx_audit_var ON audit_logs(variable_name);
            """)

            # Tabla de alertas
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id BIGSERIAL PRIMARY KEY,
                    alert_type VARCHAR(50) NOT NULL,
                    severity VARCHAR(20) NOT NULL,
                    variable_name VARCHAR(255),
                    current_value TEXT,
                    expected_value TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    acknowledged BOOLEAN DEFAULT FALSE,
                    acknowledged_by VARCHAR(255),
                    acknowledged_at TIMESTAMP,
                    description TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_alert_time ON alerts(timestamp DESC);
                CREATE INDEX IF NOT EXISTS idx_alert_sev ON alerts(severity);
            """)

            # Tabla de estados de máquinas
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS machine_states (
                    id SERIAL PRIMARY KEY,
                    machine_name VARCHAR(255) NOT NULL,
                    state VARCHAR(50) NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    duration_seconds INTEGER,
                    changed_by VARCHAR(255)
                );
                CREATE INDEX IF NOT EXISTS idx_machine_time ON machine_states(machine_name, timestamp DESC);
            """)

            # Tabla de producción (KPIs)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS production_data (
                    id BIGSERIAL PRIMARY KEY,
                    machine_name VARCHAR(255) NOT NULL,
                    pieces_produced INTEGER DEFAULT 0,
                    pieces_defective INTEGER DEFAULT 0,
                    cycle_time_seconds FLOAT,
                    downtime_seconds INTEGER DEFAULT 0,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    shift VARCHAR(20),
                    operator VARCHAR(255)
                );
                CREATE INDEX IF NOT EXISTS idx_prod_time ON production_data(machine_name, timestamp DESC);
            """)

            # Tabla de configuración
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS config (
                    key VARCHAR(255) PRIMARY KEY,
                    value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            self.conn.commit()
            logger.info("Schema de base de datos creado exitosamente")

        except psycopg2.Error as e:
            logger.error(f"Error creando schema: {e}")
            self.conn.rollback()
        finally:
            cursor.close()

    def save_variable_value(self, variable: PLCVariable) -> bool:
        """Guarda una variable y su valor histórico"""
        if not self.conn:
            return False

        cursor = self.conn.cursor()
        try:
            # Upsert en tabla principal
            cursor.execute("""
                INSERT INTO plc_variables 
                (name, address, data_type, current_value, unit, min_value, max_value)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (name) DO UPDATE SET 
                    current_value = %s,
                    last_update = CURRENT_TIMESTAMP
                RETURNING id
            """, (
                variable.name, variable.address, variable.data_type,
                str(variable.value), variable.unit, variable.min_value, variable.max_value,
                str(variable.value)
            ))

            var_id = cursor.fetchone()[0]

            # Guardar histórico
            cursor.execute("""
                INSERT INTO variable_history (variable_id, value, timestamp)
                VALUES (%s, %s, %s)
            """, (var_id, str(variable.value), variable.timestamp))

            self.conn.commit()
            return True

        except psycopg2.Error as e:
            logger.error(f"Error guardando variable: {e}")
            self.conn.rollback()
            return False
        finally:
            cursor.close()

    def save_audit_log(self, audit: AuditLog) -> bool:
        """Guarda un registro de auditoría"""
        if not self.conn:
            return False

        cursor = self.conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO audit_logs 
                (action, user_name, timestamp, variable_name, old_value, new_value, 
                 description, data_type, ip_address, success, error_message)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                audit.action.value, audit.user, audit.timestamp, audit.variable_name,
                str(audit.old_value), str(audit.new_value), audit.description,
                audit.data_type.value, audit.ip_address, audit.success, audit.error_message
            ))

            self.conn.commit()
            return True

        except psycopg2.Error as e:
            logger.error(f"Error guardando audit log: {e}")
            self.conn.rollback()
            return False
        finally:
            cursor.close()

    def save_alert(self, alert: Alert) -> bool:
        """Guarda una alerta"""
        if not self.conn:
            return False

        cursor = self.conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO alerts 
                (alert_type, severity, variable_name, current_value, expected_value, 
                 timestamp, acknowledged, description)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                alert.alert_type, alert.severity, alert.variable_name,
                str(alert.current_value), str(alert.expected_value),
                alert.timestamp, alert.acknowledged, alert.description
            ))

            self.conn.commit()
            return True

        except psycopg2.Error as e:
            logger.error(f"Error guardando alerta: {e}")
            self.conn.rollback()
            return False
        finally:
            cursor.close()

    def get_variable_history(self, var_name: str, hours: int = 24) -> List[Dict]:
        """Obtiene histórico de una variable"""
        if not self.conn:
            return []

        cursor = self.conn.cursor()
        try:
            cursor.execute("""
                SELECT vh.value, vh.timestamp 
                FROM variable_history vh
                JOIN plc_variables pv ON vh.variable_id = pv.id
                WHERE pv.name = %s 
                AND vh.timestamp > NOW() - INTERVAL '%s hours'
                ORDER BY vh.timestamp DESC
                LIMIT 1000
            """, (var_name, hours))

            results = cursor.fetchall()
            return [{"value": r[0], "timestamp": r[1]} for r in results]

        except psycopg2.Error as e:
            logger.error(f"Error obteniendo histórico: {e}")
            return []
        finally:
            cursor.close()

    def get_recent_alerts(self, limit: int = 50, unacknowledged_only: bool = False) -> List[Dict]:
        """Obtiene alertas recientes"""
        if not self.conn:
            return []

        cursor = self.conn.cursor()
        try:
            query = "SELECT * FROM alerts"
            params = []

            if unacknowledged_only:
                query += " WHERE acknowledged = FALSE"

            query += " ORDER BY timestamp DESC LIMIT %s"
            params.append(limit)

            cursor.execute(query, params)
            results = cursor.fetchall()

            # Convertir a diccionarios
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, r)) for r in results]

        except psycopg2.Error as e:
            logger.error(f"Error obteniendo alertas: {e}")
            return []
        finally:
            cursor.close()

    def acknowledge_alert(self, alert_id: int, user: str) -> bool:
        """Marca una alerta como reconocida"""
        if not self.conn:
            return False

        cursor = self.conn.cursor()
        try:
            cursor.execute("""
                UPDATE alerts 
                SET acknowledged = TRUE, acknowledged_by = %s, acknowledged_at = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (user, alert_id))

            self.conn.commit()
            return cursor.rowcount > 0

        except psycopg2.Error as e:
            logger.error(f"Error reconociendo alerta: {e}")
            self.conn.rollback()
            return False
        finally:
            cursor.close()

    def close(self):
        """Cierra la conexión"""
        if self.conn:
            self.conn.close()
            logger.info("Conexión a PostgreSQL cerrada")


# ============================================================================
# 4. MOTOR DE AUDITORÍA Y ALERTAS
# ============================================================================

class AuditEngine:
    """Motor principal de auditoría y control"""

    def __init__(self, db_manager: DatabaseManager, plc_connector: PLCConnector):
        self.db = db_manager
        self.plc = plc_connector
        self.variables: Dict[str, PLCVariable] = {}
        self.previous_values: Dict[str, Any] = {}
        self.running = False
        self.capture_interval = 5  # segundos
        self.capture_thread = None

    def register_variable(self, var: PLCVariable):
        """Registra una variable para monitoreo"""
        self.variables[var.name] = var
        logger.info(f"Variable registrada: {var.name} ({var.address})")

    def start_capture(self):
        """Inicia captura continua de datos"""
        if self.running:
            logger.warning("Captura ya está en ejecución")
            return

        self.running = True
        self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.capture_thread.start()
        logger.info("Captura de datos iniciada")

    def stop_capture(self):
        """Detiene captura de datos"""
        self.running = False
        if self.capture_thread:
            self.capture_thread.join(timeout=10)
        logger.info("Captura de datos detenida")

    def _capture_loop(self):
        """Loop principal de captura (ejecutado en thread separado)"""
        while self.running:
            try:
                for var_name, variable in self.variables.items():
                    # Leer valor del PLC (o simular si no hay PLC)
                    if self.plc is None:
                        import random
                        lo = variable.min_value if variable.min_value is not None else 0
                        hi = variable.max_value if variable.max_value is not None else 100
                        value = round(random.uniform(lo, hi), 2)
                    else:
                        value = self.plc.read_variable(variable.address)

                    if value is not None:
                        variable.value = value
                        variable.timestamp = datetime.utcnow()

                        # Guardar en BD
                        self.db.save_variable_value(variable)

                        # Detectar cambios
                        if var_name in self.previous_values:
                            old_val = self.previous_values[var_name]
                            if old_val != value:
                                self._handle_value_change(var_name, old_val, value)

                        self.previous_values[var_name] = value

                        # Verificar alertas
                        self._check_alerts(variable)

                threading.Event().wait(self.capture_interval)

            except Exception as e:
                logger.error(f"Error en capture loop: {e}")
                threading.Event().wait(1)

    def _handle_value_change(self, var_name: str, old_value: Any, new_value: Any):
        """Registra cambios de valores"""
        variable = self.variables[var_name]

        audit = AuditLog(
            action=AuditAction.STATE_CHANGE,
            user="SYSTEM",
            timestamp=datetime.utcnow(),
            variable_name=var_name,
            old_value=old_value,
            new_value=new_value,
            description=f"Cambio de {var_name}: {old_value} → {new_value}",
            data_type=DataType.PROCESS_VARIABLE
        )

        self.db.save_audit_log(audit)
        logger.info(f"Cambio registrado: {var_name} = {new_value}")

    def _check_alerts(self, variable: PLCVariable):
        """Verifica condiciones de alerta para una variable"""
        # Alerta de rango
        if not variable.is_in_range():
            alert = Alert(
                alert_type="RANGE",
                severity="WARNING" if variable.is_in_range() else "CRITICAL",
                variable_name=variable.name,
                current_value=variable.value,
                expected_value=f"[{variable.min_value}, {variable.max_value}]",
                timestamp=datetime.utcnow(),
                description=f"{variable.name} fuera de rango: {variable.value}"
            )
            self.db.save_alert(alert)
            logger.warning(f"Alerta: {variable.name} = {variable.value}")

    def write_variable(self, var_name: str, new_value: Any, user: str, reason: str = "") -> bool:
        """Escribe una variable con auditoría completa"""
        if var_name not in self.variables:
            logger.error(f"Variable no registrada: {var_name}")
            return False

        variable = self.variables[var_name]
        old_value = variable.value

        # Escribir en PLC
        success = self.plc.write_variable(variable.address, new_value)

        # Registrar auditoría
        audit = AuditLog(
            action=AuditAction.WRITE,
            user=user,
            timestamp=datetime.utcnow(),
            variable_name=var_name,
            old_value=old_value,
            new_value=new_value,
            description=f"Escritura manual: {reason}",
            data_type=DataType.PROCESS_VARIABLE,
            success=success
        )

        self.db.save_audit_log(audit)

        if success:
            variable.value = new_value
            logger.info(f"Variable escrita: {var_name} = {new_value} (por {user})")
        else:
            logger.error(f"Error escribiendo variable: {var_name}")

        return success

    def get_dashboard_data(self) -> Dict:
        """Obtiene datos para dashboard"""
        return {
            "variables": {
                name: {
                    "value": var.value,
                    "unit": var.unit,
                    "timestamp": var.timestamp.isoformat(),
                    "in_range": var.is_in_range()
                }
                for name, var in self.variables.items()
            },
            "recent_alerts": self.db.get_recent_alerts(limit=20),
            "unacknowledged_count": len([a for a in self.db.get_recent_alerts(unacknowledged_only=True)])
        }


# ============================================================================
# 5. EJEMPLO DE USO
# ============================================================================

def main():
    """Ejemplo de uso del sistema"""

    # Configurar BD
    db = DatabaseManager(
        host="localhost",
        database="plc_audit",
        user="postgres",
        password="password",
        port=5432
    )

    if not db.connect():
        logger.error("No se pudo conectar a la base de datos")
        return

    db.init_schema()

    # Configurar conector PLC (Modbus en este ejemplo)
    plc = ModbusConnector(host="192.168.1.100", port=502)

    if not plc.connect():
        logger.error("No se pudo conectar al PLC")
        db.close()
        return

    # Iniciar motor de auditoría
    engine = AuditEngine(db, plc)

    # Registrar variables a monitorear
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
            name="estado_robot",
            address="coil:0",
            data_type="BOOL",
            value=False,
            unit=""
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

    # Iniciar captura
    engine.start_capture()

    # Simular algunas operaciones
    try:
        import time

        print("\n=== Sistema de Auditoría PLC iniciado ===\n")
        print("Variables monitoreadas:")
        for var in variables:
            print(f"  - {var.name} ({var.address}): {var.value} {var.unit}")

        print("\nCapturando datos durante 30 segundos...")
        time.sleep(30)

        print("\n=== Dashboard actual ===")
        dashboard = engine.get_dashboard_data()
        print(json.dumps(dashboard, indent=2, default=str))

        print("\n=== Histórico de temperatura ===")
        history = db.get_variable_history("temperatura_horno", hours=1)
        for entry in history[:10]:
            print(f"  {entry['timestamp']}: {entry['value']}°C")

        # Simular escritura manual
        print("\n=== Escribiendo variable (simulación) ===")
        engine.write_variable(
            "temperatura_horno",
            250,
            user="operador_1",
            reason="Ajuste de temperatura para lote 5432"
        )

        time.sleep(5)

    except KeyboardInterrupt:
        print("\n\nDeteniendo sistema...")
    finally:
        engine.stop_capture()
        plc.disconnect()
        db.close()
        print("Sistema detenido")


if __name__ == "__main__":
    main()
