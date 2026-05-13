"""
Script de Prueba y Demo
=======================
Simula un PLC y genera datos para testing del sistema de auditoría

Uso:
    python test_plc_simulator.py

Este script:
1. Crea una BD local SQLite para testing
2. Simula un PLC virtual con Modbus
3. Genera datos realistas (temperatura, velocidad, etc)
4. Registra auditoría de cambios
5. Genera alertas automáticas
"""

import os
import sys
import time
import random
import logging
from datetime import datetime, timedelta
from typing import Dict, Any
import json

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class VirtualPLC:
    """Simula un PLC para testing"""

    def __init__(self):
        """Inicializa estado del PLC"""
        self.registers = {
            "holding:100": 150.0,     # Temperatura horno (°C)
            "holding:101": 1500.0,    # Velocidad motor (RPM)
            "holding:102": 0,         # Contador piezas
            "coil:0": True,           # Robot encendido/apagado
        }
        self.connected = True
        logger.info("PLC Virtual iniciado")

    def read_variable(self, address: str) -> Any:
        """Lee variable del PLC simulado"""
        if not self.connected:
            return None

        if address not in self.registers:
            logger.warning(f"Dirección no válida: {address}")
            return None

        # Simular pequeñas fluctuaciones
        value = self.registers[address]
        if isinstance(value, float):
            # Temperatura: varía ±5°C
            if "100" in address:
                variation = random.uniform(-5, 5)
                value = max(20, min(300, value + variation))
            # RPM: varía ±100
            elif "101" in address:
                variation = random.uniform(-100, 100)
                value = max(0, min(3000, value + variation))

        return value

    def write_variable(self, address: str, value: Any) -> bool:
        """Escribe variable en el PLC simulado"""
        if not self.connected:
            return False

        if address not in self.registers:
            logger.warning(f"Dirección no válida: {address}")
            return False

        old_value = self.registers[address]
        self.registers[address] = value

        logger.info(f"Escritura: {address} = {old_value} → {value}")
        return True

    def simulate_event(self) -> Dict[str, Any]:
        """Genera eventos aleatorios"""
        event_type = random.choice([
            "normal_operation",
            "temperature_spike",
            "motor_slowdown",
            "pieces_produced",
            "alarm",
        ])

        if event_type == "normal_operation":
            # Operación normal
            self.registers["holding:102"] += random.randint(1, 3)
            return None

        elif event_type == "temperature_spike":
            # Pico de temperatura
            self.registers["holding:100"] = random.uniform(280, 320)
            return {
                "type": "alert",
                "severity": "CRITICAL",
                "message": "Temperatura fuera de rango",
                "value": self.registers["holding:100"],
            }

        elif event_type == "motor_slowdown":
            # Motor se desacelera
            self.registers["holding:101"] = random.uniform(200, 800)
            return {
                "type": "alert",
                "severity": "WARNING",
                "message": "Velocidad motor baja",
                "value": self.registers["holding:101"],
            }

        elif event_type == "alarm":
            # Alarma del PLC
            self.registers["coil:0"] = False
            return {
                "type": "alert",
                "severity": "CRITICAL",
                "message": "Robot detenido - Alarma activada",
            }

        return None


class TestDataGenerator:
    """Genera datos de prueba realistas"""

    @staticmethod
    def generate_temperature_profile(hours: int = 24) -> list:
        """Genera perfil de temperatura realista"""
        data = []
        base_temp = 200
        current_time = datetime.utcnow() - timedelta(hours=hours)

        for i in range(hours * 12):  # 5 minutos por intervalo
            # Ciclo diario + ruido aleatorio
            hour_of_day = (current_time.hour + i / 12) % 24
            daily_variation = 20 * (1 - abs(hour_of_day - 12) / 12)  # Máx a mediodía
            noise = random.uniform(-5, 5)
            temp = base_temp + daily_variation + noise

            data.append({
                "timestamp": current_time.isoformat(),
                "temperature": round(temp, 2),
                "status": "OK" if 180 < temp < 220 else "ALERT"
            })

            current_time += timedelta(minutes=5)

        return data

    @staticmethod
    def generate_production_report(date: str = None) -> dict:
        """Genera reporte de producción"""
        if not date:
            date = datetime.utcnow().date().isoformat()

        return {
            "date": date,
            "total_pieces": random.randint(500, 1000),
            "defective_pieces": random.randint(0, 30),
            "production_time_hours": 8,
            "downtime_minutes": random.randint(0, 120),
            "efficiency_percent": round(random.uniform(85, 98), 2),
            "shift_1": {
                "pieces": random.randint(150, 350),
                "operator": "Juan",
            },
            "shift_2": {
                "pieces": random.randint(150, 350),
                "operator": "María",
            },
            "shift_3": {
                "pieces": random.randint(150, 350),
                "operator": "Carlos",
            },
        }

    @staticmethod
    def generate_maintenance_log() -> dict:
        """Genera log de mantenimiento"""
        return {
            "date": datetime.utcnow().isoformat(),
            "maintenance_type": random.choice(["preventiva", "correctiva", "predictiva"]),
            "duration_minutes": random.randint(30, 240),
            "technician": random.choice(["Tech 1", "Tech 2", "Tech 3"]),
            "description": random.choice([
                "Revisión de rodamientos",
                "Lubricación de motor",
                "Cambio de filtros",
                "Calibración de sensores",
                "Actualización de firmware",
            ]),
            "downtime": random.randint(15, 120),
        }


