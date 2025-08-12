// ===================================
// SISTEMA DE NAVEGACION Y VISTAS
// ===================================

// Mostrar vista especifica
function showView(viewName) {
    console.log('🔄 Cambiando a vista:', viewName);
    
    // Ocultar todas las vistas
    document.querySelectorAll('.view-content').forEach(view => {
        view.classList.add('hidden');
    });
    
    // Mostrar vista seleccionada
    const targetView = document.getElementById(viewName + '-view');
    if (targetView) {
        targetView.classList.remove('hidden');
        currentView = viewName;
        setActiveNavLink(viewName);
        loadViewData(viewName);
        
        // Manejar funciones adicionales si están disponibles
        if (typeof handleViewChange === 'function') {
            handleViewChange(viewName);
        }
        
        console.log('✅ Vista cambiada exitosamente a:', viewName);
    } else {
        console.error('❌ Vista no encontrada:', viewName);
    }
}

// Establecer enlace de navegacion activo
function setActiveNavLink(viewName) {
    // Remover clase activa de todos los enlaces
    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.remove('bg-blue-600');
    });
    
    // Agregar clase activa al enlace actual
    const activeLink = document.querySelector(`[onclick="showView('${viewName}')"]`);
    if (activeLink) {
        activeLink.classList.add('bg-blue-600');
    }
}

// Cargar datos especificos de cada vista
function loadViewData(viewName) {
    console.log('📊 Cargando datos para vista:', viewName);
    
    switch(viewName) {
        case 'dashboard':
            loadDashboardData();
            break;
        case 'precios':
            initializePricesView();
            break;
        case 'hoteles':
            loadHotelesData();
            break;
        case 'prices':
        case 'precios':
            initializePricesView();
            break;
        case 'status':
        case 'estado':
            loadStatusData();
            break;
        case 'admin':
            loadAdminData();
            break;
        default:
            console.warn('⚠️ Vista no reconocida:', viewName);
    }
}

// Calcular precio promedio
function calculateAveragePrice(prices) {
    if (!prices || prices.length === 0) return 0;
    const total = prices.reduce((sum, price) => {
        const amount = parseFloat(price.precio) || 0;
        return sum + amount;
    }, 0);
    return (total / prices.length).toFixed(2);
}

// Actualizar estadisticas del dashboard
function updateDashboardStats(stats) {
    const elements = {
        'total-hotels': stats.total_hoteles || 0,
        'total-prices': stats.total_consultas || 0,
        'avg-price': '$' + (stats.precio_promedio || 0),
        'last-update': formatDate(stats.ultima_actualizacion || new Date())
    };
    
    Object.entries(elements).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    });
}

// Datos de precios
function loadPreciosData() {
    console.log('💰 Cargando datos de precios...');
    
    fetch('/api/precios-detallados?per_page=100')
        .then(response => {
            console.log('📡 Respuesta de precios recibida:', response.status);
            return response.json();
        })
        .then(data => {
            console.log('📦 Datos de precios recibidos:', data);
            if (data.success) {
                console.log('✅ Datos válidos, precios:', data.precios?.length, 'registros');
                console.log('📊 Estadísticas:', data.estadisticas);
                updatePricesDisplay(data.precios, data.estadisticas);
                console.log('✅ Datos de precios cargados');
            } else {
                console.error('❌ Error en respuesta de precios:', data.error);
                showNotification('Error: ' + data.error, 'error');
            }
        })
        .catch(error => {
            console.error('❌ Error cargando precios:', error);
            showNotification('Error cargando precios', 'error');
        });
}

// Aplicar filtros de precios
function applyFilters() {
    console.log('🔍 Aplicando filtros...');
    
    const filters = {
        hotel_id: document.getElementById('hotel-filter')?.value || '',
        date_from: document.getElementById('date-from')?.value || '',
        date_to: document.getElementById('date-to')?.value || '',
        min_price: document.getElementById('min-price')?.value || '',
        max_price: document.getElementById('max-price')?.value || ''
    };
    
    let queryParams = new URLSearchParams();
    Object.entries(filters).forEach(([key, value]) => {
        if (value) queryParams.append(key, value);
    });
    
    fetch(`/api/precios-detallados?${queryParams.toString()}`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updatePricesDisplay(data.precios, data.estadisticas);
                showNotification('Filtros aplicados correctamente', 'success');
            }
        })
        .catch(error => {
            console.error('❌ Error aplicando filtros:', error);
            showNotification('Error aplicando filtros', 'error');
        });
}

