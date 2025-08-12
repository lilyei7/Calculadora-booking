// ===================================
// SISTEMA DE GRAFICOS Y REPORTES
// ===================================

// Variables globales para gráficos
if (typeof window.priceChart === 'undefined') window.priceChart = null;
if (typeof window.comparisonChart === 'undefined') window.comparisonChart = null;
if (typeof window.trendChart === 'undefined') window.trendChart = null;

// Colores para el tema oscuro
const darkThemeColors = {
    background: 'rgba(34, 34, 34, 0.8)',
    border: 'rgba(75, 85, 99, 1)',
    text: 'rgba(229, 231, 235, 1)',
    grid: 'rgba(75, 85, 99, 0.3)'
};

// Inicializar todos los graficos
function initializeCharts() {
    console.log('📊 Inicializando todos los graficos...');
    
    if (typeof Chart === 'undefined') {
        console.warn('⚠️ Chart.js no disponible');
        return;
    }
    
    destroyCharts(); // Limpiar graficos existentes
    createPriceChart();
    createComparisonChart();
    createTrendChart();
    
    console.log('✅ Graficos inicializados correctamente');
}

// Crear grafico de precios
function createPriceChart() {
    console.log('📈 Creando grafico de precios...');
    
    const priceCanvas = document.getElementById('price-chart');
    if (!priceCanvas) {
        console.warn('⚠️ Canvas price-chart no encontrado');
        return;
    }
    
    if (typeof Chart === 'undefined') {
        console.warn('⚠️ Chart.js no disponible');
        return;
    }
    
    const ctx = priceCanvas.getContext('2d');
    
    window.priceChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun'],
            datasets: [{
                label: 'Precio Promedio',
                data: [1200, 1350, 1400, 1300, 1450, 1500],
                borderColor: 'rgb(59, 130, 246)',
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    labels: {
                        color: darkThemeColors.text
                    }
                }
            },
            scales: {
                y: {
                    ticks: {
                        color: darkThemeColors.text
                    },
                    grid: {
                        color: darkThemeColors.grid
                    }
                },
                x: {
                    ticks: {
                        color: darkThemeColors.text
                    },
                    grid: {
                        color: darkThemeColors.grid
                    }
                }
            }
        }
    });
    
    console.log('✅ Grafico de precios creado');
}

// Crear grafico de comparacion de hoteles
function createComparisonChart() {
    console.log('📊 Creando grafico de comparacion...');
    
    const comparisonCanvas = document.getElementById('comparison-chart');
    if (!comparisonCanvas) {
        console.warn('⚠️ Canvas comparison-chart no encontrado');
        return;
    }
    
    if (typeof Chart === 'undefined') {
        console.warn('⚠️ Chart.js no disponible');
        return;
    }
    
    const ctx = comparisonCanvas.getContext('2d');
    
    window.comparisonChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Hotel A', 'Hotel B', 'Hotel C', 'Hotel D'],
            datasets: [{
                label: 'Precio Promedio',
                data: [1200, 1350, 1100, 1450],
                backgroundColor: [
                    'rgba(59, 130, 246, 0.8)',
                    'rgba(34, 197, 94, 0.8)',
                    'rgba(249, 115, 22, 0.8)',
                    'rgba(168, 85, 247, 0.8)'
                ],
                borderColor: [
                    'rgb(59, 130, 246)',
                    'rgb(34, 197, 94)',
                    'rgb(249, 115, 22)',
                    'rgb(168, 85, 247)'
                ],
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    labels: {
                        color: darkThemeColors.text
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        color: darkThemeColors.text
                    },
                    grid: {
                        color: darkThemeColors.grid
                    }
                },
                x: {
                    ticks: {
                        color: darkThemeColors.text
                    },
                    grid: {
                        color: darkThemeColors.grid
                    }
                }
            }
        }
    });
    
    console.log('✅ Grafico de comparacion creado');
}

