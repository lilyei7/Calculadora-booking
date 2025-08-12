// ===================================
// HOTEL MONITOR PRO - APLICACION PRINCIPAL
// ===================================

console.log('🚀 Hotel Monitor Pro - JavaScript cargado correctamente');

// Variables globales
let priceChart;
let currentView = 'dashboard';

// Inicializar aplicacion cuando el DOM este listo
document.addEventListener('DOMContentLoaded', function() {
    console.log('✅ DOM cargado - Inicializando aplicacion');
    
    // Inicializar componentes principales
    initializeApp();
    initializeChart();
    loadInitialData();
    setActiveNavLink('dashboard');
    
    console.log('🎯 Aplicacion inicializada correctamente');
});

// Cargar datos iniciales
function loadInitialData() {
    console.log('📊 Cargando datos iniciales...');
    
    // Cargar vista por defecto (dashboard) cuando esté disponible
    if (typeof showView === 'function') {
        showView('dashboard');
    } else {
        // Si showView no está disponible, cargar datos directamente
        setTimeout(() => {
            if (typeof showView === 'function') {
                showView('dashboard');
            }
        }, 100);
    }
    
    // Cargar datos del dashboard inmediatamente
    loadDashboardData();
    
    // Pre-cargar hoteles para que estén disponibles cuando se necesiten
    if (typeof loadHotelsList === 'function') {
        loadHotelsList();
    }
    
    console.log('✅ Datos iniciales cargados');
}

// Cargar datos específicos del dashboard
function loadDashboardData() {
    console.log('🏠 Cargando datos del dashboard...');
    
    // Cargar estadísticas generales
    loadDashboardStats();
    
    // Cargar lista de hoteles en tiempo real
    loadHotelsRealTimeList();
    
    // Cargar datos para gráficos
    if (typeof loadPriceChart === 'function') {
        loadPriceChart();
    }
    
    // Actualizar última consulta
    updateLastCheckTime();
}

// Cargar estadísticas del dashboard
function loadDashboardStats() {
    // Obtener estadísticas de hoteles
    fetch('/api/hotels')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const totalHotels = data.hoteles.length;
                const activeHotels = data.hoteles.filter(h => h.activo).length;
                
                document.getElementById('total-hotels').textContent = totalHotels;
                
                console.log(`📊 Hoteles cargados: ${totalHotels} (${activeHotels} activos)`);
            }
        })
        .catch(error => {
            console.error('❌ Error cargando estadísticas de hoteles:', error);
        });
    
    // Obtener estadísticas de precios
    fetch('/api/precios-detallados?per_page=100')
        .then(response => response.json())
        .then(data => {
            if (data.success && data.precios.length > 0) {
                const precios = data.precios;
                
                // Calcular precio promedio
                const preciosValidos = precios.filter(p => p.precio_original > 0);
                if (preciosValidos.length > 0) {
                    const avgPrice = preciosValidos.reduce((sum, p) => sum + p.precio_original, 0) / preciosValidos.length;
                    document.getElementById('avg-price').textContent = `$${Math.round(avgPrice)}`;
                    
                    // Calcular ganancia total
                    const totalGanancia = preciosValidos.reduce((sum, p) => sum + (p.precio_con_margen - p.precio_original), 0);
                    document.getElementById('margin-gain').textContent = `$${Math.round(totalGanancia)} ganancia`;
                }
                
                console.log(`💰 Precios procesados: ${preciosValidos.length} registros`);
            }
        })
        .catch(error => {
            console.error('❌ Error cargando estadísticas de precios:', error);
        });
}