// Actualizar visualización de precios
function updatePricesDisplay(prices, stats) {
    console.log('🎨 updatePricesDisplay llamada con:', {
        prices: prices,
        pricesLength: prices?.length,
        stats: stats
    });
    
    const tableBody = document.getElementById('prices-table-body');
    const pricesCount = document.getElementById('prices-count');
    
    if (!tableBody) {
        console.error('❌ Table body prices-table-body no encontrado');
        return;
    }
    
    console.log('📋 Table body encontrado:', tableBody);
    
    if (!prices || prices.length === 0) {
        console.log('⚠️ No hay precios para mostrar');
        tableBody.innerHTML = `
            <tr>
                <td colspan="8" class="px-6 py-12 text-center text-gray-500">
                    <div class="flex flex-col items-center">
                        <i class="bi bi-info-circle text-3xl mb-4"></i>
                        <p class="text-lg font-medium">No hay datos disponibles</p>
                        <p class="text-sm">Agrega hoteles y ejecuta scraping para ver datos</p>
                    </div>
                </td>
            </tr>
        `;
        if (pricesCount) pricesCount.textContent = 'Mostrando 0 de 0 registros';
        return;
    }
    
    console.log('✅ Generando HTML para tabla con', prices.length, 'precios');
    console.log('🔍 Primer precio:', prices[0]);
    
    const htmlContent = prices.map((price, index) => {
        console.log(`📝 Procesando precio ${index}:`, price);
        
        const margen = price.precio_con_margen && price.precio_original ? 
            (((price.precio_con_margen - price.precio_original) / price.precio_original) * 100).toFixed(1) : 0;
        const ganancia = price.precio_con_margen && price.precio_original ? 
            (price.precio_con_margen - price.precio_original).toFixed(2) : 0;
        
        // Determinar el estado y color según el status
        let statusBadge = '';
        let priceDisplay = '';
        let marginDisplay = '';
        
        switch(price.status) {
            case 'precio_disponible':
                statusBadge = '<span class="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-green-100 text-green-800">✅ Disponible</span>';
                priceDisplay = `<span class="text-sm font-medium text-white">$${price.precio_original || 'N/A'}</span>`;
                marginDisplay = `<span class="text-sm font-bold text-green-400">$${price.precio_con_margen || 'N/A'}</span>`;
                break;
            case 'precio_no_extraible':
                statusBadge = '<span class="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-yellow-100 text-yellow-800">⚠️ Estimado</span>';
                priceDisplay = `<span class="text-sm font-medium text-yellow-400">~$${price.precio_original || 'N/A'}</span>`;
                marginDisplay = `<span class="text-sm font-bold text-yellow-400">~$${price.precio_con_margen || 'N/A'}</span>`;
                break;
            case 'fecha_no_disponible':
                statusBadge = '<span class="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-red-100 text-red-800">🚫 Sin disponibilidad</span>';
                priceDisplay = `<span class="text-sm text-gray-500">Sin precio</span>`;
                marginDisplay = `<span class="text-sm text-gray-500">N/A</span>`;
                break;
            case 'fecha_invalida':
                statusBadge = '<span class="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-purple-100 text-purple-800">📅 Fecha inválida</span>';
                priceDisplay = `<span class="text-sm text-gray-500">Fecha incorrecta</span>`;
                marginDisplay = `<span class="text-sm text-gray-500">N/A</span>`;
                break;
            case 'hotel_no_disponible':
                statusBadge = '<span class="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-gray-100 text-gray-800">🏨 Hotel cerrado</span>';
                priceDisplay = `<span class="text-sm text-gray-500">Hotel no operativo</span>`;
                marginDisplay = `<span class="text-sm text-gray-500">N/A</span>`;
                break;
            case 'error_conexion':
                statusBadge = '<span class="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-red-100 text-red-800">❌ Error conexión</span>';
                priceDisplay = `<span class="text-sm text-red-400">Error red</span>`;
                marginDisplay = `<span class="text-sm text-gray-500">N/A</span>`;
                break;
            default:
                statusBadge = '<span class="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-gray-100 text-gray-800">❓ Desconocido</span>';
                priceDisplay = `<span class="text-sm font-medium text-white">$${price.precio_original || 'N/A'}</span>`;
                marginDisplay = `<span class="text-sm font-bold text-green-400">$${price.precio_con_margen || 'N/A'}</span>`;
        }
        
        return `
            <tr class="hover:bg-gray-700 transition-colors duration-150">
                <td class="px-6 py-4 whitespace-nowrap">
                    <div class="text-sm font-medium text-white">${price.hotel_name || 'Hotel'}</div>
                    <div class="text-sm text-gray-400">ID: ${price.hotel_id || 'N/A'}</div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                    <div class="text-sm text-white">${formatDate(price.fecha_checkin) || 'N/A'}</div>
                    <div class="text-sm text-gray-400">Obtenido: ${formatDate(price.fecha_obtencion) || 'N/A'}</div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                    ${priceDisplay}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                    ${marginDisplay}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                    <span class="text-sm text-blue-400">${margen}%</span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                    <span class="text-sm text-green-400">$${ganancia}</span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                    ${statusBadge}
                    ${price.mensaje ? `<div class="text-xs text-gray-500 mt-1">${price.mensaje}</div>` : ''}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-400">
                    ${formatDate(price.fecha_obtencion) || 'N/A'}
                </td>
            </tr>
        `;
    }).join('');
    
    console.log('📄 HTML generado, longitud:', htmlContent.length);
    tableBody.innerHTML = htmlContent;
    console.log('✅ HTML insertado en table body');
    
    // Actualizar contador de registros
    if (pricesCount && stats) {
        pricesCount.textContent = `Mostrando ${prices.length} de ${stats.total_registros} registros`;
    }
    
    // Actualizar estadísticas
    if (stats) {
        console.log('📊 Actualizando estadísticas:', stats);
        updateStatsDisplay(stats);
    }
    
    console.log('✅ Display de precios actualizado completamente');
}