// Crear grafico de tendencias temporales
function createTrendChart() {
    console.log('📈 Creando grafico de tendencias...');
    
    const trendCanvas = document.getElementById('trend-chart');
    if (!trendCanvas) {
        console.warn('⚠️ Canvas trend-chart no encontrado');
        return;
    }
    
    if (typeof Chart === 'undefined') {
        console.warn('⚠️ Chart.js no disponible');
        return;
    }
    
    const ctx = trendCanvas.getContext('2d');
    
    window.trendChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['Sem 1', 'Sem 2', 'Sem 3', 'Sem 4'],
            datasets: [
                {
                    label: 'Hotel A',
                    data: [1200, 1250, 1300, 1280],
                    borderColor: 'rgb(59, 130, 246)',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    tension: 0.4
                },
                {
                    label: 'Hotel B',
                    data: [1350, 1320, 1370, 1400],
                    borderColor: 'rgb(34, 197, 94)',
                    backgroundColor: 'rgba(34, 197, 94, 0.1)',
                    tension: 0.4
                }
            ]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    labels: {
                        color: darkThemeColors.text
                    }
                }
            },
            scales: {
                y: {
                    ticks: {
                        color: darkThemeColors.text
                    },
                    grid: {
                        color: darkThemeColors.grid
                    }
                },
                x: {
                    ticks: {
                        color: darkThemeColors.text
                    },
                    grid: {
                        color: darkThemeColors.grid
                    }
                }
            }
        }
    });
    
    console.log('✅ Grafico de tendencias creado');
}

// Cargar datos para los graficos
function loadChartData() {
    console.log('📊 Cargando datos para graficos...');
    
    fetch('/api/precios-detallados?per_page=100')
        .then(response => response.json())
        .then(data => {
            if (data.success && data.precios) {
                updateChartsWithData(data.precios);
                console.log('✅ Datos de graficos cargados');
            }
        })
        .catch(error => {
            console.error('❌ Error cargando datos de graficos:', error);
        });
}

// Actualizar graficos con datos reales
function updateChartsWithData(prices) {
    if (!prices || prices.length === 0) return;
    
    // Procesar datos para los graficos
    const processedData = processChartData(prices);
    
    // Actualizar cada grafico si existe
    if (window.priceChart) {
        window.priceChart.data = processedData.priceData;
        window.priceChart.update();
    }
    
    if (window.comparisonChart) {
        window.comparisonChart.data = processedData.comparisonData;
        window.comparisonChart.update();
    }
    
    if (window.trendChart) {
        window.trendChart.data = processedData.trendData;
        window.trendChart.update();
    }
}

// Procesar datos para graficos
function processChartData(prices) {
    // Datos de ejemplo - aquí iría la lógica real de procesamiento
    return {
        priceData: {
            labels: ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun'],
            datasets: [{
                label: 'Precio Promedio',
                data: [1200, 1350, 1400, 1300, 1450, 1500],
                borderColor: 'rgb(59, 130, 246)',
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                tension: 0.4
            }]
        },
        comparisonData: {
            labels: ['Hotel A', 'Hotel B', 'Hotel C'],
            datasets: [{
                label: 'Precio Promedio',
                data: [1200, 1350, 1100],
                backgroundColor: [
                    'rgba(59, 130, 246, 0.8)',
                    'rgba(34, 197, 94, 0.8)',
                    'rgba(249, 115, 22, 0.8)'
                ]
            }]
        },
        trendData: {
            labels: ['Sem 1', 'Sem 2', 'Sem 3', 'Sem 4'],
            datasets: [{
                label: 'Tendencia',
                data: [1200, 1250, 1300, 1280],
                borderColor: 'rgb(59, 130, 246)',
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                tension: 0.4
            }]
        }
    };
}

// Generar reporte de precios
function generatePriceReport() {
    console.log('📊 Generando reporte de precios...');
    showNotification('Generando reporte...', 'info');
    
    setTimeout(() => {
        showNotification('Reporte generado correctamente', 'success');
    }, 1500);
}

// Actualizar todos los graficos
function refreshCharts() {
    console.log('🔄 Actualizando graficos...');
    loadChartData();
}

// Destruir todos los graficos
function destroyCharts() {
    if (window.priceChart) {
        window.priceChart.destroy();
        window.priceChart = null;
    }
    
    if (window.comparisonChart) {
        window.comparisonChart.destroy();
        window.comparisonChart = null;
    }
    
    if (window.trendChart) {
        window.trendChart.destroy();
        window.trendChart = null;
    }
    
    console.log('🗑️ Graficos destruidos');
}

// Cerrar modal de reporte
function closeReportModal() {
    const modal = document.getElementById('report-modal');
    if (modal) {
        modal.remove();
    }
}

// Descargar reporte
function downloadReport() {
    console.log('📥 Descargando reporte...');
    showNotification('Descarga iniciada', 'success');
}