// Cargar lista de hoteles en tiempo real
function loadHotelsRealTimeList() {
    const hotelsList = document.getElementById('hotels-list');
    
    if (!hotelsList) return;
    
    // Obtener hoteles y sus últimos precios
    Promise.all([
        fetch('/api/hotels').then(r => r.json()),
        fetch('/api/precios-detallados?per_page=50').then(r => r.json())
    ])
    .then(([hotelesData, preciosData]) => {
        if (hotelesData.success && preciosData.success) {
            const hoteles = hotelesData.hoteles;
            const precios = preciosData.precios;
            
            if (hoteles.length === 0) {
                hotelsList.innerHTML = `
                    <div class="flex items-center justify-center py-8 text-gray-500">
                        <div class="text-center">
                            <i class="bi bi-building text-2xl mb-2"></i>
                            <p class="font-medium">No hay hoteles configurados</p>
                            <button onclick="openAddHotelModal()" class="mt-2 text-blue-400 hover:text-blue-300 text-sm">
                                <i class="bi bi-plus-circle mr-1"></i>
                                Agregar primer hotel
                            </button>
                        </div>
                    </div>
                `;
                return;
            }
            
            // Crear HTML para cada hotel
            let hotelesHtml = '';
            
            hoteles.forEach(hotel => {
                // Buscar último precio del hotel
                const ultimoPrecio = precios.find(p => p.hotel_id === hotel.id);
                
                const statusClass = hotel.activo ? 'bg-green-500' : 'bg-gray-500';
                const statusText = hotel.activo ? 'Activo' : 'Inactivo';
                
                const precioText = ultimoPrecio ? `$${ultimoPrecio.precio_original}` : 'Sin datos';
                const fechaText = ultimoPrecio ? new Date(ultimoPrecio.fecha_obtencion).toLocaleDateString() : '--';
                
                hotelesHtml += `
                    <div class="relative bg-gradient-to-r from-gray-800 to-gray-700 border border-gray-600 rounded-xl p-4 hover:shadow-lg hover:shadow-blue-500/10 transition-all duration-300 group">
                        <!-- Status indicator -->
                        <div class="absolute top-2 right-2">
                            <div class="w-3 h-3 ${statusClass} rounded-full ${hotel.activo ? 'animate-pulse' : ''}"></div>
                        </div>
                        
                        <!-- Hotel info -->
                        <div class="pr-8">
                            <h4 class="text-white font-semibold text-sm mb-1 group-hover:text-blue-300 transition-colors">${hotel.nombre}</h4>
                            <p class="text-gray-400 text-xs mb-3">${hotel.ubicacion || 'Sin ubicación'}</p>
                            
                            <!-- Price and status row -->
                            <div class="flex items-center justify-between mb-2">
                                <span class="text-xs px-2 py-1 rounded-full ${hotel.activo ? 'bg-green-500/20 text-green-400' : 'bg-gray-500/20 text-gray-400'}">${statusText}</span>
                                <span class="text-lg font-bold text-green-400">${precioText}</span>
                            </div>
                            
                            <!-- Last update -->
                            <div class="flex items-center justify-between text-xs text-gray-500">
                                <span class="flex items-center">
                                    <i class="bi bi-clock mr-1"></i>
                                    ${fechaText}
                                </span>
                                ${ultimoPrecio ? `<span class="text-blue-400">+25% = $${ultimoPrecio.precio_con_margen}</span>` : ''}
                            </div>
                        </div>
                        
                        <!-- Action buttons -->
                        <div class="absolute bottom-2 right-2 flex space-x-1 opacity-0 group-hover:opacity-100 transition-opacity">
                            <button onclick="editHotel('${hotel.id}')" class="p-1 bg-blue-600 hover:bg-blue-700 text-white rounded text-xs transition-colors">
                                <i class="bi bi-pencil"></i>
                            </button>
                            <button onclick="deleteHotel('${hotel.id}')" class="p-1 bg-red-600 hover:bg-red-700 text-white rounded text-xs transition-colors">
                                <i class="bi bi-trash"></i>
                            </button>
                        </div>
                    </div>
                `;
            });
            
            hotelsList.innerHTML = hotelesHtml;
            console.log(`🏨 Lista de hoteles actualizada: ${hoteles.length} hoteles`);
        }
    })
    .catch(error => {
        console.error('❌ Error cargando lista de hoteles:', error);
        hotelsList.innerHTML = `
            <div class="text-center py-8 text-red-400">
                <i class="bi bi-exclamation-triangle text-2xl mb-2"></i>
                <p>Error cargando hoteles</p>
            </div>
        `;
    });
}