// Actualizar estadísticas
function updateStatsDisplay(stats) {
    const statsElements = {
        'total-results': stats.total_registros || 0,
        'current-page': stats.pagina_actual || 1,
        'total-pages': stats.total_paginas || 1
    };
    
    Object.entries(statsElements).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    });
}

// Datos de hoteles
function loadHotelesData() {
    console.log('🏨 Cargando datos de hoteles...');
    loadHotelsList();
}

// Datos del panel de administracion
function loadAdminData() {
    console.log('⚙️ Cargando datos de administracion...');
    loadSystemStatus();
    loadActivityLog();
    loadGlobalConfig();
    loadHotelesData();  // Agregar carga de hoteles
}

// Cargar estado del sistema
function loadSystemStatus() {
    console.log('🔧 Cargando estado del sistema...');
    
    Promise.all([
        fetch('/api/status'),
        fetch('/api/database/info'),
        fetch('/api/scraping/status')
    ])
    .then(responses => Promise.all(responses.map(response => response.json())))
    .then(([statusData, dbData, scrapingData]) => {
        updateSystemStatusDisplay({
            system_status: statusData.success ? 'online' : 'offline',
            database_info: dbData.success ? dbData : null,
            scraping_status: scrapingData.success ? scrapingData : null,
            last_check: new Date().toISOString()
        });
        console.log('✅ Estado del sistema actualizado');
    })
    .catch(error => {
        console.error('❌ Error cargando estado del sistema:', error);
        showNotification('Error cargando estado del sistema', 'error');
    });
}

// Actualizar visualización del estado del sistema
function updateSystemStatusDisplay(systemInfo) {
    const statusElements = {
        'system-status': systemInfo.system_status === 'online' ? '🟢 Online' : '🔴 Offline',
        'database-status': systemInfo.database_info ? '✅ Conectada' : '❌ Error',
        'scraping-status': systemInfo.scraping_status ? 
            (systemInfo.scraping_status.status === 'running' ? '🔄 Ejecutándose' : '⏸️ Detenido') : 
            '❓ Desconocido',
        'last-check': formatDate(systemInfo.last_check)
    };
    
    Object.entries(statusElements).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    });
}

// Cargar registro de actividades
function loadActivityLog() {
    console.log('📋 Cargando registro de actividades...');
    // Simular datos de actividad por ahora
    const mockActivities = [
        { timestamp: new Date().toISOString(), action: 'Sistema iniciado', user: 'Sistema' },
        { timestamp: new Date(Date.now() - 300000).toISOString(), action: 'Hotel agregado', user: 'Admin' },
        { timestamp: new Date(Date.now() - 600000).toISOString(), action: 'Scraping ejecutado', user: 'Sistema' }
    ];
    
    updateActivityLogDisplay(mockActivities);
}

