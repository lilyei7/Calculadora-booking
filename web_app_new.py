from flask import Flask, request, jsonify, render_template_string
import json
import os
from datetime import datetime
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
    <title>🏨 Hotel Monitor Dashboard</title>
    
    <!-- Bootstrap 5 CSS -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <!-- Bootstrap Icons -->
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
    <!-- Chart.js -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <!-- Custom Fonts -->
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    
    <style>
        :root {
            --primary-color: #3b82f6;
            --secondary-color: #8b5cf6;
            --success-color: #10b981;
            --warning-color: #f59e0b;
            --danger-color: #ef4444;
            --dark-color: #1f2937;
            --light-color: #f8fafc;
            --border-color: #e5e7eb;
            --text-primary: #111827;
            --text-secondary: #6b7280;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: var(--text-primary);
        }
        
        .dashboard-container {
            background: var(--light-color);
            min-height: 100vh;
            padding: 2rem;
        }
        
        .sidebar {
            background: var(--dark-color);
            color: white;
            min-height: 100vh;
            position: fixed;
            left: 0;
            top: 0;
            width: 250px;
            padding: 1.5rem;
            z-index: 1000;
        }
        
        .sidebar .brand {
            font-size: 1.5rem;
            font-weight: 700;
            margin-bottom: 2rem;
            color: white;
            text-decoration: none;
        }
        
        .sidebar .nav-item {
            margin-bottom: 0.5rem;
        }
        
        .sidebar .nav-link {
            color: #d1d5db;
            padding: 0.75rem 1rem;
            border-radius: 0.5rem;
            text-decoration: none;
            display: flex;
            align-items: center;
            gap: 0.75rem;
            transition: all 0.2s;
        }
        
        .sidebar .nav-link:hover,
        .sidebar .nav-link.active {
            background: var(--primary-color);
            color: white;
        }
        
        .main-content {
            margin-left: 250px;
            padding: 2rem;
        }
        
        .top-bar {
            background: white;
            border-radius: 1rem;
            padding: 1.5rem;
            margin-bottom: 2rem;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
            display: flex;
            justify-content: between;
            align-items: center;
        }
        
        .page-title {
            font-size: 2rem;
            font-weight: 700;
            color: var(--text-primary);
            margin: 0;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        
        .stat-card {
            background: white;
            border-radius: 1rem;
            padding: 1.5rem;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
            border: 1px solid var(--border-color);
            transition: transform 0.2s, box-shadow 0.2s;
        }
        
        .stat-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        }
        
        .stat-card .stat-icon {
            width: 48px;
            height: 48px;
            border-radius: 0.75rem;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5rem;
            margin-bottom: 1rem;
        }
        
        .stat-card.primary .stat-icon {
            background: rgba(59, 130, 246, 0.1);
            color: var(--primary-color);
        }
        
        .stat-card.success .stat-icon {
            background: rgba(16, 185, 129, 0.1);
            color: var(--success-color);
        }
        
        .stat-card.warning .stat-icon {
            background: rgba(245, 158, 11, 0.1);
            color: var(--warning-color);
        }
        
        .stat-card.secondary .stat-icon {
            background: rgba(139, 92, 246, 0.1);
            color: var(--secondary-color);
        }
        
        .stat-value {
            font-size: 2.5rem;
            font-weight: 700;
            color: var(--text-primary);
            margin-bottom: 0.25rem;
        }
        
        .stat-label {
            color: var(--text-secondary);
            font-size: 0.875rem;
            font-weight: 500;
        }
        
        .stat-change {
            font-size: 0.75rem;
            font-weight: 600;
            margin-top: 0.5rem;
            display: flex;
            align-items: center;
            gap: 0.25rem;
        }
        
        .stat-change.positive {
            color: var(--success-color);
        }
        
        .stat-change.negative {
            color: var(--danger-color);
        }
        
        .charts-grid {
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        
        .chart-card {
            background: white;
            border-radius: 1rem;
            padding: 1.5rem;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
            border: 1px solid var(--border-color);
        }
        
        .chart-title {
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--text-primary);
            margin-bottom: 1rem;
        }
        
        .table-card {
            background: white;
            border-radius: 1rem;
            padding: 1.5rem;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
            border: 1px solid var(--border-color);
        }
        
        .table-card .table {
            margin-bottom: 0;
        }
        
        .table-card .table thead th {
            border-top: none;
            font-weight: 600;
            color: var(--text-secondary);
            font-size: 0.875rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        
        .badge-status {
            padding: 0.375rem 0.75rem;
            border-radius: 0.5rem;
            font-size: 0.75rem;
            font-weight: 600;
        }
        
        .badge-available {
            background: rgba(16, 185, 129, 0.1);
            color: var(--success-color);
        }
        
        .badge-unavailable {
            background: rgba(239, 68, 68, 0.1);
            color: var(--danger-color);
        }
        
        .badge-unknown {
            background: rgba(245, 158, 11, 0.1);
            color: var(--warning-color);
        }
        
        .btn-custom {
            padding: 0.75rem 1.5rem;
            border-radius: 0.5rem;
            font-weight: 600;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            transition: all 0.2s;
        }
        
        .btn-primary-custom {
            background: var(--primary-color);
            color: white;
            border: 1px solid var(--primary-color);
        }
        
        .btn-primary-custom:hover {
            background: #2563eb;
            transform: translateY(-1px);
        }
        
        .refresh-indicator {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            color: var(--text-secondary);
            font-size: 0.875rem;
        }
        
        .loading-spinner {
            width: 1rem;
            height: 1rem;
            border: 2px solid var(--border-color);
            border-top: 2px solid var(--primary-color);
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .alert-modern {
            border-radius: 0.75rem;
            border: none;
            padding: 1rem 1.5rem;
            margin-bottom: 1.5rem;
        }
        
        @media (max-width: 768px) {
            .sidebar {
                transform: translateX(-100%);
            }
            
            .main-content {
                margin-left: 0;
                padding: 1rem;
            }
            
            .charts-grid {
                grid-template-columns: 1fr;
            }
            
            .stats-grid {
                grid-template-columns: repeat(2, 1fr);
            }
        }
    </style>
</head>
<body>
    <!-- Sidebar -->
    <div class="sidebar">
        <a href="/" class="brand">
            <i class="bi bi-building"></i> Hotel Monitor
        </a>
        
        <nav class="nav flex-column">
            <div class="nav-item">
                <a href="/" class="nav-link active">
                    <i class="bi bi-speedometer2"></i> Dashboard
                </a>
            </div>
            <div class="nav-item">
                <a href="/precios" class="nav-link">
                    <i class="bi bi-graph-up"></i> Precios Detallados
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" onclick="refreshData()">
                    <i class="bi bi-arrow-clockwise"></i> Actualizar
                </a>
            </div>
            <div class="nav-item">
                <a href="/api/status" class="nav-link">
                    <i class="bi bi-gear"></i> Estado API
                </a>
            </div>
        </nav>
    </div>
    
    <!-- Main Content -->
    <div class="main-content">
        <!-- Top Bar -->
        <div class="top-bar">
            <div>
                <h1 class="page-title">Dashboard</h1>
                <p class="text-muted mb-0">Monitor de Hoteles en Tiempo Real</p>
            </div>
            <div class="d-flex align-items-center gap-3">
                <div class="refresh-indicator">
                    <i class="bi bi-clock"></i>
                    <span id="last-update-time">Actualizando...</span>
                </div>
                <button class="btn btn-primary-custom" onclick="refreshData()">
                    <i class="bi bi-arrow-clockwise"></i> Actualizar
                </button>
            </div>
        </div>
        
        <!-- Alerts -->
        <div id="alerts-container"></div>
        
        <!-- Stats Grid -->
        <div class="stats-grid">
            <div class="stat-card primary">
                <div class="stat-icon">
                    <i class="bi bi-building"></i>
                </div>
                <div class="stat-value" id="total-hotels">0</div>
                <div class="stat-label">Total Hoteles</div>
                <div class="stat-change positive">
                    <i class="bi bi-arrow-up"></i>
                    <span>+10% desde ayer</span>
                </div>
            </div>
            
            <div class="stat-card success">
                <div class="stat-icon">
                    <i class="bi bi-check-circle"></i>
                </div>
                <div class="stat-value" id="available-rooms">0</div>
                <div class="stat-label">Habitaciones Disponibles</div>
                <div class="stat-change positive">
                    <i class="bi bi-arrow-up"></i>
                    <span id="availability-change">+5% esta semana</span>
                </div>
            </div>
            
            <div class="stat-card warning">
                <div class="stat-icon">
                    <i class="bi bi-currency-dollar"></i>
                </div>
                <div class="stat-value" id="avg-price">$0</div>
                <div class="stat-label">Precio Promedio</div>
                <div class="stat-change negative">
                    <i class="bi bi-arrow-down"></i>
                    <span id="price-change">-2% vs mes pasado</span>
                </div>
            </div>
            
            <div class="stat-card secondary">
                <div class="stat-icon">
                    <i class="bi bi-graph-up"></i>
                </div>
                <div class="stat-value" id="total-records">0</div>
                <div class="stat-label">Registros en BD</div>
                <div class="stat-change positive">
                    <i class="bi bi-arrow-up"></i>
                    <span>+100 hoy</span>
                </div>
            </div>
        </div>
        
        <!-- Charts -->
        <div class="charts-grid">
            <div class="chart-card">
                <h3 class="chart-title">Tendencia de Precios</h3>
                <canvas id="priceChart" width="400" height="200"></canvas>
            </div>
            
            <div class="chart-card">
                <h3 class="chart-title">Disponibilidad</h3>
                <canvas id="availabilityChart" width="200" height="200"></canvas>
            </div>
        </div>
        
        <!-- Recent Activity Table -->
        <div class="table-card">
            <h3 class="chart-title">Actividad Reciente</h3>
            <div class="table-responsive">
                <table class="table table-hover">
                    <thead>
                        <tr>
                            <th>Hotel</th>
                            <th>Fecha</th>
                            <th>Precio</th>
                            <th>Estado</th>
                            <th>Última Actualización</th>
                        </tr>
                    </thead>
                    <tbody id="recent-activity">
                        <!-- Data will be loaded here -->
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    
    <!-- Bootstrap JS -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    
    <script>
        // Global variables
        let priceChart, availabilityChart;
        
        // Initialize dashboard
        document.addEventListener('DOMContentLoaded', function() {
            initializeCharts();
            loadDashboardData();
            setInterval(loadDashboardData, 30000); // Auto-refresh every 30 seconds
        });
        
        function initializeCharts() {
            // Price Chart
            const priceCtx = document.getElementById('priceChart').getContext('2d');
            priceChart = new Chart(priceCtx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Precio Promedio',
                        data: [],
                        borderColor: '#3b82f6',
                        backgroundColor: 'rgba(59, 130, 246, 0.1)',
                        tension: 0.4,
                        fill: true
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
                        y: {
                            beginAtZero: false,
                            ticks: {
                                callback: function(value) {
                                    return '$' + value.toLocaleString();
                                }
                            }
                        }
                    }
                }
            });
            
            // Availability Chart
            const availCtx = document.getElementById('availabilityChart').getContext('2d');
            availabilityChart = new Chart(availCtx, {
                type: 'doughnut',
                data: {
                    labels: ['Disponible', 'No Disponible', 'Desconocido'],
                    datasets: [{
                        data: [0, 0, 0],
                        backgroundColor: [
                            '#10b981',
                            '#ef4444',
                            '#f59e0b'
                        ],
                        borderWidth: 0
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        }
                    }
                }
            });
        }
        
        function loadDashboardData() {
            showLoading();
            
            Promise.all([
                fetch('/api/hotels').then(r => r.json()),
                fetch('/api/realtime-data').then(r => r.json()),
                fetch('/api/precios-detallados?page=1&per_page=10').then(r => r.json())
            ])
            .then(([hotelsData, realtimeData, pricesData]) => {
                updateStats(hotelsData, realtimeData, pricesData);
                updateCharts(pricesData);
                updateRecentActivity(pricesData.precios || []);
                hideLoading();
                updateLastUpdateTime();
            })
            .catch(error => {
                console.error('Error loading dashboard data:', error);
                showAlert('Error cargando datos del dashboard', 'danger');
                hideLoading();
            });
        }
        
        function updateStats(hotelsData, realtimeData, pricesData) {
            document.getElementById('total-hotels').textContent = hotelsData.hoteles?.length || 0;
            document.getElementById('total-records').textContent = pricesData.estadisticas?.total_registros || 0;
            
            const avgPrice = pricesData.estadisticas?.precio_promedio || 0;
            document.getElementById('avg-price').textContent = '$' + avgPrice.toLocaleString('es-MX', {minimumFractionDigits: 0});
            
            // Calculate available rooms (mock data for demo)
            const availableRooms = Math.floor(Math.random() * 100) + 50;
            document.getElementById('available-rooms').textContent = availableRooms;
        }
        
        function updateCharts(pricesData) {
            if (!pricesData.precios) return;
            
            // Update price chart with recent data
            const recentPrices = pricesData.precios.slice(0, 10).reverse();
            const labels = recentPrices.map(p => new Date(p.fecha_estancia).toLocaleDateString('es-MX'));
            const prices = recentPrices.map(p => p.precio_original || 0);
            
            priceChart.data.labels = labels;
            priceChart.data.datasets[0].data = prices;
            priceChart.update();
            
            // Update availability chart
            const availabilityStats = calculateAvailabilityStats(pricesData.precios);
            availabilityChart.data.datasets[0].data = [
                availabilityStats.available,
                availabilityStats.unavailable,
                availabilityStats.unknown
            ];
            availabilityChart.update();
        }
        
        function calculateAvailabilityStats(precios) {
            const stats = { available: 0, unavailable: 0, unknown: 0 };
            
            precios.forEach(precio => {
                if (precio.availability_status === 'available') {
                    stats.available++;
                } else if (precio.availability_status === 'unavailable') {
                    stats.unavailable++;
                } else {
                    stats.unknown++;
                }
            });
            
            return stats;
        }
        
        function updateRecentActivity(precios) {
            const tbody = document.getElementById('recent-activity');
            
            if (!precios || precios.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No hay datos disponibles</td></tr>';
                return;
            }
            
            const html = precios.slice(0, 8).map(precio => {
                const statusBadge = getStatusBadge(precio.availability_status);
                const priceFormatted = precio.precio_original ? 
                    '$' + precio.precio_original.toLocaleString('es-MX') : 
                    '<span class="text-muted">N/A</span>';
                
                return `
                    <tr>
                        <td><strong>${precio.hotel_id}</strong></td>
                        <td>${precio.fecha_estancia}</td>
                        <td>${priceFormatted}</td>
                        <td>${statusBadge}</td>
                        <td><small class="text-muted">${new Date(precio.fecha_obtencion).toLocaleString('es-MX')}</small></td>
                    </tr>
                `;
            }).join('');
            
            tbody.innerHTML = html;
        }
        
        function getStatusBadge(status) {
            switch(status) {
                case 'available':
                    return '<span class="badge-status badge-available"><i class="bi bi-check-circle"></i> Disponible</span>';
                case 'unavailable':
                    return '<span class="badge-status badge-unavailable"><i class="bi bi-x-circle"></i> No Disponible</span>';
                default:
                    return '<span class="badge-status badge-unknown"><i class="bi bi-question-circle"></i> Desconocido</span>';
            }
        }
        
        function refreshData() {
            loadDashboardData();
            showAlert('Datos actualizados correctamente', 'success', 3000);
        }
        
        function showLoading() {
            document.querySelector('.refresh-indicator .bi-clock').className = 'loading-spinner';
            document.getElementById('last-update-time').textContent = 'Actualizando...';
        }
        
        function hideLoading() {
            document.querySelector('.loading-spinner').className = 'bi bi-clock';
        }
        
        function updateLastUpdateTime() {
            const now = new Date();
            document.getElementById('last-update-time').textContent = 
                'Actualizado: ' + now.toLocaleTimeString('es-MX');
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
    </script>
</body>
</html>
"""

PRECIOS_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>📊 Precios Detallados - Hotel Monitor</title>
    
    <!-- Bootstrap 5 CSS -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <!-- Bootstrap Icons -->
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
    <!-- Custom Fonts -->
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    
    <style>
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        
        .container {
            background: #f8fafc;
            min-height: 100vh;
            padding: 2rem;
        }
        
        .header-card {
            background: white;
            border-radius: 1rem;
            padding: 2rem;
            margin-bottom: 2rem;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }
        
        .stats-row {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-bottom: 2rem;
        }
        
        .stat-card {
            background: white;
            border-radius: 0.75rem;
            padding: 1.5rem;
            text-align: center;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
        }
        
        .filters-card {
            background: white;
            border-radius: 1rem;
            padding: 1.5rem;
            margin-bottom: 2rem;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
        }
        
        .table-card {
            background: white;
            border-radius: 1rem;
            padding: 1.5rem;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
        }
        
        .badge-available {
            background: rgba(16, 185, 129, 0.1);
            color: #059669;
            padding: 0.375rem 0.75rem;
            border-radius: 0.5rem;
            font-size: 0.75rem;
            font-weight: 600;
        }
        
        .badge-unavailable {
            background: rgba(239, 68, 68, 0.1);
            color: #dc2626;
            padding: 0.375rem 0.75rem;
            border-radius: 0.5rem;
            font-size: 0.75rem;
            font-weight: 600;
        }
        
        .badge-unknown {
            background: rgba(245, 158, 11, 0.1);
            color: #d97706;
            padding: 0.375rem 0.75rem;
            border-radius: 0.5rem;
            font-size: 0.75rem;
            font-weight: 600;
        }
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <div class="header-card">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h1 class="h2 mb-1">📊 Precios Detallados</h1>
                    <p class="text-muted mb-0">Análisis completo de precios y disponibilidad</p>
                </div>
                <div>
                    <a href="/" class="btn btn-outline-primary me-2">
                        <i class="bi bi-house"></i> Dashboard
                    </a>
                    <button class="btn btn-primary" onclick="loadPrices()">
                        <i class="bi bi-arrow-clockwise"></i> Actualizar
                    </button>
                </div>
            </div>
        </div>
        
        <!-- Stats -->
        <div class="stats-row">
            <div class="stat-card">
                <div class="h3 text-primary mb-1" id="total-records">0</div>
                <div class="text-muted small">Total Registros</div>
            </div>
            <div class="stat-card">
                <div class="h3 text-success mb-1" id="avg-price">$0</div>
                <div class="text-muted small">Precio Promedio</div>
            </div>
            <div class="stat-card">
                <div class="h3 text-warning mb-1" id="min-price">$0</div>
                <div class="text-muted small">Precio Mínimo</div>
            </div>
            <div class="stat-card">
                <div class="h3 text-danger mb-1" id="max-price">$0</div>
                <div class="text-muted small">Precio Máximo</div>
            </div>
            <div class="stat-card">
                <div class="h3 text-info mb-1" id="total-gain">$0</div>
                <div class="text-muted small">Ganancia Total</div>
            </div>
        </div>
        
        <!-- Filters -->
        <div class="filters-card">
            <h5 class="mb-3">🔍 Filtros</h5>
            <div class="row g-3">
                <div class="col-md-3">
                    <label class="form-label">Hotel</label>
                    <select id="hotel-filter" class="form-select">
                        <option value="">Todos los hoteles</option>
                    </select>
                </div>
                <div class="col-md-3">
                    <label class="form-label">Fecha Desde</label>
                    <input type="date" id="date-from" class="form-control">
                </div>
                <div class="col-md-3">
                    <label class="form-label">Fecha Hasta</label>
                    <input type="date" id="date-to" class="form-control">
                </div>
                <div class="col-md-3 d-flex align-items-end gap-2">
                    <button id="apply-filters" class="btn btn-primary">
                        <i class="bi bi-funnel"></i> Aplicar
                    </button>
                    <button id="clear-filters" class="btn btn-outline-secondary">
                        <i class="bi bi-x-circle"></i> Limpiar
                    </button>
                </div>
            </div>
        </div>
        
        <!-- Table -->
        <div class="table-card">
            <div class="d-flex justify-content-between align-items-center mb-3">
                <h5 class="mb-0">💰 Historial de Precios</h5>
                <span class="text-muted small" id="showing-results">Mostrando resultados...</span>
            </div>
            
            <div class="table-responsive">
                <table class="table table-hover">
                    <thead class="table-light">
                        <tr>
                            <th>🏨 Hotel</th>
                            <th>📅 Fecha Estancia</th>
                            <th>💵 Precio Original</th>
                            <th>💰 Precio con Aumento</th>
                            <th>📈 % Aumento</th>
                            <th>💎 Ganancia</th>
                            <th>✅ Disponibilidad</th>
                            <th>🕒 Consultado</th>
                        </tr>
                    </thead>
                    <tbody id="prices-table-body">
                        <!-- Data will be loaded here -->
                    </tbody>
                </table>
            </div>
            
            <div class="d-flex justify-content-center mt-4">
                <nav id="pagination-nav">
                    <!-- Pagination will be loaded here -->
                </nav>
            </div>
        </div>
    </div>
    
    <!-- Bootstrap JS -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    
    <script>
        let currentPage = 1;
        let allHotels = [];

        document.addEventListener('DOMContentLoaded', function() {
            loadHotels();
            loadPrices();
            setupEventListeners();
            setDefaultDates();
        });

        function setDefaultDates() {
            const today = new Date();
            const weekAgo = new Date(today.getTime() - 7 * 24 * 60 * 60 * 1000);
            
            document.getElementById('date-from').value = weekAgo.toISOString().split('T')[0];
            document.getElementById('date-to').value = today.toISOString().split('T')[0];
        }

        function setupEventListeners() {
            document.getElementById('apply-filters').addEventListener('click', applyFilters);
            document.getElementById('clear-filters').addEventListener('click', clearFilters);
        }

        function loadHotels() {
            fetch('/api/hotels')
            .then(response => response.json())
            .then(data => {
                allHotels = data.hoteles || [];
                populateHotelFilter();
            })
            .catch(error => console.error('Error loading hotels:', error));
        }

        function populateHotelFilter() {
            const select = document.getElementById('hotel-filter');
            select.innerHTML = '<option value="">Todos los hoteles</option>';
            
            allHotels.forEach(hotel => {
                const option = document.createElement('option');
                option.value = hotel.id;
                option.textContent = hotel.nombre;
                select.appendChild(option);
            });
        }

        function applyFilters() {
            currentPage = 1;
            loadPrices();
        }

        function clearFilters() {
            document.getElementById('hotel-filter').value = '';
            document.getElementById('date-from').value = '';
            document.getElementById('date-to').value = '';
            currentPage = 1;
            loadPrices();
        }

        function loadPrices() {
            const params = new URLSearchParams({
                page: currentPage,
                per_page: 50
            });

            const hotelId = document.getElementById('hotel-filter').value;
            const dateFrom = document.getElementById('date-from').value;
            const dateTo = document.getElementById('date-to').value;

            if (hotelId) params.append('hotel_id', hotelId);
            if (dateFrom) params.append('date_from', dateFrom);
            if (dateTo) params.append('date_to', dateTo);

            fetch(`/api/precios-detallados?${params}`)
            .then(response => response.json())
            .then(data => {
                updateStats(data.estadisticas);
                updateTable(data.precios || []);
                updatePagination(data.paginacion);
                updateResultsInfo(data);
            })
            .catch(error => {
                console.error('Error loading prices:', error);
                showError('Error cargando datos de precios');
            });
        }

        function updateStats(stats) {
            if (!stats) return;
            
            document.getElementById('total-records').textContent = stats.total_registros || 0;
            document.getElementById('avg-price').textContent = '$' + (stats.precio_promedio || 0).toFixed(0);
            document.getElementById('min-price').textContent = '$' + (stats.precio_minimo || 0).toFixed(0);
            document.getElementById('max-price').textContent = '$' + (stats.precio_maximo || 0).toFixed(0);
            document.getElementById('total-gain').textContent = '$' + (stats.ganancia_total || 0).toFixed(0);
        }

        function updateTable(precios) {
            const tbody = document.getElementById('prices-table-body');
            
            if (!precios || precios.length === 0) {
                tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4">No hay datos disponibles</td></tr>';
                return;
            }

            const html = precios.map(precio => {
                const hotelName = allHotels.find(h => h.id === precio.hotel_id)?.nombre || precio.hotel_id;
                const fechaConsulta = new Date(precio.fecha_obtencion).toLocaleString('es-MX');
                
                let availabilityHtml = '';
                if (precio.availability_status === 'available') {
                    availabilityHtml = '<span class="badge-available"><i class="bi bi-check-circle"></i> Disponible</span>';
                } else if (precio.availability_status === 'unavailable') {
                    availabilityHtml = '<span class="badge-unavailable"><i class="bi bi-x-circle"></i> No disponible</span>';
                } else {
                    availabilityHtml = '<span class="badge-unknown"><i class="bi bi-question-circle"></i> Desconocido</span>';
                }
                
                if (precio.status_mensaje) {
                    availabilityHtml += `<br><small class="text-muted">${precio.status_mensaje}</small>`;
                }
                
                const precioOriginal = precio.precio_original ? 
                    `$${precio.precio_original.toLocaleString('es-MX')}` : 
                    '<span class="text-muted">-</span>';
                    
                const precioAumentado = precio.precio_con_aumento ? 
                    `$${precio.precio_con_aumento.toLocaleString('es-MX')}` : 
                    '<span class="text-muted">-</span>';
                    
                const ganancia = precio.ganancia ? 
                    `$${precio.ganancia.toLocaleString('es-MX')}` : 
                    '<span class="text-muted">-</span>';
                
                return `
                    <tr>
                        <td><strong>${hotelName}</strong></td>
                        <td>${precio.fecha_estancia}</td>
                        <td class="text-success">${precioOriginal}</td>
                        <td class="text-primary">${precioAumentado}</td>
                        <td>${precio.aumento_porcentaje || 0}%</td>
                        <td class="text-warning">${ganancia}</td>
                        <td>${availabilityHtml}</td>
                        <td><small class="text-muted">${fechaConsulta}</small></td>
                    </tr>
                `;
            }).join('');

            tbody.innerHTML = html;
        }

        function updatePagination(paginacion) {
            const nav = document.getElementById('pagination-nav');
            
            if (!paginacion || paginacion.total_paginas <= 1) {
                nav.innerHTML = '';
                return;
            }

            let html = '<ul class="pagination">';
            
            // Previous button
            if (paginacion.pagina_actual > 1) {
                html += `<li class="page-item"><a class="page-link" href="#" onclick="changePage(${paginacion.pagina_actual - 1})">Anterior</a></li>`;
            }

            // Page numbers
            const start = Math.max(1, paginacion.pagina_actual - 2);
            const end = Math.min(paginacion.total_paginas, paginacion.pagina_actual + 2);

            for (let i = start; i <= end; i++) {
                const activeClass = i === paginacion.pagina_actual ? 'active' : '';
                html += `<li class="page-item ${activeClass}"><a class="page-link" href="#" onclick="changePage(${i})">${i}</a></li>`;
            }

            // Next button
            if (paginacion.pagina_actual < paginacion.total_paginas) {
                html += `<li class="page-item"><a class="page-link" href="#" onclick="changePage(${paginacion.pagina_actual + 1})">Siguiente</a></li>`;
            }

            html += '</ul>';
            nav.innerHTML = html;
        }

        function updateResultsInfo(data) {
            const info = document.getElementById('showing-results');
            if (data.paginacion) {
                const start = ((data.paginacion.pagina_actual - 1) * 50) + 1;
                const end = Math.min(start + 49, data.estadisticas?.total_registros || 0);
                const total = data.estadisticas?.total_registros || 0;
                info.textContent = `Mostrando ${start}-${end} de ${total} registros`;
            }
        }

        function changePage(page) {
            currentPage = page;
            loadPrices();
        }

        function showError(message) {
            const tbody = document.getElementById('prices-table-body');
            tbody.innerHTML = `<tr><td colspan="8" class="text-center text-danger py-4">${message}</td></tr>`;
        }

        // Auto-refresh every 60 seconds
        setInterval(() => {
            loadPrices();
        }, 60000);
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """Página principal del panel de control"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/precios')
def precios():
    """Página dedicada para ver precios en tiempo real con filtros"""
    return render_template_string(PRECIOS_TEMPLATE)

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

@app.route('/api/hotels/<hotel_id>/toggle', methods=['POST'])
def toggle_hotel(hotel_id):
    """Activa o desactiva un hotel"""
    try:
        if not os.path.exists('hoteles_config.json'):
            return jsonify({"success": False, "error": "No hay configuración de hoteles"}), 404
        
        with open('hoteles_config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # Buscar el hotel
        hotel_encontrado = None
        for hotel in config['hoteles']:
            if hotel['id'] == hotel_id:
                hotel_encontrado = hotel
                break
        
        if not hotel_encontrado:
            return jsonify({"success": False, "error": "Hotel no encontrado"}), 404
        
        # Cambiar estado
        hotel_encontrado['activo'] = not hotel_encontrado.get('activo', True)
        
        # Guardar configuración
        with open('hoteles_config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        return jsonify({
            "success": True, 
            "activo": hotel_encontrado['activo']
        })
        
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
            """)
            
            stats = cursor.fetchone()
            
            # Datos por hotel
            cursor.execute("""
                SELECT 
                    hotel_id,
                    COUNT(*) as total_precios,
                    AVG(precio_original) as precio_promedio,
                    MAX(fecha_obtencion) as ultima_actualizacion,
                    MAX(precio_original) as ultimo_precio
                FROM precios_historicos 
                WHERE precio_original IS NOT NULL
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
        per_page = int(request.args.get('per_page', 50))
        hotel_id = request.args.get('hotel_id', '')
        date_from = request.args.get('date_from', '')
        date_to = request.args.get('date_to', '')
        
        # Construir la consulta con filtros
        where_conditions = []  # Removemos la restricción de solo 'success'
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
        monitor_status = "OK" if monitor_service and monitor_service.running else "Stopped"
        
        return jsonify({
            "status": "OK",
            "database": {
                "status": db_status,
                "total_records": total_records
            },
            "monitor_service": {
                "status": monitor_status,
                "running": monitor_service.running if monitor_service else False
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
        monitor_service.start_monitoring()
        print("✅ Servicio de monitoreo iniciado correctamente")
    except Exception as e:
        print(f"❌ Error iniciando servicio de monitoreo: {e}")

if __name__ == '__main__':
    print("🚀 INICIANDO APLICACIÓN WEB DE MONITOREO DE HOTELES")
    print("=" * 60)
    print("📱 Panel Web: http://localhost:5000")
    print("🔧 API REST: http://localhost:5000/api/")
    print("📊 Estado: http://localhost:5000/api/status")
    print("=" * 60)
    
    # Inicializar base de datos
    db = HotelPriceDatabase()
    
    # Iniciar servicio de monitoreo en hilo separado
    monitor_thread = threading.Thread(target=start_monitor_service, daemon=True)
    monitor_thread.start()
    
    # Iniciar aplicación Flask
    app.run(host='0.0.0.0', port=5000, debug=True)
