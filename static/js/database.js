// ===================================
// GESTION DE BASE DE DATOS Y PRECIOS
// ===================================

// Variables globales para precios
let currentPricesPage = 1;
let currentPricesFilters = {};

// =============== FUNCIONES DE PRECIOS ===============
// Cargar datos de precios con filtros
async function loadPricesData() {
    try {
        console.log('📊 Cargando datos de precios...');
        showLoading();
        
        // Construir parámetros de filtrado
        const params = new URLSearchParams({
            page: currentPricesPage,
            per_page: document.getElementById('limit-filter')?.value || 50,
            time: document.getElementById('time-filter')?.value || 24
        });
        
        // Agregar filtros adicionales
        const hotelFilter = document.getElementById('hotel-filter')?.value;
        if (hotelFilter) {
            params.append('hotel_id', hotelFilter);
        }
        
        const hotelSearch = document.getElementById('hotel-search')?.value;
        if (hotelSearch) {
            params.append('hotel_name', hotelSearch);
        }
        
        const response = await fetch(`/api/precios-detallados?${params}`);
        const data = await response.json();
        
        if (data.success) {
            renderPricesTable(data.precios);
            updatePricesStats(data.estadisticas);
            
            // Cargar lista de hoteles para el filtro
            await loadHotelFilterOptions();
            
            console.log('✅ Precios cargados:', data.precios.length);
        } else {
            showNotification('Error cargando precios: ' + data.error, 'error');
        }
    } catch (error) {
        console.error('❌ Error cargando precios:', error);
        showNotification('Error de conexión cargando precios', 'error');
    } finally {
        hideLoading();
    }
}