// Actualizar hora de última consulta
function updateLastCheckTime() {
    const now = new Date();
    const timeString = now.toLocaleTimeString('es-MX', { 
        hour: '2-digit', 
        minute: '2-digit' 
    });
    
    const lastCheckElement = document.getElementById('last-check');
    if (lastCheckElement) {
        lastCheckElement.textContent = timeString;
    }
}

// Scraping rápido (1 día)
function startQuickScraping() {
    console.log('⚡ Iniciando scraping rápido...');
    
    // Mostrar indicador de carga
    const button = event.target.closest('button');
    const originalContent = button.innerHTML;
    button.innerHTML = '<div class="loading-spinner inline-block mr-2"></div>Procesando...';
    button.disabled = true;
    
    // Mostrar notificación
    showNotification('Iniciando scraping rápido para mañana...', 'info');
    
    // Ejecutar scraping
    fetch('/api/scraping/start', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            days: 1,
            all_hotels: true
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification(`✅ Scraping completado! ${data.hoteles_procesados} hoteles procesados`, 'success');
            
            // Actualizar dashboard
            setTimeout(() => {
                loadDashboardData();
            }, 1000);
        } else {
            showNotification(`❌ Error en scraping: ${data.error || 'Error desconocido'}`, 'error');
        }
    })
    .catch(error => {
        console.error('Error en scraping rápido:', error);
        showNotification('❌ Error de conexión durante el scraping', 'error');
    })
    .finally(() => {
        // Restaurar botón
        setTimeout(() => {
            button.innerHTML = originalContent;
            button.disabled = false;
        }, 2000);
    });
}

// Función para mostrar notificaciones
function showNotification(message, type = 'info') {
    // Crear elemento de notificación
    const notification = document.createElement('div');
    const bgColor = {
        'success': 'bg-green-600',
        'error': 'bg-red-600',
        'info': 'bg-blue-600',
        'warning': 'bg-yellow-600'
    }[type] || 'bg-gray-600';
    
    notification.className = `fixed top-4 right-4 ${bgColor} text-white px-6 py-3 rounded-lg shadow-lg z-50 transform translate-x-full transition-transform duration-300`;
    notification.innerHTML = `
        <div class="flex items-center">
            <span class="mr-3">${message}</span>
            <button onclick="this.parentElement.parentElement.remove()" class="text-white hover:text-gray-300">
                <i class="bi bi-x"></i>
            </button>
        </div>
    `;
    
    document.body.appendChild(notification);
    
    // Mostrar notificación
    setTimeout(() => {
        notification.classList.remove('translate-x-full');
    }, 100);
    
    // Auto-remover después de 5 segundos
    setTimeout(() => {
        notification.classList.add('translate-x-full');
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 300);
    }, 5000);
}

// Inicializar aplicacion
function initializeApp() {
    // Configurar manejadores de eventos globales
    window.addEventListener('resize', handleWindowResize);
    
    // Configurar actualizacion automatica cada 30 segundos
    setInterval(refreshCurrentView, 30000);
    
    console.log('⚙️ Configuracion global aplicada');
}

// Manejar redimensionamiento de ventana
function handleWindowResize() {
    if (priceChart) {
        priceChart.resize();
    }
}

// Refrescar vista actual automaticamente
function refreshCurrentView() {
    if (currentView && currentView !== 'dashboard') {
        loadViewData(currentView);
        console.log('🔄 Vista actualizada automaticamente:', currentView);
    }
}

// Inicializar gráficos principales
function initializeChart() {
    console.log('📊 Inicializando graficos...');
    
    if (typeof Chart !== 'undefined') {
        // Configurar tema oscuro por defecto
        Chart.defaults.color = '#D1D5DB';
        Chart.defaults.borderColor = '#374151';
        
        // Inicializar gráficos específicos si las funciones existen
        if (typeof createPriceChart === 'function') {
            createPriceChart();
        }
        if (typeof createComparisonChart === 'function') {
            createComparisonChart();
        }
        if (typeof createTrendChart === 'function') {
            createTrendChart();
        }
        
        console.log('✅ Graficos inicializados');
    } else {
        console.warn('⚠️ Chart.js no disponible');
    }
}