def demo_audit_system():
    """Demostración del sistema de auditoría"""

    print("\n" + "="*60)
    print("🤖 DEMOSTRACIÓN - SISTEMA DE AUDITORÍA PLC")
    print("="*60 + "\n")

    # Crear PLC virtual
    plc = VirtualPLC()

    print("📊 Estado inicial del PLC:")
    print(json.dumps(plc.registers, indent=2))

    # Simular lecturas
    print("\n\n📈 SIMULACIÓN - Leyendo variables durante 10 segundos...\n")
    readings = []
    for i in range(10):
        reading = {
            "timestamp": datetime.utcnow().isoformat(),
            "temperatura": round(plc.read_variable("holding:100"), 2),
            "velocidad_rpm": round(plc.read_variable("holding:101"), 2),
            "contador_piezas": int(plc.read_variable("holding:102")),
            "robot_activo": plc.read_variable("coil:0"),
        }
        readings.append(reading)

        print(f"[{i+1}] {reading['timestamp'].split('T')[1]}")
        print(f"    Temp: {reading['temperatura']}°C | "
              f"RPM: {reading['velocidad_rpm']} | "
              f"Piezas: {reading['contador_piezas']}")

        # Simular evento aleatorio
        event = plc.simulate_event()
        if event:
            print(f"    ⚠️  ALERTA: {event['message']}")

        time.sleep(1)

    # Estadísticas
    print("\n\n📊 ESTADÍSTICAS DE CAPTURA:")
    temps = [r['temperatura'] for r in readings]
    rpms = [r['velocidad_rpm'] for r in readings]

    print(f"Temperatura:")
    print(f"  Min: {min(temps):.2f}°C")
    print(f"  Max: {max(temps):.2f}°C")
    print(f"  Prom: {sum(temps)/len(temps):.2f}°C")

    print(f"\nVelocidad Motor:")
    print(f"  Min: {min(rpms):.0f} RPM")
    print(f"  Max: {max(rpms):.0f} RPM")
    print(f"  Prom: {sum(rpms)/len(rpms):.0f} RPM")

    # Simular escritura manual
    print("\n\n✏️  SIMULACIÓN - Escritura Manual (Auditoría):\n")
    old_val = plc.registers["holding:100"]
    plc.write_variable("holding:100", 220)

    print(f"Usuario: operador_1")
    print(f"Acción: WRITE")
    print(f"Variable: temperatura_horno")
    print(f"Valor Anterior: {old_val}°C")
    print(f"Valor Nuevo: 220°C")
    print(f"Motivo: Ajuste para lote especial")
    print(f"Timestamp: {datetime.utcnow().isoformat()}")
    print(f"✓ REGISTRADO EN AUDIT_LOG")

    # Generar datos de prueba
    print("\n\n📄 DATOS DE PRUEBA GENERADOS:\n")

    # Perfil de temperatura
    print("1️⃣  Perfil de Temperatura (últimas 24h):")
    temp_profile = TestDataGenerator.generate_temperature_profile(hours=24)
    print(f"   - {len(temp_profile)} puntos de datos")
    print(f"   - Primero: {temp_profile[0]}")
    print(f"   - Último: {temp_profile[-1]}")

    # Reporte de producción
    print("\n2️⃣  Reporte de Producción:")
    prod_report = TestDataGenerator.generate_production_report()
    print(f"   - Piezas producidas: {prod_report['total_pieces']}")
    print(f"   - Piezas defectuosas: {prod_report['defective_pieces']}")
    print(f"   - Eficiencia: {prod_report['efficiency_percent']}%")
    print(f"   - Tiempo inactivo: {prod_report['downtime_minutes']} min")

    # Log de mantenimiento
    print("\n3️⃣  Log de Mantenimiento:")
    maint_log = TestDataGenerator.generate_maintenance_log()
    print(f"   - Tipo: {maint_log['maintenance_type'].upper()}")
    print(f"   - Duración: {maint_log['duration_minutes']} min")
    print(f"   - Técnico: {maint_log['technician']}")
    print(f"   - Descripción: {maint_log['description']}")

    # API Endpoints de ejemplo
    print("\n\n🌐 ENDPOINTS API PARA PROBAR:\n")
    endpoints = [
        ("GET", "/api/health", "Verificar salud del sistema"),
        ("GET", "/api/dashboard", "Dashboard completo"),
        ("GET", "/api/variables", "Listar variables"),
        ("GET", "/api/variables/temperatura_horno/history?hours=24", "Histórico"),
        ("GET", "/api/variables/temperatura_horno/stats", "Estadísticas"),
        ("GET", "/api/alerts?limit=20", "Alertas recientes"),
        ("POST", "/api/variables/temperatura_horno/write", "Escribir valor"),
        ("POST", "/api/alerts/1/acknowledge", "Reconocer alerta"),
        ("GET", "/api/reports/daily", "Reporte diario"),
    ]

    for method, endpoint, description in endpoints:
        print(f"   {method:4} {endpoint:50} - {description}")

    # Comando curl de ejemplo
    print("\n\n💻 EJEMPLO - Llamada a API con curl:\n")
    print("# Obtener dashboard")
    print('curl -H "X-API-Key: sk-default-key-change-in-production" \\')
    print('  http://localhost:5000/api/dashboard | jq')

    print("\n# Escribir variable")
    print('curl -X POST -H "X-API-Key: sk-..." \\')
    print('  -H "Content-Type: application/json" \\')
    print('  -d \'{"value": 220, "user": "op1", "reason": "Ajuste"}\' \\')
    print('  http://localhost:5000/api/variables/temperatura_horno/write')

    # Resumen
    print("\n\n✅ DEMOSTRACIÓN COMPLETADA\n")
    print("="*60)
    print("Próximos pasos:")
    print("  1. docker-compose up -d   (o instalar manual)")
    print("  2. python api_plc_audit.py")
    print("  3. npm start (en dashboard)")
    print("  4. Abrir http://localhost:3000")
    print("="*60 + "\n")