// Renderizar tabla de precios
function renderPricesTable(precios) {
    const tbody = document.getElementById('prices-table-body');
    if (!tbody) return;
    
    if (!precios || precios.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="9" class="px-6 py-12 text-center text-gray-500">
                    <div class="flex flex-col items-center">
                        <i class="bi bi-info-circle text-3xl mb-4"></i>
                        <p class="text-lg font-medium">No hay datos disponibles</p>
                        <p class="text-sm">Agrega hoteles y ejecuta scraping para ver datos</p>
                    </div>
                </td>
            </tr>
        `;
        return;
    }
    
    tbody.innerHTML = precios.map(precio => {
        const margen = precio.precio_con_margen && precio.precio_original ? 
            (((precio.precio_con_margen - precio.precio_original) / precio.precio_original) * 100).toFixed(1) : '0';
        const ganancia = precio.precio_con_margen && precio.precio_original ? 
            (precio.precio_con_margen - precio.precio_original).toFixed(2) : '0';
        
        return `
            <tr class="hover:bg-gray-700/50 transition-colors duration-200">
                <td class="px-6 py-4 whitespace-nowrap">
                    <div class="text-sm font-medium text-white">${precio.hotel_name || 'N/A'}</div>
                    <div class="text-xs text-gray-400">${precio.hotel_id || ''}</div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-300">
                    ${precio.fecha_checkin || 'N/A'}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-300">
                    <span class="font-medium text-green-400">$${precio.precio_original?.toFixed(2) || '0.00'}</span>
                    <div class="text-xs text-gray-500">MXN</div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-300">
                    <span class="font-medium text-blue-400">$${precio.precio_con_margen?.toFixed(2) || '0.00'}</span>
                    <div class="text-xs text-gray-500">MXN</div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-300">
                    <span class="px-2 py-1 text-xs rounded-full bg-purple-100 text-purple-800">
                        ${margen}%
                    </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-300">
                    <span class="font-medium text-yellow-400">+$${ganancia}</span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                    <span class="px-2 py-1 text-xs rounded-full ${precio.disponible ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}">
                        ${precio.status || (precio.disponible ? 'Disponible' : 'No disponible')}
                    </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-300">
                    <div class="font-medium">${precio.hora_obtencion || 'N/A'}</div>
                    <div class="text-xs text-gray-500">${precio.fecha_obtencion_corta || ''}</div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-400">
                    ${precio.tiempo_transcurrido || 'N/A'}
                </td>
            </tr>
        `;
    }).join('');
}

// Actualizar estadísticas de precios
function updatePricesStats(stats) {
    const countElement = document.getElementById('prices-count');
    if (countElement && stats) {
        countElement.textContent = `Mostrando ${stats.registros_por_pagina} de ${stats.total_registros} registros (Página ${stats.pagina_actual} de ${stats.total_paginas})`;
    }
}

// Cargar opciones del filtro de hoteles
async function loadHotelFilterOptions() {
    try {
        const response = await fetch('/api/hotels');
        const data = await response.json();
        
        const hotelFilter = document.getElementById('hotel-filter');
        if (hotelFilter && data.success) {
            // Mantener la opción "Todos los hoteles"
            const currentValue = hotelFilter.value;
            hotelFilter.innerHTML = '<option value="">Todos los hoteles</option>';
            
            data.hoteles.forEach(hotel => {
                hotelFilter.innerHTML += `<option value="${hotel.id}">${hotel.nombre}</option>`;
            });
            
            // Restaurar valor seleccionado
            hotelFilter.value = currentValue;
        }
    } catch (error) {
        console.error('❌ Error cargando opciones de hoteles:', error);
    }
}

// Aplicar filtros de precios
function applyFilters() {
    console.log('🔍 Aplicando filtros de precios...');
    currentPricesPage = 1; // Resetear a primera página
    loadPricesData();
}

// Exportar datos de precios
async function exportData() {
    try {
        console.log('📥 Exportando datos...');
        showLoading();
        
        const response = await fetch('/api/database/export');
        const data = await response.json();
        
        if (data.success) {
            // Crear y descargar archivo
            const blob = new Blob([JSON.stringify(data.data, null, 2)], {
                type: 'application/json'
            });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `hotel_prices_export_${new Date().toISOString().split('T')[0]}.json`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
            
            showNotification('Datos exportados exitosamente', 'success');
        } else {
            showNotification('Error exportando datos: ' + data.error, 'error');
        }
    } catch (error) {
        console.error('❌ Error exportando datos:', error);
        showNotification('Error de conexión exportando datos', 'error');
    } finally {
        hideLoading();
    }
}

// Función para inicializar la vista de precios
function initializePricesView() {
    // Cargar datos iniciales
    loadPricesData();
    
    // Configurar eventos de filtros
    const filterElements = ['hotel-filter', 'time-filter', 'limit-filter'];
    filterElements.forEach(id => {
        const element = document.getElementById(id);
        if (element) {
            element.addEventListener('change', applyFilters);
        }
    });
    
    // Configurar búsqueda en tiempo real
    const hotelSearch = document.getElementById('hotel-search');
    if (hotelSearch) {
        let searchTimeout;
        hotelSearch.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                applyFilters();
            }, 500); // Búsqueda con delay de 500ms
        });
    }
}

// ============================================

// Limpiar TODOS los datos históricos
function clearAllHistoricalData() {
    console.log('🗑️ Iniciando limpieza de TODOS los datos históricos...');
    
    if (confirm('⚠️ ADVERTENCIA: Esta acción eliminará TODOS los datos históricos\n\n¿Estás seguro de que quieres eliminar TODOS los precios guardados?\n\nEsta acción NO se puede deshacer.')) {
        if (confirm('🚨 CONFIRMACIÓN FINAL: Se eliminarán TODOS los registros de precios\n\n¿Continuar con la limpieza completa?')) {
            showLoading();
            console.log('🧹 Enviando solicitud para eliminar TODOS los datos históricos...');
            
            fetch('/api/database/clear-all', { 
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            })
            .then(response => {
                console.log(`📡 Respuesta del servidor: ${response.status}`);
                return response.json();
            })
            .then(data => {
                hideLoading();
                console.log('📋 Datos de respuesta:', data);
                if (data.success) {
                    const message = `✅ TODOS los datos históricos eliminados exitosamente!\n\n📊 Registros eliminados: ${data.registros_eliminados}\n📊 Total anterior: ${data.registros_totales}`;
                    showNotification(`Todos los datos históricos eliminados: ${data.registros_eliminados} registros`, 'success');
                    alert(message); // Mostrar también en alerta para mayor visibilidad
                    
                    // Actualizar estadísticas y recargar datos
                    getDatabaseStats();
                    loadPricesData();
                    
                    console.log(`✅ Eliminados TODOS los datos históricos: ${data.registros_eliminados} registros`);
                } else {
                    showNotification(`Error eliminando datos históricos: ${data.error || 'Error desconocido'}`, 'error');
                    console.error('❌ Error eliminando datos:', data.error);
                }
            })
            .catch(error => {
                hideLoading();
                console.error('❌ Error de conexión eliminando datos históricos:', error);
                showNotification('Error de conexión al eliminar datos históricos', 'error');
            });
        }
    }
}

// Limpiar base de datos completa
function clearDatabase() {
    console.log('🗑️ Iniciando limpieza de base de datos...');
    
    if (confirm('⚠️ ADVERTENCIA: Esta accion eliminara TODOS los datos\n\n¿Estas seguro de que quieres limpiar la base de datos completa?\n\nEsta accion NO se puede deshacer.')) {
        if (confirm('🚨 CONFIRMACION FINAL: Se eliminaran todos los hoteles y precios\n\n¿Continuar con la limpieza?')) {
            showLoading();
            addActivityLog('DATABASE', 'Iniciando limpieza completa de base de datos...');
            
            fetch('/api/database/clear-all', { method: 'POST' })
            .then(response => response.json())
            .then(data => {
                hideLoading();
                if (data.success) {
                    showNotification('Base de datos limpiada exitosamente', 'success');
                    addActivityLog('DATABASE', 'Base de datos limpiada completamente');
                    
                    // Reiniciar contadores
                    resetCounters();
                    
                    // Actualizar vista actual
                    if (currentView === 'hoteles') {
                        loadHotels();
                    }
                    
                    console.log('✅ Base de datos limpiada exitosamente');
                } else {
                    showNotification('Error limpiando base de datos: ' + data.error, 'error');
                    console.error('❌ Error limpiando BD:', data.error);
                }
            })
            .catch(error => {
                hideLoading();
                console.error('❌ Error de conexion limpiando BD:', error);
                showNotification('Error de conexion', 'error');
            });
        }
    }
}

// Limpiar solo precios
function clearPrices() {
    console.log('💰 Limpiando precios...');
    
    if (confirm('¿Eliminar todos los precios pero mantener los hoteles?\n\nEsta accion eliminara el historial de precios pero conservara la lista de hoteles.')) {
        showLoading();
        addActivityLog('DATABASE', 'Limpiando precios de la base de datos...');
        
        fetch('/api/database/clear-prices', { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            if (data.success) {
                showNotification('Precios eliminados exitosamente', 'success');
                addActivityLog('DATABASE', 'Precios eliminados - hoteles conservados');
                
                // Actualizar contador de precios
                updatePriceCounter(0);
                
                console.log('✅ Precios eliminados exitosamente');
            } else {
                showNotification('Error eliminando precios: ' + data.error, 'error');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('❌ Error eliminando precios:', error);
            showNotification('Error de conexion', 'error');
        });
    }
}

// Exportar datos
function exportData() {
    console.log('📤 Exportando datos...');
    
    const modalHtml = `
        <div id="export-modal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div class="bg-gray-800 rounded-lg p-6 border border-gray-700 w-full max-w-md mx-4">
                <div class="flex items-center justify-between mb-4">
                    <h3 class="text-lg font-semibold text-white">
                        <i class="bi bi-download mr-2 text-blue-500"></i>
                        Exportar Datos
                    </h3>
                    <button onclick="closeExportModal()" class="text-gray-400 hover:text-white">
                        <i class="bi bi-x-lg"></i>
                    </button>
                </div>
                
                <div class="space-y-4">
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">Tipo de Datos</label>
                        <select id="export-type" class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white">
                            <option value="all">Todos los datos (hoteles + precios)</option>
                            <option value="hotels">Solo hoteles</option>
                            <option value="prices">Solo precios</option>
                        </select>
                    </div>
                    
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">Formato</label>
                        <select id="export-format" class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white">
                            <option value="json">JSON</option>
                            <option value="csv">CSV</option>
                            <option value="excel">Excel (.xlsx)</option>
                        </select>
                    </div>
                    
                    <div class="bg-blue-900/20 border border-blue-700 rounded-lg p-3">
                        <div class="flex items-start">
                            <i class="bi bi-info-circle text-blue-500 mr-2 mt-0.5"></i>
                            <div>
                                <p class="text-blue-400 text-sm font-medium">Informacion</p>
                                <p class="text-blue-300 text-xs">El archivo se descargara automaticamente en tu carpeta de descargas.</p>
                            </div>
                        </div>
                    </div>
                    
                    <div class="flex items-center justify-end space-x-3 mt-6">
                        <button onclick="closeExportModal()" 
                                class="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg">
                            Cancelar
                        </button>
                        <button onclick="executeExport()" 
                                class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg">
                            <i class="bi bi-download mr-2"></i>
                            Exportar
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', modalHtml);
}

// Cerrar modal de exportacion
function closeExportModal() {
    const modal = document.getElementById('export-modal');
    if (modal) {
        modal.remove();
    }
}

// Ejecutar exportacion
function executeExport() {
    const type = document.getElementById('export-type').value;
    const format = document.getElementById('export-format').value;
    
    console.log(`📥 Exportando ${type} en formato ${format}...`);
    
    showLoading();
    addActivityLog('EXPORT', `Exportando ${type} en formato ${format}`);
    
    const url = `/api/database/export?type=${type}&format=${format}`;
    
    fetch(url)
    .then(response => {
        if (response.ok) {
            return response.blob();
        }
        throw new Error('Error en la respuesta del servidor');
    })
    .then(blob => {
        hideLoading();
        
        // Crear enlace de descarga
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = url;
        
        // Determinar nombre de archivo
        const timestamp = new Date().toISOString().slice(0, 19).replace(/[:-]/g, '');
        a.download = `hotel_data_${type}_${timestamp}.${format === 'excel' ? 'xlsx' : format}`;
        
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        
        showNotification('Datos exportados exitosamente', 'success');
        closeExportModal();
        
        console.log('✅ Exportacion completada');
    })
    .catch(error => {
        hideLoading();
        console.error('❌ Error durante exportacion:', error);
        showNotification('Error durante exportacion', 'error');
    });
}

// Importar datos
function importData() {
    console.log('📥 Preparando importacion de datos...');
    
    const modalHtml = `
        <div id="import-modal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div class="bg-gray-800 rounded-lg p-6 border border-gray-700 w-full max-w-md mx-4">
                <div class="flex items-center justify-between mb-4">
                    <h3 class="text-lg font-semibold text-white">
                        <i class="bi bi-upload mr-2 text-green-500"></i>
                        Importar Datos
                    </h3>
                    <button onclick="closeImportModal()" class="text-gray-400 hover:text-white">
                        <i class="bi bi-x-lg"></i>
                    </button>
                </div>
                
                <form onsubmit="executeImport(event)" class="space-y-4">
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">Seleccionar Archivo</label>
                        <input type="file" id="import-file" accept=".json,.csv,.xlsx" 
                               class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-blue-600 file:text-white hover:file:bg-blue-700">
                    </div>
                    
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">Modo de Importacion</label>
                        <select id="import-mode" class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white">
                            <option value="append">Agregar a datos existentes</option>
                            <option value="replace">Reemplazar datos existentes</option>
                        </select>
                    </div>
                    
                    <div class="bg-yellow-900/20 border border-yellow-700 rounded-lg p-3">
                        <div class="flex items-start">
                            <i class="bi bi-exclamation-triangle text-yellow-500 mr-2 mt-0.5"></i>
                            <div>
                                <p class="text-yellow-400 text-sm font-medium">Advertencia</p>
                                <p class="text-yellow-300 text-xs">El modo "Reemplazar" eliminara todos los datos existentes. Asegurate de tener una copia de seguridad.</p>
                            </div>
                        </div>
                    </div>
                    
                    <div class="flex items-center justify-end space-x-3 mt-6">
                        <button type="button" onclick="closeImportModal()" 
                                class="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg">
                            Cancelar
                        </button>
                        <button type="submit" 
                                class="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg">
                            <i class="bi bi-upload mr-2"></i>
                            Importar
                        </button>
                    </div>
                </form>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', modalHtml);
}

// Cerrar modal de importacion
function closeImportModal() {
    const modal = document.getElementById('import-modal');
    if (modal) {
        modal.remove();
    }
}

// Ejecutar importacion
function executeImport(event) {
    event.preventDefault();
    
    const fileInput = document.getElementById('import-file');
    const mode = document.getElementById('import-mode').value;
    
    if (!fileInput.files[0]) {
        showNotification('Por favor selecciona un archivo', 'error');
        return;
    }
    
    const file = fileInput.files[0];
    console.log(`📤 Importando archivo: ${file.name} (modo: ${mode})`);
    
    const formData = new FormData();
    formData.append('file', file);
    formData.append('mode', mode);
    
    showLoading();
    addActivityLog('IMPORT', `Importando archivo: ${file.name}`);
    
    fetch('/api/database/import', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            showNotification(`Datos importados exitosamente: ${data.imported_count} registros`, 'success');
            closeImportModal();
            
            // Actualizar contadores
            updateCounters();
            
            // Actualizar vista actual
            if (currentView === 'hoteles') {
                loadHotels();
            }
            
            console.log('✅ Importacion completada:', data.imported_count, 'registros');
        } else {
            showNotification('Error durante importacion: ' + data.error, 'error');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('❌ Error durante importacion:', error);
        showNotification('Error de conexion durante importacion', 'error');
    });
}

// Obtener estadisticas de la base de datos
function getDatabaseStats() {
    console.log('📊 Obteniendo estadisticas de base de datos...');
    
    fetch('/api/database/info')
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            displayDatabaseStats(data);
            console.log('✅ Estadisticas cargadas');
        } else {
            showNotification('Error cargando estadisticas: ' + data.error, 'error');
        }
    })
    .catch(error => {
        console.error('❌ Error cargando estadisticas:', error);
        showNotification('Error de conexion', 'error');
    });
}

// Mostrar estadisticas de la base de datos
function displayDatabaseStats(data) {
    const container = document.getElementById('database-stats');
    if (!container) return;
    
    // Adaptarse a la estructura de /api/database/info
    const stats = {
        hotels: 1, // Por ahora asumimos 1 hotel activo
        prices: data.registros || 0,
        db_size: data.size_mb || 0,
        avg_price_per_hotel: Math.round((data.registros || 0) / 1) // registros por hotel
    };
    
    container.innerHTML = `
        <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div class="bg-gray-700 rounded-lg p-4 text-center">
                <div class="text-2xl font-bold text-blue-500">${stats.hotels}</div>
                <div class="text-sm text-gray-400">Hoteles</div>
            </div>
            <div class="bg-gray-700 rounded-lg p-4 text-center">
                <div class="text-2xl font-bold text-green-500">${stats.prices}</div>
                <div class="text-sm text-gray-400">Registros</div>
            </div>
            <div class="bg-gray-700 rounded-lg p-4 text-center">
                <div class="text-2xl font-bold text-purple-500">${stats.db_size} MB</div>
                <div class="text-sm text-gray-400">Tamaño BD</div>
            </div>
            <div class="bg-gray-700 rounded-lg p-4 text-center">
                <div class="text-2xl font-bold text-yellow-500">${data.conexion === 'activa' ? '✅' : '❌'}</div>
                <div class="text-sm text-gray-400">Conexión</div>
            </div>
        </div>
        
        <div class="mt-4 bg-gray-700 rounded-lg p-4">
            <h4 class="text-sm font-medium text-gray-300 mb-2">Información de Base de Datos</h4>
            <div class="text-sm text-gray-400">
                <div>Total de registros: ${data.registros || 0}</div>
                <div>Tamaño del archivo: ${data.size_mb || 0} MB</div>
                <div>Estado de conexión: ${data.conexion || 'desconocido'}</div>
                <div>Última actualización: ${formatDate(new Date())}</div>
            </div>
        </div>
    `;
}

// Formatear tamaño de archivo
function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

// Optimizar base de datos
function optimizeDatabase() {
    console.log('⚡ Optimizando base de datos...');
    
    if (confirm('¿Optimizar la base de datos?\n\nEsto puede mejorar el rendimiento pero puede tomar unos minutos.')) {
        showLoading();
        addActivityLog('DATABASE', 'Iniciando optimizacion de base de datos...');
        
        fetch('/api/database/optimize', { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            if (data.success) {
                showNotification('Base de datos optimizada exitosamente', 'success');
                addActivityLog('DATABASE', `Optimizacion completada - Tamaño reducido: ${data.size_reduction || 'N/A'}`);
                
                // Actualizar estadisticas
                getDatabaseStats();
                
                console.log('✅ Base de datos optimizada');
            } else {
                showNotification('Error durante optimizacion: ' + data.error, 'error');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('❌ Error durante optimizacion:', error);
            showNotification('Error de conexion', 'error');
        });
    }
}

// Reiniciar contadores globales
function resetCounters() {
    updateHotelCounter(0);
    updatePriceCounter(0);
    updateActivityCounter(0);
}

// Actualizar contador de hoteles
function updateHotelCounter(count) {
    const element = document.getElementById('hotel-count');
    if (element) {
        element.textContent = count;
    }
}

// Actualizar contador de precios
function updatePriceCounter(count) {
    const element = document.getElementById('price-count');
    if (element) {
        element.textContent = count;
    }
}

// Actualizar contador de actividad
function updateActivityCounter(count) {
    const element = document.getElementById('activity-count');
    if (element) {
        element.textContent = count;
    }
}

// Limpiar datos antiguos
function cleanOldData() {
    console.log('🧹 Limpiando datos antiguos...');
    
    const days = prompt('¿Cuántos días de datos mantener? (por defecto: 30)', '30');
    if (days === null || days.trim() === '') return;
    
    const numDays = parseInt(days);
    if (isNaN(numDays) || numDays < 1) {
        showNotification('Por favor ingrese un número válido de días', 'error');
        return;
    }
    
    const confirmAction = confirm(`¿Está seguro de que desea eliminar datos anteriores a ${numDays} días?`);
    if (!confirmAction) return;
    
    showLoading();
    console.log(`🧹 Enviando solicitud de limpieza para ${numDays} días...`);
    
    fetch(`/api/database/clean?days=${numDays}`, {
        method: 'POST'
    })
    .then(response => {
        console.log(`📡 Respuesta del servidor: ${response.status}`);
        return response.json();
    })
    .then(data => {
        hideLoading();
        console.log('📋 Datos de respuesta:', data);
        if (data.success) {
            const message = `Datos antiguos eliminados correctamente. ${data.registros_eliminados} registros eliminados.`;
            showNotification(message, 'success');
            getDatabaseStats(); // Actualizar estadísticas
            loadPricesData(); // Recargar datos de precios
        } else {
            showNotification(`Error limpiando datos: ${data.error || 'Error desconocido'}`, 'error');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('❌ Error limpiando datos:', error);
        showNotification('Error de conexión al limpiar datos', 'error');
    });
}

// Exportar base de datos
function exportDatabase() {
    console.log('📤 Exportando base de datos...');
    
    showLoading();
    
    fetch('/api/database/export')
    .then(response => {
        if (response.ok) {
            return response.blob();
        }
        throw new Error('Error en la respuesta del servidor');
    })
    .then(blob => {
        hideLoading();
        
        // Crear enlace de descarga
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = url;
        a.download = `hotel_database_backup_${new Date().toISOString().split('T')[0]}.db`;
        
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        
        showNotification('Base de datos exportada correctamente', 'success');
    })
    .catch(error => {
        hideLoading();
        console.error('❌ Error exportando base de datos:', error);
        showNotification('Error exportando base de datos', 'error');
    });
}

// Reiniciar base de datos completa
function resetDatabase() {
    console.log('🔄 Reiniciando base de datos...');
    
    const confirmReset = confirm('⚠️ ¿Está COMPLETAMENTE SEGURO de que desea ELIMINAR TODOS LOS DATOS?\n\nEsta acción NO se puede deshacer.');
    if (!confirmReset) return;
    
    const doubleConfirm = confirm('⚠️ CONFIRMACIÓN FINAL: Se eliminarán todos los hoteles, precios y configuraciones.\n\n¿Continuar?');
    if (!doubleConfirm) return;
    
    showLoading();
    
    fetch('/api/database/reset', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            confirmed: true
        })
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            showNotification('Base de datos reiniciada correctamente', 'success');
            
            // Recargar página después de un breve delay
            setTimeout(() => {
                window.location.reload();
            }, 2000);
        } else {
            showNotification('Error reiniciando base de datos', 'error');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('❌ Error reiniciando base de datos:', error);
        showNotification('Error de conexión', 'error');
    });
}

// Reiniciar sistema completo
function restartSystem() {
    console.log('🔄 Reiniciando sistema...');
    
    const confirmRestart = confirm('¿Está seguro de que desea reiniciar el sistema completo?');
    if (!confirmRestart) return;
    
    showLoading();
    
    fetch('/api/system/restart', {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Sistema reiniciándose...', 'info');
            
            // Intentar reconectar después de 5 segundos
            setTimeout(() => {
                window.location.reload();
            }, 5000);
        } else {
            hideLoading();
            showNotification('Error reiniciando sistema', 'error');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('❌ Error reiniciando sistema:', error);
        showNotification('Error de conexión', 'error');
    });
}

// Limpiar logs del sistema
function clearLogs() {
    console.log('🧹 Limpiando logs del sistema...');
    
    const confirmClear = confirm('¿Está seguro de que desea limpiar todos los logs del sistema?');
    if (!confirmClear) return;
    
    showLoading();
    
    fetch('/api/system/clear-logs', {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            showNotification('Logs del sistema limpiados correctamente', 'success');
        } else {
            showNotification('Error limpiando logs', 'error');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('❌ Error limpiando logs:', error);
        showNotification('Error de conexión', 'error');
    });
}