// Función global para refrescar datos
function refreshData() {
    console.log('🔄 Refrescando datos...');
    showLoading();
    
    // Obtener la vista actual y recargar sus datos
    const currentView = getCurrentView();
    loadViewData(currentView);
    
    // Actualizar timestamp de última actualización
    updateLastRefreshTime();
    
    hideLoading();
    showNotification('Datos actualizados correctamente', 'success');
}

// Función para obtener la vista actual
function getCurrentView() {
    const activeNavLink = document.querySelector('.nav-link.active');
    if (activeNavLink) {
        const onclick = activeNavLink.getAttribute('onclick');
        if (onclick) {
            const match = onclick.match(/showView\('([^']+)'\)/);
            return match ? match[1] : 'dashboard';
        }
    }
    return 'dashboard';
}

// Actualizar tiempo de última actualización
function updateLastRefreshTime() {
    const timestampElements = document.querySelectorAll('[id$="-timestamp"], .last-update');
    const currentTime = formatDate(new Date().toISOString());
    
    timestampElements.forEach(element => {
        element.textContent = `Última actualización: ${currentTime}`;
    });
}

// =============== SISTEMA DE CONTADOR DE SCRAPING EN TIEMPO REAL ===============
let contadorInterval = null;
let scrapingStatusInterval = null;

// Inicializar contador de tiempo real
function inicializarContadorTiempoReal() {
    console.log('⏰ Inicializando contador de tiempo real...');
    
    // Verificar si estamos en la vista de scraping o dashboard
    const currentView = getCurrentView();
    if (currentView === 'scraping' || currentView === 'dashboard') {
        iniciarContadorTiempoReal();
        iniciarMonitoreoStatus();
    }
}

// Iniciar contador de tiempo real
function iniciarContadorTiempoReal() {
    // Limpiar contador anterior si existe
    if (contadorInterval) {
        clearInterval(contadorInterval);
    }
    
    // Obtener tiempo inicial
    actualizarTiempoRestante();
    
    // Actualizar cada segundo
    contadorInterval = setInterval(() => {
        actualizarTiempoRestante();
    }, 1000);
    
    console.log('✅ Contador de tiempo real iniciado');
}

// Detener contador de tiempo real
function detenerContadorTiempoReal() {
    if (contadorInterval) {
        clearInterval(contadorInterval);
        contadorInterval = null;
    }
    if (scrapingStatusInterval) {
        clearInterval(scrapingStatusInterval);
        scrapingStatusInterval = null;
    }
    console.log('⏹️ Contador de tiempo real detenido');
}

// Actualizar tiempo restante
async function actualizarTiempoRestante() {
    try {
        const response = await fetch('/api/scraping/tiempo-restante');
        const data = await response.json();
        
        if (data.success) {
            // Actualizar elementos del contador
            const contadorElementos = [
                'tiempo-restante-contador',
                'tiempo-proximo-scraping',
                'scraping-countdown',
                'next-scraping-timer'
            ];
            
            contadorElementos.forEach(id => {
                const elemento = document.getElementById(id);
                if (elemento) {
                    elemento.textContent = data.formato_humano;
                    
                    // Añadir clases de estilo según el tiempo restante
                    elemento.className = elemento.className.replace(/text-(green|yellow|red)-\d+/g, '');
                    if (data.tiempo_restante <= 30) {
                        elemento.classList.add('text-red-500', 'animate-pulse');
                    } else if (data.tiempo_restante <= 120) {
                        elemento.classList.add('text-yellow-500');
                    } else {
                        elemento.classList.add('text-green-500');
                    }
                }
            });
            
            // Actualizar próximo scraping
            const proximoElementos = ['proximo-scraping-hora', 'next-scraping-time'];
            proximoElementos.forEach(id => {
                const elemento = document.getElementById(id);
                if (elemento && data.proximo_scraping !== 'No programado') {
                    elemento.textContent = data.proximo_scraping;
                }
            });
            
            // Si el tiempo llegó a 0, recargar datos
            if (data.tiempo_restante <= 0 && data.scraping_activo) {
                setTimeout(() => {
                    refreshData();
                    showNotification('Scraping automático ejecutado', 'info');
                }, 2000);
            }
        }
    } catch (error) {
        console.error('❌ Error actualizando tiempo restante:', error);
    }
}

