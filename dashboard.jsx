import React, { useState, useEffect, useCallback } from 'react';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { AlertTriangle, CheckCircle, Clock, Activity, TrendingUp } from 'lucide-react';

const PLCDashboard = () => {
  const [variables, setVariables] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [selectedVar, setSelectedVar] = useState(null);
  const [history, setHistory] = useState([]);
  const [stats, setStats] = useState(null);
  const [plcStatus, setPlcStatus] = useState('disconnected');
  const [loading, setLoading] = useState(true);
  const [writeMode, setWriteMode] = useState(null);
  const [writeValue, setWriteValue] = useState('');
  const [reason, setReason] = useState('');

  const API_KEY = 'sk-default-key-change-in-production';
  const API_BASE = 'http://localhost:5000/api';

  // Función para hacer peticiones a la API
  const apiCall = useCallback(async (endpoint, options = {}) => {
    const headers = {
      'X-API-Key': API_KEY,
      'Content-Type': 'application/json',
      ...options.headers,
    };

    const response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) throw new Error(`API error: ${response.status}`);
    return response.json();
  }, []);

  // Cargar datos del dashboard
  const loadDashboard = useCallback(async () => {
    try {
      const [dashData, alertsData] = await Promise.all([
        apiCall('/dashboard'),
        apiCall('/alerts?limit=20'),
      ]);

      setVariables(Object.entries(dashData.variables).map(([name, data]) => ({
        name,
        ...data,
      })));

      setAlerts(alertsData.alerts || []);
      setPlcStatus(dashData.plc_status.connected ? 'connected' : 'disconnected');
      setLoading(false);
    } catch (err) {
      console.error('Error cargando dashboard:', err);
      setLoading(false);
    }
  }, [apiCall]);

  // Cargar histórico de variable
  const loadHistory = useCallback(async (varName) => {
    try {
      setSelectedVar(varName);
      const [historyData, statsData] = await Promise.all([
        apiCall(`/variables/${varName}/history?hours=24`),
        apiCall(`/variables/${varName}/stats?hours=24`),
      ]);

      const processedHistory = historyData.history.map((h) => ({
        time: new Date(h.timestamp).toLocaleTimeString('es-AR'),
        value: parseFloat(h.value),
        timestamp: h.timestamp,
      }));

      setHistory(processedHistory);
      setStats(statsData);
    } catch (err) {
      console.error('Error cargando histórico:', err);
    }
  }, [apiCall]);

  // Escribir variable
  const handleWriteVariable = async () => {
    if (!selectedVar || !writeValue) return;

    try {
      await apiCall(`/variables/${selectedVar}/write`, {
        method: 'POST',
        body: JSON.stringify({
          value: isNaN(writeValue) ? writeValue : parseFloat(writeValue),
          user: 'dashboard_user',
          reason,
        }),
      });

      alert('Variable escrita exitosamente');
      setWriteMode(null);
      setWriteValue('');
      setReason('');
      loadDashboard();
    } catch (err) {
      alert(`Error: ${err.message}`);
    }
  };

  // Reconocer alerta
  const handleAcknowledgeAlert = async (alertId) => {
    try {
      await apiCall(`/alerts/${alertId}/acknowledge`, {
        method: 'POST',
        body: JSON.stringify({ user: 'dashboard_user' }),
      });

      loadDashboard();
    } catch (err) {
      console.error('Error reconociendo alerta:', err);
    }
  };

  // Auto-refresh cada 5 segundos
  useEffect(() => {
    loadDashboard();
    const interval = setInterval(loadDashboard, 5000);
    return () => clearInterval(interval);
  }, [loadDashboard]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-900">
        <div className="text-white text-xl">Cargando sistema...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-900 text-white p-6">
      {/* Header */}
      <div className="mb-8">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-4xl font-bold mb-2">PLC Control & Audit System</h1>
            <p className="text-gray-400">Monitoreo en tiempo real de robots y máquinas industriales</p>
          </div>
          <div className="text-right">
            <div className={`inline-flex items-center px-4 py-2 rounded-lg ${plcStatus === 'connected' ? 'bg-green-900' : 'bg-red-900'}`}>
              <div className={`w-3 h-3 rounded-full ${plcStatus === 'connected' ? 'bg-green-400' : 'bg-red-400'} mr-2`}></div>
              <span>{plcStatus === 'connected' ? 'Conectado' : 'Desconectado'}</span>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 mb-8">
        {/* Status Cards */}
        <div className="bg-gray-800 p-6 rounded-lg">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-400 text-sm">Variables Activas</p>
              <p className="text-3xl font-bold">{variables.length}</p>
            </div>
            <Activity className="w-10 h-10 text-blue-400" />
          </div>
        </div>

        <div className="bg-gray-800 p-6 rounded-lg">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-400 text-sm">Alertas Activas</p>
              <p className="text-3xl font-bold text-red-400">{alerts.filter((a) => !a.acknowledged).length}</p>
            </div>
            <AlertTriangle className="w-10 h-10 text-red-400" />
          </div>
        </div>

        <div className="bg-gray-800 p-6 rounded-lg">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-400 text-sm">Total de Alertas</p>
              <p className="text-3xl font-bold">{alerts.length}</p>
            </div>
            <CheckCircle className="w-10 h-10 text-yellow-400" />
          </div>
        </div>

        <div className="bg-gray-800 p-6 rounded-lg">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-400 text-sm">Última Actualización</p>
              <p className="text-sm font-mono">{new Date().toLocaleTimeString('es-AR')}</p>
            </div>
            <Clock className="w-10 h-10 text-green-400" />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Panel de Variables */}
        <div className="lg:col-span-1 bg-gray-800 rounded-lg p-6">
          <h2 className="text-xl font-bold mb-4">Variables PLC</h2>
          <div className="space-y-3 max-h-96 overflow-y-auto">
            {variables.map((variable) => (
              <div
                key={variable.name}
                onClick={() => loadHistory(variable.name)}
                className={`p-4 rounded-lg cursor-pointer transition ${
                  selectedVar === variable.name
                    ? 'bg-blue-900 border-2 border-blue-500'
                    : 'bg-gray-700 hover:bg-gray-600'
                } ${!variable.in_range ? 'border-l-4 border-red-500' : ''}`}
              >
                <div className="flex justify-between items-center mb-2">
                  <span className="font-semibold">{variable.name}</span>
                  <span className={`text-sm px-2 py-1 rounded ${variable.in_range ? 'bg-green-900' : 'bg-red-900'}`}>
                    {variable.in_range ? 'OK' : 'FUERA RANGO'}
                  </span>
                </div>
                <div className="text-2xl font-bold">
                  {variable.value} <span className="text-sm text-gray-400">{variable.unit}</span>
                </div>
                <div className="text-xs text-gray-400 mt-2">{new Date(variable.timestamp).toLocaleTimeString('es-AR')}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Panel de Gráficos y Detalles */}
        <div className="lg:col-span-2 space-y-6">
          {selectedVar && history.length > 0 && (
            <>
              {/* Gráfico de Histórico */}
              <div className="bg-gray-800 rounded-lg p-6">
                <h3 className="text-lg font-bold mb-4">Histórico - {selectedVar}</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={history}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="time" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="value" stroke="#3b82f6" dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              {/* Estadísticas */}
              {stats && (
                <div className="bg-gray-800 rounded-lg p-6">
                  <h3 className="text-lg font-bold mb-4">Estadísticas (últimas 24h)</h3>
                  <div className="grid grid-cols-4 gap-4">
                    <div>
                      <p className="text-gray-400 text-sm">Mínimo</p>
                      <p className="text-2xl font-bold">{stats.min.toFixed(2)}</p>
                    </div>
                    <div>
                      <p className="text-gray-400 text-sm">Máximo</p>
                      <p className="text-2xl font-bold">{stats.max.toFixed(2)}</p>
                    </div>
                    <div>
                      <p className="text-gray-400 text-sm">Promedio</p>
                      <p className="text-2xl font-bold">{stats.avg.toFixed(2)}</p>
                    </div>
                    <div>
                      <p className="text-gray-400 text-sm">Puntos</p>
                      <p className="text-2xl font-bold">{stats.count}</p>
                    </div>
                  </div>

                  {/* Control de Escritura */}
                  {writeMode !== selectedVar && (
                    <button
                      onClick={() => setWriteMode(selectedVar)}
                      className="mt-4 w-full bg-blue-600 hover:bg-blue-700 px-4 py-2 rounded-lg font-semibold"
                    >
                      Escribir Valor
                    </button>
                  )}

                  {writeMode === selectedVar && (
                    <div className="mt-4 space-y-3">
                      <div>
                        <label className="block text-sm text-gray-400 mb-1">Nuevo Valor</label>
                        <input
                          type="text"
                          value={writeValue}
                          onChange={(e) => setWriteValue(e.target.value)}
                          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white"
                          placeholder="Ingrese valor"
                        />
                      </div>
                      <div>
                        <label className="block text-sm text-gray-400 mb-1">Motivo del Cambio</label>
                        <input
                          type="text"
                          value={reason}
                          onChange={(e) => setReason(e.target.value)}
                          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white"
                          placeholder="Descripción del cambio"
                        />
                      </div>
                      <div className="flex gap-2">
                        <button
                          onClick={handleWriteVariable}
                          className="flex-1 bg-green-600 hover:bg-green-700 px-4 py-2 rounded-lg font-semibold"
                        >
                          Confirmar
                        </button>
                        <button
                          onClick={() => {
                            setWriteMode(null);
                            setWriteValue('');
                            setReason('');
                          }}
                          className="flex-1 bg-gray-600 hover:bg-gray-700 px-4 py-2 rounded-lg font-semibold"
                        >
                          Cancelar
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </>
          )}

          {!selectedVar && (
            <div className="bg-gray-800 rounded-lg p-6 h-96 flex items-center justify-center">
              <p className="text-gray-400">Selecciona una variable para ver histórico y estadísticas</p>
            </div>
          )}
        </div>
      </div>

      {/* Panel de Alertas */}
      <div className="mt-8 bg-gray-800 rounded-lg p-6">
        <h2 className="text-xl font-bold mb-4">Alertas y Eventos</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left py-3 px-4">Tipo</th>
                <th className="text-left py-3 px-4">Severidad</th>
                <th className="text-left py-3 px-4">Variable</th>
                <th className="text-left py-3 px-4">Valor Actual</th>
                <th className="text-left py-3 px-4">Hora</th>
                <th className="text-left py-3 px-4">Estado</th>
                <th className="text-left py-3 px-4">Acción</th>
              </tr>
            </thead>
            <tbody>
              {alerts.slice(0, 10).map((alert, idx) => (
                <tr key={idx} className="border-b border-gray-700 hover:bg-gray-700">
                  <td className="py-3 px-4">{alert.alert_type}</td>
                  <td className="py-3 px-4">
                    <span
                      className={`px-2 py-1 rounded text-xs font-semibold ${
                        alert.severity === 'CRITICAL'
                          ? 'bg-red-900'
                          : alert.severity === 'WARNING'
                          ? 'bg-yellow-900'
                          : 'bg-blue-900'
                      }`}
                    >
                      {alert.severity}
                    </span>
                  </td>
                  <td className="py-3 px-4 font-mono">{alert.variable_name}</td>
                  <td className="py-3 px-4">{alert.current_value}</td>
                  <td className="py-3 px-4 text-xs">{new Date(alert.timestamp).toLocaleTimeString('es-AR')}</td>
                  <td className="py-3 px-4">
                    <span
                      className={`px-2 py-1 rounded text-xs ${
                        alert.acknowledged ? 'bg-green-900 text-green-200' : 'bg-red-900 text-red-200'
                      }`}
                    >
                      {alert.acknowledged ? 'Reconocida' : 'Pendiente'}
                    </span>
                  </td>
                  <td className="py-3 px-4">
                    {!alert.acknowledged && (
                      <button
                        onClick={() => handleAcknowledgeAlert(alert.id)}
                        className="bg-blue-600 hover:bg-blue-700 px-3 py-1 rounded text-xs"
                      >
                        Reconocer
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default PLCDashboard;