// Actualizar visualización del registro de actividades
function updateActivityLogDisplay(activities) {
    const container = document.getElementById('activity-log');
    if (!container) return;
    
    container.innerHTML = activities.map(activity => `
        <div class="flex justify-between items-center p-2 border-b border-gray-700">
            <span class="text-sm text-gray-300">${activity.action}</span>
            <span class="text-xs text-gray-500">${formatDate(activity.timestamp)}</span>
        </div>
    `).join('');
}

// Cargar configuración global
function loadGlobalConfig() {
    console.log('⚙️ Cargando configuración global...');
    
    fetch('/api/config')
        .then(response => response.json())
        .then(data => {
            console.log('📦 Datos de configuración recibidos:', data);
            if (data.success) {
                updateConfigDisplay(data.configuracion_global || {});
                console.log('✅ Configuración global cargada');
            }
        })
        .catch(error => {
            console.error('❌ Error cargando configuración:', error);
            showNotification('Error cargando configuración', 'error');
        });
}

// Actualizar visualización de configuración
function updateConfigDisplay(config) {
    console.log('🔄 Actualizando campos de configuración:', config);
    
    // Actualizar campos de entrada con los valores cargados
    const scrapingInterval = document.getElementById('scraping-interval');
    if (scrapingInterval) {
        scrapingInterval.value = config.intervalo_minutos || 30;
        console.log('✅ Intervalo actualizado a:', scrapingInterval.value);
    } else {
        console.error('❌ Campo scraping-interval no encontrado');
    }
    
    const profitMargin = document.getElementById('profit-margin');
    if (profitMargin) {
        profitMargin.value = config.margen_ganancia || 25;
        console.log('✅ Margen actualizado a:', profitMargin.value);
    } else {
        console.error('❌ Campo profit-margin no encontrado');
    }
    
    const defaultDays = document.getElementById('default-days');
    if (defaultDays) {
        defaultDays.value = config.dias_scraping_defecto || 20;
        console.log('✅ Días por defecto actualizados a:', defaultDays.value);
    } else {
        console.error('❌ Campo default-days no encontrado');
    }
    
    console.log('✅ Campos de configuración actualizados');
}

// Guardar configuración global
function saveGlobalConfig() {
    console.log('💾 Guardando configuración global...');
    
    const configuracion_global = {
        intervalo_minutos: parseInt(document.getElementById('scraping-interval')?.value) || 30,
        margen_ganancia: parseFloat(document.getElementById('profit-margin')?.value) || 25,
        dias_scraping_defecto: parseInt(document.getElementById('default-days')?.value) || 20
    };
    
    const requestData = {
        configuracion_global: configuracion_global
    };
    
    console.log('📋 Configuración a guardar:', requestData);
    
    fetch('/api/config', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(requestData)
    })
    .then(response => {
        console.log('📡 Respuesta del servidor:', response.status);
        return response.json();
    })
    .then(data => {
        console.log('📦 Datos recibidos:', data);
        if (data.success) {
            showNotification('Configuración guardada correctamente', 'success');
            loadGlobalConfig(); // Recargar para mostrar cambios
        } else {
            console.error('❌ Error del servidor:', data.error);
            showNotification('Error guardando configuración: ' + (data.error || 'Error desconocido'), 'error');
        }
    })
    .catch(error => {
        console.error('❌ Error guardando configuración:', error);
        showNotification('Error de conexión al guardar configuración', 'error');
    });
}

// Cargar datos de estado del sistema
function loadStatusData() {
    console.log('📊 Cargando datos de estado...');
    
    Promise.all([
        fetch('/api/status'),
        fetch('/api/scraping/status'),
        fetch('/api/database/info')
    ])
    .then(responses => Promise.all(responses.map(response => response.json())))
    .then(([statusData, scrapingData, dbData]) => {
        updateStatusDisplay({
            system: statusData,
            scraping: scrapingData,
            database: dbData
        });
        console.log('✅ Datos de estado cargados');
    })
    .catch(error => {
        console.error('❌ Error cargando estado:', error);
        showNotification('Error cargando estado del sistema', 'error');
    });
}

// Actualizar visualización de estado
function updateStatusDisplay(data) {
    // Actualizar indicadores de estado
    const statusElements = {
        'system-status-indicator': data.system.success ? '🟢' : '🔴',
        'scraping-status-indicator': data.scraping.success ? 
            (data.scraping.status === 'running' ? '🟡' : '🟢') : '🔴',
        'database-status-indicator': data.database.success ? '🟢' : '🔴'
    };
    
    Object.entries(statusElements).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    });
}