// Monitorear status general del scraping
function iniciarMonitoreoStatus() {
    // Limpiar monitoreo anterior si existe
    if (scrapingStatusInterval) {
        clearInterval(scrapingStatusInterval);
    }
    
    // Obtener status inicial
    actualizarStatusScraping();
    
    // Actualizar cada 30 segundos
    scrapingStatusInterval = setInterval(() => {
        actualizarStatusScraping();
    }, 30000);
}

// Actualizar status del scraping
async function actualizarStatusScraping() {
    try {
        const response = await fetch('/api/scraping/status');
        const data = await response.json();
        
        if (data.success) {
            // Actualizar indicadores de estado
            const estadoElementos = ['scraping-status-indicator', 'auto-scraping-status'];
            estadoElementos.forEach(id => {
                const elemento = document.getElementById(id);
                if (elemento) {
                    if (data.scraping_activo) {
                        elemento.textContent = 'Activo';
                        elemento.className = 'px-2 py-1 text-xs rounded-full bg-green-100 text-green-800';
                    } else {
                        elemento.textContent = 'Inactivo';
                        elemento.className = 'px-2 py-1 text-xs rounded-full bg-gray-100 text-gray-800';
                    }
                }
            });
            
            // Actualizar intervalo configurado
            const intervaloElementos = ['intervalo-configurado', 'current-interval'];
            intervaloElementos.forEach(id => {
                const elemento = document.getElementById(id);
                if (elemento) {
                    elemento.textContent = `${data.intervalo_minutos} min`;
                }
            });
            
            // Actualizar último scraping
            if (data.ultimo_scraping !== 'Nunca') {
                const ultimoElementos = ['ultimo-scraping-hora', 'last-scraping-time'];
                ultimoElementos.forEach(id => {
                    const elemento = document.getElementById(id);
                    if (elemento) {
                        elemento.textContent = data.ultimo_scraping;
                    }
                });
            }
            
            // ========== NUEVA FUNCIONALIDAD: MOSTRAR PROGRESO ==========
            actualizarProgresoScraping(data.progreso);
        }
    } catch (error) {
        console.error('❌ Error actualizando status de scraping:', error);
    }
}

// Nueva función para actualizar el progreso del scraping
function actualizarProgresoScraping(progreso) {
    // Buscar elementos de progreso en todas las vistas
    const elementosProgreso = {
        'progress-bar': progreso.porcentaje,
        'progress-text': `${progreso.porcentaje}%`,
        'current-hotel': progreso.hotel_actual,
        'hotels-processed': `${progreso.hoteles_procesados}/${progreso.total_hoteles}`,
        'scraping-message': progreso.mensaje,
        'progress-percentage': progreso.porcentaje
    };
    
    // Actualizar elementos si existen
    Object.keys(elementosProgreso).forEach(id => {
        const elemento = document.getElementById(id);
        if (elemento) {
            if (id === 'progress-bar') {
                elemento.style.width = `${elementosProgreso[id]}%`;
                // Cambiar color según el progreso
                if (elementosProgreso[id] === 100) {
                    elemento.className = 'h-full bg-green-500 rounded-full transition-all duration-500';
                } else if (progreso.ejecutando) {
                    elemento.className = 'h-full bg-blue-500 rounded-full transition-all duration-500';
                } else {
                    elemento.className = 'h-full bg-gray-400 rounded-full transition-all duration-500';
                }
            } else {
                elemento.textContent = elementosProgreso[id];
            }
        }
    });
    
    // Mostrar/ocultar sección de progreso según el estado
    const seccionProgreso = document.getElementById('scraping-progress-section');
    if (seccionProgreso) {
        if (progreso.ejecutando) {
            seccionProgreso.classList.remove('hidden');
            seccionProgreso.classList.add('animate-pulse');
        } else {
            seccionProgreso.classList.add('hidden');
            seccionProgreso.classList.remove('animate-pulse');
        }
    }
    
    // Actualizar indicador visual en el dashboard
    const indicadorDashboard = document.getElementById('dashboard-scraping-indicator');
    if (indicadorDashboard) {
        if (progreso.ejecutando) {
            indicadorDashboard.innerHTML = `
                <div class="flex items-center space-x-2">
                    <div class="w-3 h-3 bg-blue-500 rounded-full animate-pulse"></div>
                    <span class="text-sm text-blue-500">Scrapeando: ${progreso.hotel_actual}</span>
                </div>
            `;
        } else {
            indicadorDashboard.innerHTML = `
                <div class="flex items-center space-x-2">
                    <div class="w-3 h-3 bg-green-500 rounded-full"></div>
                    <span class="text-sm text-green-500">En espera</span>
                </div>
            `;
        }
    }
}

