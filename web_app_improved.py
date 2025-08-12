from flask import Flask, request, jsonify, render_template_string
import json
import os
from datetime import datetime, timedelta
import threading
from hotel_monitor_service import HotelMonitorService
from database_manager import HotelPriceDatabase

app = Flask(__name__)

# Instancia global del servicio (se iniciará en un hilo separado)
monitor_service = None
db = HotelPriceDatabase()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🏨 Hotel Monitor Pro</title>
    
    <!-- Bootstrap 5 CSS -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <!-- Bootstrap Icons -->
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
    <!-- Chart.js -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chartjs-adapter-date-fns"></script>
    <!-- Custom Fonts -->
    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    
    <style>
        :root {
            --primary: #4f46e5;
            --secondary: #7c3aed;
            --success: #059669;
            --warning: #d97706;
            --danger: #dc2626;
            --info: #0891b2;
            --dark: #1f2937;
            --light: #f9fafb;
            --border: #e5e7eb;
            --text-primary: #111827;
            --text-secondary: #6b7280;
            --bg-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Poppins', sans-serif;
            background: var(--bg-gradient);
            min-height: 100vh;
            color: var(--text-primary);
        }
        
        .dashboard-container {
            background: var(--light);
            min-height: 100vh;
            padding: 1rem;
        }
        
        .sidebar {
            background: var(--dark);
            color: white;
            min-height: 100vh;
            position: fixed;
            left: 0;
            top: 0;
            width: 240px;
            padding: 1rem;
            z-index: 1000;
            transition: transform 0.3s ease;
        }
        
        .sidebar .brand {
            font-size: 1.2rem;
            font-weight: 700;
            margin-bottom: 1.5rem;
            color: white;
            text-decoration: none;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        .sidebar .nav-item {
            margin-bottom: 0.25rem;
        }
        
        .sidebar .nav-link {
            color: #d1d5db;
            padding: 0.6rem 0.8rem;
            border-radius: 0.4rem;
            text-decoration: none;
            display: flex;
            align-items: center;
            gap: 0.6rem;
            transition: all 0.2s;
            font-size: 0.9rem;
            position: relative;
        }
        
        .sidebar .nav-link:hover,
        .sidebar .nav-link.active {
            background: var(--primary);
            color: white;
            transform: translateX(4px);
        }
        
        .sidebar .nav-link .tooltip-text {
            position: absolute;
            left: 100%;
            top: 50%;
            transform: translateY(-50%);
            background: var(--dark);
            color: white;
            padding: 0.3rem 0.6rem;
            border-radius: 0.3rem;
            font-size: 0.8rem;
            white-space: nowrap;
            opacity: 0;
            visibility: hidden;
            transition: all 0.2s;
            margin-left: 0.5rem;
            border: 1px solid var(--border);
        }
        
        .sidebar .nav-link:hover .tooltip-text {
            opacity: 1;
            visibility: visible;
        }
        
        .main-content {
            margin-left: 240px;
            padding: 1rem;
            transition: margin-left 0.3s ease;
        }
        
        .top-bar {
            background: white;
            border-radius: 0.8rem;
            padding: 1rem 1.5rem;
            margin-bottom: 1rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .page-title {
            font-size: 1.5rem;
            font-weight: 700;
            color: var(--text-primary);
            margin: 0;
        }
        
        .live-indicator {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            background: rgba(5, 150, 105, 0.1);
            color: var(--success);
            padding: 0.4rem 0.8rem;
            border-radius: 0.5rem;
            font-size: 0.8rem;
            font-weight: 600;
        }
        
        .live-dot {
            width: 8px;
            height: 8px;
            background: var(--success);
            border-radius: 50%;
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0% { transform: scale(1); opacity: 1; }
            50% { transform: scale(1.2); opacity: 0.7; }
            100% { transform: scale(1); opacity: 1; }
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-bottom: 1rem;
        }
        
        .stat-card {
            background: white;
            border-radius: 0.8rem;
            padding: 1rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            border: 1px solid var(--border);
            transition: all 0.2s;
            position: relative;
            overflow: hidden;
        }
        
        .stat-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
        }
        
        .stat-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 3px;
            background: var(--primary);
        }
        
        .stat-card.success::before { background: var(--success); }
        .stat-card.warning::before { background: var(--warning); }
        .stat-card.danger::before { background: var(--danger); }
        .stat-card.info::before { background: var(--info); }
        
        .stat-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.5rem;
        }
        
        .stat-icon {
            width: 32px;
            height: 32px;
            border-radius: 0.5rem;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1rem;
            background: rgba(79, 70, 229, 0.1);
            color: var(--primary);
        }
        
        .stat-card.success .stat-icon {
            background: rgba(5, 150, 105, 0.1);
            color: var(--success);
        }
        
        .stat-card.warning .stat-icon {
            background: rgba(217, 119, 6, 0.1);
            color: var(--warning);
        }
        
        .stat-card.danger .stat-icon {
            background: rgba(220, 38, 38, 0.1);
            color: var(--danger);
        }
        
        .stat-card.info .stat-icon {
            background: rgba(8, 145, 178, 0.1);
            color: var(--info);
        }
        
        .stat-value {
            font-size: 1.8rem;
            font-weight: 700;
            color: var(--text-primary);
            margin-bottom: 0.2rem;
        }
        
        .stat-label {
            color: var(--text-secondary);
            font-size: 0.8rem;
            font-weight: 500;
        }
        
        .stat-change {
            font-size: 0.7rem;
            font-weight: 600;
            margin-top: 0.3rem;
            display: flex;
            align-items: center;
            gap: 0.2rem;
        }
        
        .stat-change.positive {
            color: var(--success);
        }
        
        .stat-change.negative {
            color: var(--danger);
        }
        
        .content-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 1rem;
            margin-bottom: 1rem;
        }
        
        .chart-card {
            background: white;
            border-radius: 0.8rem;
            padding: 1rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            border: 1px solid var(--border);
            height: 300px;
        }
        
        .chart-header {
            display: flex;
            align-items: center;
            justify-content: between;
            margin-bottom: 1rem;
        }
        
        .chart-title {
            font-size: 1rem;
            font-weight: 600;
            color: var(--text-primary);
            margin: 0;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        .chart-container {
            position: relative;
            height: 220px;
        }
        
        .hotel-list {
            background: white;
            border-radius: 0.8rem;
            padding: 1rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            border: 1px solid var(--border);
        }
        
        .hotel-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0.8rem;
            border-radius: 0.5rem;
            margin-bottom: 0.5rem;
            transition: all 0.2s;
            border: 1px solid transparent;
        }
        
        .hotel-item:hover {
            background: var(--light);
            border-color: var(--border);
        }
        
        .hotel-info {
            display: flex;
            align-items: center;
            gap: 0.8rem;
        }
        
        .hotel-icon {
            width: 32px;
            height: 32px;
            border-radius: 0.5rem;
            background: var(--primary);
            color: white;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.9rem;
            font-weight: 600;
        }
        
        .hotel-details h6 {
            margin: 0;
            font-size: 0.9rem;
            font-weight: 600;
            color: var(--text-primary);
        }
        
        .hotel-details p {
            margin: 0;
            font-size: 0.7rem;
            color: var(--text-secondary);
        }
        
        .hotel-stats {
            text-align: right;
        }
        
        .price-display {
            font-size: 1rem;
            font-weight: 700;
            color: var(--success);
        }
        
        .percentage-badge {
            background: rgba(79, 70, 229, 0.1);
            color: var(--primary);
            padding: 0.2rem 0.5rem;
            border-radius: 0.3rem;
            font-size: 0.7rem;
            font-weight: 600;
            margin-top: 0.2rem;
            display: inline-block;
        }
        
        .status-badge {
            padding: 0.3rem 0.6rem;
            border-radius: 0.4rem;
            font-size: 0.7rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .status-online {
            background: rgba(5, 150, 105, 0.1);
            color: var(--success);
        }
        
        .status-offline {
            background: rgba(220, 38, 38, 0.1);
            color: var(--danger);
        }
        
        .status-checking {
            background: rgba(217, 119, 6, 0.1);
            color: var(--warning);
        }
        
        .controls-bar {
            background: white;
            border-radius: 0.8rem;
            padding: 1rem;
            margin-bottom: 1rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            display: flex;
            align-items: center;
            gap: 1rem;
        }
        
        .btn-modern {
            padding: 0.5rem 1rem;
            border-radius: 0.5rem;
            font-weight: 600;
            font-size: 0.8rem;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            transition: all 0.2s;
            border: 1px solid transparent;
        }
        
        .btn-primary-modern {
            background: var(--primary);
            color: white;
            border-color: var(--primary);
        }
        
        .btn-primary-modern:hover {
            background: #4338ca;
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3);
        }
        
        .btn-outline-modern {
            background: transparent;
            color: var(--text-primary);
            border-color: var(--border);
        }
        
        .btn-outline-modern:hover {
            background: var(--light);
            border-color: var(--primary);
            color: var(--primary);
        }
        
        .refresh-timer {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            color: var(--text-secondary);
            font-size: 0.8rem;
            margin-left: auto;
        }
        
        .timer-circle {
            width: 16px;
            height: 16px;
            border: 2px solid var(--border);
            border-top: 2px solid var(--primary);
            border-radius: 50%;
            animation: spin 2s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .alert-modern {
            border-radius: 0.8rem;
            border: none;
            padding: 0.8rem 1rem;
            margin-bottom: 1rem;
            font-size: 0.9rem;
        }
        
        .loading-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.5);
            display: none;
            align-items: center;
            justify-content: center;
            z-index: 9999;
        }
        
        .loading-spinner {
            width: 48px;
            height: 48px;
            border: 4px solid var(--border);
            border-top: 4px solid var(--primary);
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        
        @media (max-width: 768px) {
            .sidebar {
                transform: translateX(-100%);
            }
            
            .sidebar.open {
                transform: translateX(0);
            }
            
            .main-content {
                margin-left: 0;
                padding: 0.5rem;
            }
            
            .content-grid {
                grid-template-columns: 1fr;
            }
            
            .stats-grid {
                grid-template-columns: repeat(2, 1fr);
            }
            
            .controls-bar {
                flex-direction: column;
                align-items: stretch;
                gap: 0.5rem;
            }
        }
    </style>
</head>
<body>
    <!-- Loading Overlay -->
    <div class="loading-overlay" id="loading-overlay">
        <div class="loading-spinner"></div>
    </div>
    
    <!-- Sidebar -->
    <div class="sidebar" id="sidebar">
        <a href="/" class="brand">
            <i class="bi bi-building"></i> Hotel Monitor Pro
        </a>
        
        <nav class="nav flex-column">
            <div class="nav-item">
                <a href="/" class="nav-link active" data-page="dashboard">
                    <i class="bi bi-speedometer2"></i> Dashboard
                    <span class="tooltip-text">Panel principal con métricas en tiempo real</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" data-page="precios">
                    <i class="bi bi-graph-up"></i> Precios
                    <span class="tooltip-text">Historial detallado de precios por hotel</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" data-page="status">
                    <i class="bi bi-activity"></i> Estado
                    <span class="tooltip-text">Estado del sistema y conectividad</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" onclick="forceRefresh()">
                    <i class="bi bi-arrow-clockwise"></i> Actualizar
                    <span class="tooltip-text">Forzar actualización de todos los datos</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" onclick="toggleAutoRefresh()">
                    <i class="bi bi-play-circle" id="auto-refresh-icon"></i> Auto-Refresh
                    <span class="tooltip-text">Activar/desactivar actualización automática</span>
                </a>
            </div>
        </nav>
    </div>
    
    <!-- Main Content -->
    <div class="main-content">
        <!-- Top Bar -->
        <div class="top-bar">
            <div>
                <h1 class="page-title" id="page-title">Dashboard</h1>
                <p class="text-muted mb-0" id="page-subtitle">Monitor en tiempo real</p>
            </div>
            <div class="d-flex align-items-center gap-3">
                <div class="live-indicator">
                    <div class="live-dot"></div>
                    <span>EN VIVO</span>
                </div>
                <button class="btn-modern btn-primary-modern" onclick="forceRefresh()">
                    <i class="bi bi-arrow-clockwise"></i> Refresh
                </button>
            </div>
        </div>
        
        <!-- Alerts Container -->
        <div id="alerts-container"></div>
        
        <!-- Controls Bar -->
        <div class="controls-bar">
            <button class="btn-modern btn-outline-modern" onclick="switchView('dashboard')">
                <i class="bi bi-speedometer2"></i> Dashboard
            </button>
            <button class="btn-modern btn-outline-modern" onclick="switchView('precios')">
                <i class="bi bi-graph-up"></i> Precios
            </button>
            <button class="btn-modern btn-outline-modern" onclick="switchView('status')">
                <i class="bi bi-activity"></i> Estado
            </button>
            
            <div class="refresh-timer">
                <div class="timer-circle" id="refresh-timer"></div>
                <span id="refresh-text">Actualizando cada 15s</span>
            </div>
        </div>
        
        <!-- Dashboard View -->
        <div id="dashboard-view" class="view-content">
            <!-- Stats Grid -->
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-building"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="total-hotels">0</div>
                    <div class="stat-label">Hoteles Monitoreados</div>
                    <div class="stat-change positive">
                        <i class="bi bi-arrow-up"></i>
                        <span>Todos activos</span>
                    </div>
                </div>
                
                <div class="stat-card success">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-currency-dollar"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="avg-price">$0</div>
                    <div class="stat-label">Precio Promedio</div>
                    <div class="stat-change" id="price-trend">
                        <i class="bi bi-dash"></i>
                        <span>Sin cambios</span>
                    </div>
                </div>
                
                <div class="stat-card warning">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-percent"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="avg-margin">25%</div>
                    <div class="stat-label">Margen Promedio</div>
                    <div class="stat-change positive">
                        <i class="bi bi-arrow-up"></i>
                        <span id="margin-gain">$0 ganancia</span>
                    </div>
                </div>
                
                <div class="stat-card info">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-clock"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="last-check">--:--</div>
                    <div class="stat-label">Última Consulta</div>
                    <div class="stat-change" id="next-check">
                        <i class="bi bi-clock"></i>
                        <span>Próxima en 15s</span>
                    </div>
                </div>
            </div>
            
            <!-- Content Grid -->
            <div class="content-grid">
                <!-- Price Chart -->
                <div class="chart-card">
                    <div class="chart-header">
                        <h3 class="chart-title">
                            <i class="bi bi-graph-up"></i>
                            Tendencia de Precios (Última Hora)
                        </h3>
                    </div>
                    <div class="chart-container">
                        <canvas id="priceChart"></canvas>
                    </div>
                </div>
                
                <!-- Hotels List -->
                <div class="hotel-list">
                    <h3 class="chart-title">
                        <i class="bi bi-building"></i>
                        Hoteles en Tiempo Real
                    </h3>
                    <div id="hotels-list-container">
                        <!-- Hotels will be loaded here -->
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Precios View -->
        <div id="precios-view" class="view-content" style="display: none;">
            <div class="chart-card">
                <div class="chart-header">
                    <h3 class="chart-title">
                        <i class="bi bi-table"></i>
                        Historial Detallado de Precios
                    </h3>
                </div>
                <div class="table-responsive">
                    <table class="table table-hover">
                        <thead>
                            <tr>
                                <th>🏨 Hotel</th>
                                <th>📅 Fecha</th>
                                <th>💵 Precio Original</th>
                                <th>💰 Precio Final</th>
                                <th>📈 Margen</th>
                                <th>💎 Ganancia</th>
                                <th>✅ Estado</th>
                                <th>🕒 Consultado</th>
                            </tr>
                        </thead>
                        <tbody id="precios-table-body">
                            <!-- Data will be loaded here -->
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
        
        <!-- Status View -->
        <div id="status-view" class="view-content" style="display: none;">
            <div class="stats-grid">
                <div class="stat-card success">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-database"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="db-records">0</div>
                    <div class="stat-label">Registros en BD</div>
                    <div class="stat-change positive">
                        <i class="bi bi-check-circle"></i>
                        <span>Base de datos OK</span>
                    </div>
                </div>
                
                <div class="stat-card info">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-wifi"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="api-status">OK</div>
                    <div class="stat-label">Estado API</div>
                    <div class="stat-change positive">
                        <i class="bi bi-check-circle"></i>
                        <span>Conectado</span>
                    </div>
                </div>
                
                <div class="stat-card warning">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-stopwatch"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="uptime">00:00:00</div>
                    <div class="stat-label">Tiempo Activo</div>
                    <div class="stat-change positive">
                        <i class="bi bi-play-circle"></i>
                        <span>Sistema estable</span>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Bootstrap JS -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    
    <script>
        // Global variables
        let priceChart;
        let autoRefreshEnabled = true;
        let refreshInterval;
        let lastUpdateTime = Date.now();
        let startTime = Date.now();
        
        // Initialize dashboard
        document.addEventListener('DOMContentLoaded', function() {
            initializeCharts();
            startAutoRefresh();
            loadInitialData();
            updateUptime();
            setInterval(updateUptime, 1000);
        });
        
        function initializeCharts() {
            const ctx = document.getElementById('priceChart').getContext('2d');
            priceChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Precio Promedio',
                        data: [],
                        borderColor: '#4f46e5',
                        backgroundColor: 'rgba(79, 70, 229, 0.1)',
                        tension: 0.4,
                        fill: true,
                        pointBackgroundColor: '#4f46e5',
                        pointBorderColor: '#ffffff',
                        pointBorderWidth: 2,
                        pointRadius: 4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: false
                        }
                    },
                    scales: {
                        x: {
                            display: true,
                            grid: {
                                display: false
                            }
                        },
                        y: {
                            display: true,
                            grid: {
                                color: '#f3f4f6'
                            },
                            ticks: {
                                callback: function(value) {
                                    return '$' + value.toLocaleString();
                                }
                            }
                        }
                    },
                    elements: {
                        point: {
                            hoverRadius: 8
                        }
                    }
                }
            });
        }
        
        function loadInitialData() {
            showLoading();
            
            Promise.all([
                fetch('/api/hotels').then(r => r.json()),
                fetch('/api/realtime-data').then(r => r.json()),
                fetch('/api/precios-detallados?page=1&per_page=20').then(r => r.json()),
                fetch('/api/status').then(r => r.json())
            ])
            .then(([hotelsData, realtimeData, pricesData, statusData]) => {
                updateDashboardStats(hotelsData, realtimeData, pricesData);
                updateHotelsList(hotelsData, realtimeData);
                updatePriceChart(pricesData);
                updatePreciosTable(pricesData);
                updateStatusView(statusData);
                hideLoading();
                showAlert('Dashboard actualizado correctamente', 'success', 3000);
            })
            .catch(error => {
                console.error('Error loading data:', error);
                showAlert('Error cargando datos: ' + error.message, 'danger');
                hideLoading();
            });
        }
        
        function updateDashboardStats(hotelsData, realtimeData, pricesData) {
            document.getElementById('total-hotels').textContent = hotelsData.hoteles?.length || 0;
            
            const avgPrice = realtimeData.precio_promedio || 0;
            document.getElementById('avg-price').textContent = '$' + avgPrice.toLocaleString('es-MX', {minimumFractionDigits: 0});
            
            const totalGain = realtimeData.ganancia_total || 0;
            document.getElementById('margin-gain').textContent = '$' + totalGain.toLocaleString('es-MX') + ' ganancia';
            
            const now = new Date();
            document.getElementById('last-check').textContent = now.toLocaleTimeString('es-MX', {
                hour: '2-digit',
                minute: '2-digit'
            });
            
            lastUpdateTime = Date.now();
        }
        
        function updateHotelsList(hotelsData, realtimeData) {
            const container = document.getElementById('hotels-list-container');
            
            if (!hotelsData.hoteles || hotelsData.hoteles.length === 0) {
                container.innerHTML = '<p class="text-muted text-center py-3">No hay hoteles configurados</p>';
                return;
            }
            
            const hotelsHtml = hotelsData.hoteles.map((hotel, index) => {
                const hotelData = realtimeData.hoteles_datos?.find(h => h.id === hotel.id);
                const lastPrice = hotelData?.ultimo_precio || 0;
                const avgPrice = hotelData?.precio_promedio || 0;
                const margin = hotel.aumento_porcentaje || 25;
                const finalPrice = lastPrice * (1 + margin / 100);
                const gain = finalPrice - lastPrice;
                
                const statusClass = hotelData ? 'status-online' : 'status-checking';
                const statusText = hotelData ? 'ONLINE' : 'CHECKING';
                
                return `
                    <div class="hotel-item">
                        <div class="hotel-info">
                            <div class="hotel-icon" style="background: ${getHotelColor(index)}">
                                ${hotel.nombre.charAt(0).toUpperCase()}
                            </div>
                            <div class="hotel-details">
                                <h6>${hotel.nombre}</h6>
                                <p>Último: ${new Date().toLocaleTimeString('es-MX', {hour: '2-digit', minute: '2-digit'})}</p>
                            </div>
                        </div>
                        <div class="hotel-stats">
                            <div class="price-display">$${finalPrice.toLocaleString('es-MX', {minimumFractionDigits: 0})}</div>
                            <div class="percentage-badge">${margin}% (+$${gain.toLocaleString('es-MX', {minimumFractionDigits: 0})})</div>
                            <div class="status-badge ${statusClass}" style="margin-top: 0.3rem;">${statusText}</div>
                        </div>
                    </div>
                `;
            }).join('');
            
            container.innerHTML = hotelsHtml;
        }
        
        function updatePriceChart(pricesData) {
            if (!pricesData.precios || pricesData.precios.length === 0) return;
            
            // Get last 12 data points for the chart
            const recentPrices = pricesData.precios.slice(0, 12).reverse();
            const labels = recentPrices.map((p, index) => {
                const date = new Date();
                date.setMinutes(date.getMinutes() - (12 - index) * 5); // Every 5 minutes
                return date.toLocaleTimeString('es-MX', {hour: '2-digit', minute: '2-digit'});
            });
            
            const prices = recentPrices.map(p => p.precio_con_aumento || p.precio_original || 0);
            
            priceChart.data.labels = labels;
            priceChart.data.datasets[0].data = prices;
            priceChart.update('none');
        }
        
        function updatePreciosTable(pricesData) {
            const tbody = document.getElementById('precios-table-body');
            
            if (!pricesData.precios || pricesData.precios.length === 0) {
                tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4">No hay datos disponibles</td></tr>';
                return;
            }
            
            const html = pricesData.precios.slice(0, 15).map(precio => {
                const priceOriginal = precio.precio_original || 0;
                const priceFinal = precio.precio_con_aumento || 0;
                const margin = precio.aumento_porcentaje || 0;
                const gain = precio.ganancia || 0;
                
                const statusBadge = getStatusBadge(precio.availability_status);
                const timeago = getTimeAgo(precio.fecha_obtencion);
                
                return `
                    <tr>
                        <td><strong>${precio.hotel_id}</strong></td>
                        <td>${precio.fecha_estancia}</td>
                        <td class="text-success">$${priceOriginal.toLocaleString('es-MX')}</td>
                        <td class="text-primary">$${priceFinal.toLocaleString('es-MX')}</td>
                        <td><span class="percentage-badge">${margin}%</span></td>
                        <td class="text-warning">$${gain.toLocaleString('es-MX')}</td>
                        <td>${statusBadge}</td>
                        <td><small class="text-muted">${timeago}</small></td>
                    </tr>
                `;
            }).join('');
            
            tbody.innerHTML = html;
        }
        
        function updateStatusView(statusData) {
            document.getElementById('db-records').textContent = statusData.database?.total_records || 0;
            document.getElementById('api-status').textContent = statusData.status || 'Unknown';
        }
        
        function getStatusBadge(status) {
            switch(status) {
                case 'available':
                    return '<span class="status-badge status-online">Disponible</span>';
                case 'unavailable':
                    return '<span class="status-badge status-offline">No Disponible</span>';
                default:
                    return '<span class="status-badge status-checking">Verificando</span>';
            }
        }
        
        function getHotelColor(index) {
            const colors = ['#4f46e5', '#059669', '#d97706', '#dc2626', '#7c3aed', '#0891b2'];
            return colors[index % colors.length];
        }
        
        function getTimeAgo(dateString) {
            const now = new Date();
            const date = new Date(dateString);
            const diffMs = now - date;
            const diffMins = Math.floor(diffMs / 60000);
            
            if (diffMins < 1) return 'Ahora';
            if (diffMins < 60) return `${diffMins}m`;
            const diffHours = Math.floor(diffMins / 60);
            if (diffHours < 24) return `${diffHours}h`;
            return `${Math.floor(diffHours / 24)}d`;
        }
        
        function switchView(viewName) {
            // Hide all views
            document.querySelectorAll('.view-content').forEach(view => {
                view.style.display = 'none';
            });
            
            // Show selected view
            document.getElementById(viewName + '-view').style.display = 'block';
            
            // Update navigation
            document.querySelectorAll('.nav-link').forEach(link => {
                link.classList.remove('active');
            });
            document.querySelector(`[data-page="${viewName}"]`).classList.add('active');
            
            // Update page title
            const titles = {
                dashboard: 'Dashboard',
                precios: 'Precios Detallados',
                status: 'Estado del Sistema'
            };
            
            const subtitles = {
                dashboard: 'Monitor en tiempo real',
                precios: 'Historial y análisis de precios',
                status: 'Estado de conectividad y rendimiento'
            };
            
            document.getElementById('page-title').textContent = titles[viewName];
            document.getElementById('page-subtitle').textContent = subtitles[viewName];
        }
        
        function startAutoRefresh() {
            if (refreshInterval) clearInterval(refreshInterval);
            
            refreshInterval = setInterval(() => {
                if (autoRefreshEnabled) {
                    loadInitialData();
                }
                updateCountdown();
            }, 15000); // Every 15 seconds
            
            updateCountdown();
        }
        
        function updateCountdown() {
            const elapsed = Date.now() - lastUpdateTime;
            const remaining = Math.max(0, 15000 - elapsed);
            const seconds = Math.ceil(remaining / 1000);
            
            document.getElementById('refresh-text').textContent = 
                autoRefreshEnabled ? `Próxima actualización en ${seconds}s` : 'Auto-refresh desactivado';
        }
        
        function toggleAutoRefresh() {
            autoRefreshEnabled = !autoRefreshEnabled;
            const icon = document.getElementById('auto-refresh-icon');
            
            if (autoRefreshEnabled) {
                icon.className = 'bi bi-pause-circle';
                showAlert('Auto-refresh activado', 'success', 2000);
            } else {
                icon.className = 'bi bi-play-circle';
                showAlert('Auto-refresh desactivado', 'warning', 2000);
            }
            
            updateCountdown();
        }
        
        function forceRefresh() {
            lastUpdateTime = Date.now();
            loadInitialData();
        }
        
        function updateUptime() {
            const now = Date.now();
            const uptime = now - startTime;
            const hours = Math.floor(uptime / 3600000);
            const minutes = Math.floor((uptime % 3600000) / 60000);
            const seconds = Math.floor((uptime % 60000) / 1000);
            
            document.getElementById('uptime').textContent = 
                `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
        }
        
        function showLoading() {
            document.getElementById('loading-overlay').style.display = 'flex';
        }
        
        function hideLoading() {
            document.getElementById('loading-overlay').style.display = 'none';
        }
        
        function showAlert(message, type, duration = 5000) {
            const alertsContainer = document.getElementById('alerts-container');
            const alertId = 'alert-' + Date.now();
            
            const alertHtml = `
                <div id="${alertId}" class="alert alert-${type} alert-modern alert-dismissible fade show" role="alert">
                    <i class="bi bi-${type === 'success' ? 'check-circle' : type === 'danger' ? 'exclamation-triangle' : 'info-circle'}"></i>
                    ${message}
                    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                </div>
            `;
            
            alertsContainer.insertAdjacentHTML('beforeend', alertHtml);
            
            if (duration > 0) {
                setTimeout(() => {
                    const alert = document.getElementById(alertId);
                    if (alert) {
                        const bsAlert = new bootstrap.Alert(alert);
                        bsAlert.close();
                    }
                }, duration);
            }
        }
        
        // Initialize countdown timer
        setInterval(updateCountdown, 1000);
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """Página principal del panel de control"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/hotels', methods=['GET'])
def get_hotels():
    """Obtiene la lista de hoteles configurados"""
    try:
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                
            # Agregar información de última actualización
            config['ultima_actualizacion'] = datetime.now().isoformat()
            
            return jsonify(config)
        else:
            return jsonify({"hoteles": [], "configuracion_global": {}})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/hotels', methods=['POST'])
def add_hotel():
    """Agrega un nuevo hotel a la configuración"""
    try:
        data = request.get_json()
        
        # Validar datos requeridos
        if not data.get('nombre') or not data.get('url'):
            return jsonify({"success": False, "error": "Nombre y URL son requeridos"}), 400
        
        # Cargar configuración existente
        config = {"hoteles": [], "configuracion_global": {}}
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
        
        # Generar ID único
        hotel_id = f"hotel_{len(config['hoteles']) + 1}"
        
        # Crear nuevo hotel
        nuevo_hotel = {
            "id": hotel_id,
            "nombre": data['nombre'],
            "url": data['url'],
            "dias_adelante": data.get('dias_adelante', 20),
            "aumento_porcentaje": data.get('aumento_porcentaje', 25),
            "activo": data.get('activo', True),
            "fecha_agregado": datetime.now().isoformat()
        }
        
        config['hoteles'].append(nuevo_hotel)
        
        # Guardar configuración
        with open('hoteles_config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        return jsonify({"success": True, "hotel_id": hotel_id})
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/realtime-data')
def get_realtime_data():
    """Obtiene datos en tiempo real de todos los hoteles"""
    try:
        # Obtener estadísticas generales de la base de datos
        import sqlite3
        
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            
            # Estadísticas generales
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_registros,
                    COUNT(DISTINCT hotel_id) as hoteles_unicos,
                    AVG(precio_original) as precio_promedio,
                    MIN(precio_original) as precio_minimo,
                    MAX(precio_original) as precio_maximo,
                    SUM(ganancia) as ganancia_total
                FROM precios_historicos 
                WHERE precio_original IS NOT NULL
                AND fecha_obtencion >= datetime('now', '-1 hour')
            """)
            
            stats = cursor.fetchone()
            
            # Datos por hotel (últimas 24 horas)
            cursor.execute("""
                SELECT 
                    hotel_id,
                    COUNT(*) as total_precios,
                    AVG(precio_original) as precio_promedio,
                    MAX(fecha_obtencion) as ultima_actualizacion,
                    (SELECT precio_original FROM precios_historicos p2 
                     WHERE p2.hotel_id = precios_historicos.hotel_id 
                     ORDER BY fecha_obtencion DESC LIMIT 1) as ultimo_precio
                FROM precios_historicos 
                WHERE precio_original IS NOT NULL
                AND fecha_obtencion >= datetime('now', '-24 hours')
                GROUP BY hotel_id
                ORDER BY ultima_actualizacion DESC
            """)
            
            hoteles_data = cursor.fetchall()
            
        # Cargar nombres de hoteles
        hoteles_nombres = {}
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                for hotel in config.get('hoteles', []):
                    hoteles_nombres[hotel['id']] = hotel['nombre']
        
        # Formatear datos de hoteles
        hoteles_formateados = []
        for hotel_data in hoteles_data:
            hotel_id, total, promedio, ultima_act, ultimo_precio = hotel_data
            hoteles_formateados.append({
                'id': hotel_id,
                'nombre': hoteles_nombres.get(hotel_id, hotel_id),
                'total_precios': total,
                'precio_promedio': round(promedio, 2) if promedio else 0,
                'ultima_actualizacion': ultima_act,
                'ultimo_precio': round(ultimo_precio, 2) if ultimo_precio else 0,
                'estado': 'Activo'
            })
        
        return jsonify({
            'total_registros': stats[0] if stats else 0,
            'hoteles_unicos': stats[1] if stats else 0,
            'precio_promedio': round(stats[2], 2) if stats and stats[2] else 0,
            'precio_minimo': round(stats[3], 2) if stats and stats[3] else 0,
            'precio_maximo': round(stats[4], 2) if stats and stats[4] else 0,
            'ganancia_total': round(stats[5], 2) if stats and stats[5] else 0,
            'hoteles_datos': hoteles_formateados,
            'ultima_actualizacion': datetime.now().isoformat()
        })
        
    except Exception as e:
        print(f"ERROR en get_realtime_data: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/api/precios-detallados')
def get_precios_detallados():
    """Obtiene precios detallados con filtros y paginación"""
    try:
        # Obtener parámetros de la consulta
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 50)), 100)  # Máximo 100
        hotel_id = request.args.get('hotel_id', '')
        date_from = request.args.get('date_from', '')
        date_to = request.args.get('date_to', '')
        
        # Construir la consulta con filtros
        where_conditions = []
        params = []
        
        if hotel_id:
            where_conditions.append("hotel_id = ?")
            params.append(hotel_id)
            
        if date_from:
            where_conditions.append("fecha_estancia >= ?")
            params.append(date_from)
            
        if date_to:
            where_conditions.append("fecha_estancia <= ?")
            params.append(date_to)
        
        where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
        
        # Obtener total de registros para paginación
        count_query = f"SELECT COUNT(*) FROM precios_historicos {where_clause}"
        
        import sqlite3
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(count_query, params)
            total_records = cursor.fetchone()[0]
        
        # Calcular paginación
        total_pages = (total_records + per_page - 1) // per_page
        offset = (page - 1) * per_page
        
        # Obtener datos con paginación
        data_query = f"""
            SELECT hotel_id, fecha_estancia, precio_original, precio_con_aumento,
                   aumento_porcentaje, ganancia, fecha_obtencion, url_consulta,
                   availability_status, status_mensaje
            FROM precios_historicos 
            {where_clause}
            ORDER BY fecha_obtencion DESC
            LIMIT ? OFFSET ?
        """
        
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(data_query, params + [per_page, offset])
            
            columns = ['hotel_id', 'fecha_estancia', 'precio_original', 'precio_con_aumento',
                      'aumento_porcentaje', 'ganancia', 'fecha_obtencion', 'url_consulta',
                      'availability_status', 'status_mensaje']
            
            precios = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        # Calcular estadísticas para los datos filtrados
        stats_query = f"""
            SELECT 
                COUNT(*) as total_registros,
                AVG(precio_original) as precio_promedio,
                MIN(precio_original) as precio_minimo,
                MAX(precio_original) as precio_maximo,
                SUM(ganancia) as ganancia_total
            FROM precios_historicos 
            {where_clause}
        """
        
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(stats_query, params)
            stats_row = cursor.fetchone()
            
            estadisticas = {
                'total_registros': stats_row[0] or 0,
                'precio_promedio': stats_row[1] or 0,
                'precio_minimo': stats_row[2] or 0,
                'precio_maximo': stats_row[3] or 0,
                'ganancia_total': stats_row[4] or 0
            }
        
        return jsonify({
            'precios': precios,
            'estadisticas': estadisticas,
            'paginacion': {
                'pagina_actual': page,
                'total_paginas': total_pages,
                'total_registros': total_records,
                'registros_por_pagina': per_page
            }
        })
        
    except Exception as e:
        print(f"ERROR en get_precios_detallados: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/status')
def status():
    """Estado del sistema"""
    try:
        # Verificar estado de la base de datos
        db_status = "OK"
        total_records = 0
        try:
            import sqlite3
            with sqlite3.connect(db.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM precios_historicos")
                total_records = cursor.fetchone()[0]
        except Exception as e:
            db_status = f"Error: {str(e)}"
        
        # Verificar estado del servicio de monitoreo
        monitor_status = "OK" if monitor_service and hasattr(monitor_service, 'running') and monitor_service.running else "Stopped"
        
        return jsonify({
            "status": "OK",
            "database": {
                "status": db_status,
                "total_records": total_records
            },
            "monitor_service": {
                "status": monitor_status,
                "running": monitor_service.running if monitor_service and hasattr(monitor_service, 'running') else False
            },
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({"status": "Error", "error": str(e)}), 500

def start_monitor_service():
    """Inicia el servicio de monitoreo en un hilo separado"""
    global monitor_service
    try:
        monitor_service = HotelMonitorService()
        if hasattr(monitor_service, 'start_monitoring'):
            monitor_service.start_monitoring()
            print("✅ Servicio de monitoreo iniciado correctamente")
        else:
            print("⚠️ Servicio de monitoreo disponible pero no iniciado")
    except Exception as e:
        print(f"❌ Error iniciando servicio de monitoreo: {e}")

if __name__ == '__main__':
    print("🚀 INICIANDO HOTEL MONITOR PRO")
    print("=" * 60)
    print("📱 Dashboard: http://localhost:5000")
    print("🔧 API REST: http://localhost:5000/api/")
    print("📊 Estado: http://localhost:5000/api/status")
    print("=" * 60)
    
    # Inicializar base de datos
    db = HotelPriceDatabase()
    
    # Iniciar servicio de monitoreo en hilo separado
    monitor_thread = threading.Thread(target=start_monitor_service, daemon=True)
    monitor_thread.start()
    
    # Iniciar aplicación Flask
    app.run(host='0.0.0.0', port=5000, debug=False)