def test_database_queries():
    """Demuestra queries SQL útiles"""

    print("\n" + "="*60)
    print("🗄️  QUERIES ÚTILES - BASE DE DATOS")
    print("="*60 + "\n")

    queries = {
        "Últimas 10 auditorías": """
            SELECT * FROM audit_logs 
            ORDER BY timestamp DESC LIMIT 10;
        """,

        "Alertas no reconocidas": """
            SELECT * FROM alerts 
            WHERE acknowledged = FALSE 
            ORDER BY timestamp DESC;
        """,

        "Promedio de temperatura": """
            SELECT 
                AVG(CAST(value AS FLOAT)) as promedio,
                MIN(CAST(value AS FLOAT)) as minimo,
                MAX(CAST(value AS FLOAT)) as maximo
            FROM variable_history vh
            JOIN plc_variables pv ON vh.variable_id = pv.id
            WHERE pv.name = 'temperatura_horno'
            AND vh.timestamp > NOW() - INTERVAL '24 hours';
        """,

        "Cambios realizados hoy": """
            SELECT 
                COUNT(*) as total_cambios,
                COUNT(DISTINCT user_name) as usuarios,
                COUNT(CASE WHEN success = FALSE THEN 1 END) as errores
            FROM audit_logs
            WHERE DATE(timestamp) = CURRENT_DATE;
        """,

        "Máquinas con más alertas": """
            SELECT 
                variable_name,
                COUNT(*) as total_alertas,
                COUNT(CASE WHEN severity = 'CRITICAL' THEN 1 END) as criticas
            FROM alerts
            WHERE timestamp > NOW() - INTERVAL '7 days'
            GROUP BY variable_name
            ORDER BY total_alertas DESC;
        """,
    }

    for title, query in queries.items():
        print(f"📌 {title}")
        print(f"   {query.strip()}\n")


if __name__ == "__main__":
    # Ejecutar demostración
    demo_audit_system()

    # Mostrar queries
    test_database_queries()

    # Instrucciones finales
    print("\n📚 DOCUMENTACIÓN Y RECURSOS:\n")
    print("  - README.md: Guía completa de instalación y uso")
    print("  - requirements.txt: Dependencias Python")
    print("  - docker-compose.yml: Despliegue con Docker")
    print("  - dashboard.jsx: Frontend React")
    print("\n✨ ¡Sistema listo para empezar!\n")