// Función para aplicar configuración y ejecutar scraping
async function aplicarConfiguracionYScrapear() {
    try {
        showLoading();
        
        const response = await fetch('/api/scraping/aplicar-configuracion', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification(`Configuración aplicada y scraping ejecutado para ${data.hoteles_procesados} hoteles`, 'success');
            
            // Actualizar contadores inmediatamente
            setTimeout(() => {
                actualizarTiempoRestante();
                actualizarStatusScraping();
                refreshData();
            }, 1000);
        } else {
            showNotification(`Error: ${data.error}`, 'error');
        }
    } catch (error) {
        console.error('❌ Error aplicando configuración:', error);
        showNotification('Error aplicando configuración', 'error');
    } finally {
        hideLoading();
    }
}

// Función para toggle del scraping automático
async function toggleScrapingAutomatico() {
    try {
        const response = await fetch('/api/scraping/toggle-automatico', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification(data.message, 'success');
            
            // Actualizar interfaz según el nuevo estado
            if (data.scraping_activo) {
                iniciarContadorTiempoReal();
                iniciarMonitoreoStatus();
            } else {
                detenerContadorTiempoReal();
            }
            
            // Actualizar status inmediatamente
            setTimeout(() => {
                actualizarStatusScraping();
            }, 500);
        } else {
            showNotification(`Error: ${data.error}`, 'error');
        }
    } catch (error) {
        console.error('❌ Error toggle scraping automático:', error);
        showNotification('Error controlando scraping automático', 'error');
    }
}

// Inicializar contador cuando se cambie a vista relevante
function onViewChange(viewName) {
    if (viewName === 'scraping' || viewName === 'dashboard' || viewName === 'configuracion') {
        setTimeout(() => {
            inicializarContadorTiempoReal();
        }, 500);
    } else {
        detenerContadorTiempoReal();
    }
}

// Función mejorada para guardar configuración global
async function saveGlobalConfig() {
    try {
        const interval = document.getElementById('scraping-interval').value;
        const margin = document.getElementById('profit-margin').value;
        const defaultDays = document.getElementById('default-days').value;
        
        showLoading();
        
        const response = await fetch('/api/config', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                configuracion_global: {
                    intervalo_minutos: parseInt(interval),
                    margen_ganancia: parseFloat(margin),
                    dias_scraping_defecto: parseInt(defaultDays)
                }
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification('Configuración guardada exitosamente', 'success');
            
            // Mostrar opciones para aplicar configuración
            if (data.solicitar_scraping) {
                mostrarDialogoAplicarConfiguracion();
            }
            
            // Actualizar contadores con nueva configuración
            setTimeout(() => {
                actualizarTiempoRestante();
                actualizarStatusScraping();
            }, 1000);
        } else {
            showNotification(`Error: ${data.error}`, 'error');
        }
    } catch (error) {
        console.error('❌ Error guardando configuración:', error);
        showNotification('Error guardando configuración', 'error');
    } finally {
        hideLoading();
    }
}

// Mostrar diálogo para aplicar configuración
function mostrarDialogoAplicarConfiguracion() {
    if (confirm('¿Deseas aplicar la nueva configuración y ejecutar un scraping inmediato?')) {
        aplicarConfiguracionYScrapear();
    }
}

// Hook para inicializar contador al cargar página
document.addEventListener('DOMContentLoaded', function() {
    // Esperar un poco para que todo esté inicializado
    setTimeout(() => {
        inicializarContadorTiempoReal();
    }, 2000);
});

// Limpiar intervalos al salir de la página
window.addEventListener('beforeunload', function() {
    detenerContadorTiempoReal();
});

// =============== FUNCIONES AUXILIARES PARA CONFIGURACIÓN ===============
// Validar intervalo de scraping
function validarIntervalo(input) {
    const valor = parseInt(input.value);
    if (valor < 1) {
        input.value = 1;
        showNotification('El intervalo mínimo es 1 minuto', 'warning');
    } else if (valor > 1440) {
        input.value = 1440;
        showNotification('El intervalo máximo es 1440 minutos (24 horas)', 'warning');
    }
    
    // Mostrar advertencia para intervalos muy cortos
    if (valor < 5) {
        showNotification('Intervalos muy cortos pueden sobrecargar el servidor', 'warning');
    }
}

// Establecer intervalos rápidos
function setQuickInterval(minutos) {
    const input = document.getElementById('scraping-interval');
    if (input) {
        input.value = minutos;
        
        // Mostrar feedback visual
        const botones = document.querySelectorAll('button[onclick^="setQuickInterval"]');
        botones.forEach(btn => {
            btn.classList.remove('ring-2', 'ring-white');
        });
        
        // Resaltar botón seleccionado
        event.target.classList.add('ring-2', 'ring-white');
        
        setTimeout(() => {
            event.target.classList.remove('ring-2', 'ring-white');
        }, 1000);
        
        showNotification(`Intervalo establecido en ${minutos} minuto${minutos > 1 ? 's' : ''}`, 'info');
    }
}

// Cargar configuración al abrir la vista de administración
function cargarConfiguracionActual() {
    fetch('/api/config')
        .then(response => response.json())
        .then(data => {
            if (data.success && data.configuracion_global) {
                const config = data.configuracion_global;
                
                // Cargar valores en los inputs
                const intervaloInput = document.getElementById('scraping-interval');
                const margenInput = document.getElementById('profit-margin');
                const diasInput = document.getElementById('default-days');
                
                if (intervaloInput) intervaloInput.value = config.intervalo_minutos || 5;
                if (margenInput) margenInput.value = config.margen_ganancia || 25;
                if (diasInput) diasInput.value = config.dias_scraping_defecto || 20;
                
                console.log('✅ Configuración cargada:', config);
            }
        })
        .catch(error => {
            console.error('❌ Error cargando configuración:', error);
        });
}

// Función para inicializar scraping automático al cargar la aplicación
function inicializarScrapingAutomatico() {
    fetch('/api/scraping/toggle-automatico', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            console.log('🤖 Scraping automático:', data.message);
            if (data.scraping_activo) {
                inicializarContadorTiempoReal();
            }
        }
    })
    .catch(error => {
        console.error('❌ Error inicializando scraping automático:', error);
    });
}

// Función para manejar cambios de vista con contador
function handleViewChange(viewName) {
    // Cargar configuración si se abre administración
    if (viewName === 'configuracion') {
        setTimeout(() => {
            cargarConfiguracionActual();
        }, 500);
    }
    
    // Manejar contador según la vista
    onViewChange(viewName);
}

// Inicializar todo al cargar la página
document.addEventListener('DOMContentLoaded', function() {
    // Esperar a que todo esté cargado
    setTimeout(() => {
        // Inicializar scraping automático si no está activo
        inicializarScrapingAutomatico();
        
        // Cargar configuración actual
        cargarConfiguracionActual();
    }, 3000);
});
// ==============================================================================
