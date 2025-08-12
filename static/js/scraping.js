// ===================================
// SISTEMA DE SCRAPING Y MONITOREO
// ===================================

// Iniciar scraping completo
function startFullScraping() {
    console.log('🤖 Iniciando scraping completo...');
    
    if (confirm('¿Iniciar scraping completo de 20 dias para todos los hoteles?\n\nEsto puede tomar varios minutos y consumir recursos del sistema.')) {
        console.log('✅ Usuario confirmó inicio de scraping');
        showLoading();
        addActivityLog('SCRAPING', 'Iniciando scraping completo de 20 dias...');
        
        const requestData = { days: 20, all_hotels: true };
        console.log('📦 Enviando datos de scraping:', requestData);
        
        fetch('/api/scraping/start', { 
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(requestData)
        })
        .then(response => {
            console.log('📡 Respuesta del servidor recibida:', response.status);
            return response.json();
        })
        .then(data => {
            console.log('📦 Datos de respuesta del scraping:', data);
            hideLoading();
            if (data.success) {
                showNotification('Scraping iniciado exitosamente', 'success');
                addActivityLog('SCRAPING', 'Scraping completo iniciado para 20 dias');
                
                // Actualizar estado cada 5 segundos durante 1 minuto
                updateScrapingStatusPeriodically();
                
                console.log('✅ Scraping iniciado exitosamente');
            } else {
                showNotification('Error al iniciar scraping: ' + data.error, 'error');
                console.error('❌ Error iniciando scraping:', data.error);
            }
        })
        .catch(error => {
            hideLoading();
            console.error('❌ Error de conexion durante scraping:', error);
            showNotification('Error de conexion durante scraping', 'error');
        });
    } else {
        console.log('❌ Usuario canceló el scraping');
    }
}

// Detener scraping activo
function stopScraping() {
    console.log('⏹️ Deteniendo scraping...');
    
    if (confirm('¿Detener el scraping activo?\n\nEsto interrumpira el proceso de monitoreo en curso.')) {
        showLoading();
        
        fetch('/api/scraping/stop', { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            if (data.success) {
                showNotification('Scraping detenido exitosamente', 'success');
                addActivityLog('SCRAPING', 'Scraping detenido manualmente');
                updateScrapingStatus();
                console.log('✅ Scraping detenido');
            } else {
                showNotification('Error al detener scraping: ' + data.error, 'error');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('❌ Error deteniendo scraping:', error);
            showNotification('Error de conexion', 'error');
        });
    }
}

// Actualizar estado del scraping
function updateScrapingStatus() {
    fetch('/api/scraping/status')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const statusElement = document.getElementById('scraping-status');
                if (statusElement) {
                    const status = data.scraping_activo ? 'Activo' : 'Inactivo';
                    const color = data.scraping_activo ? 'text-green-500' : 'text-yellow-500';
                    const icon = data.scraping_activo ? 'bi-play-circle-fill' : 'bi-pause-circle-fill';
                    
                    statusElement.innerHTML = `
                        <i class="bi ${icon} mr-1"></i>
                        <span class="${color}">${status}</span>
                    `;
                }
                
                // Actualizar informacion adicional si esta disponible
                if (data.progress) {
                    updateScrapingProgress(data.progress);
                }
                
                console.log('📊 Estado de scraping actualizado:', status);
            }
        })
        .catch(error => {
            console.error('❌ Error actualizando estado de scraping:', error);
        });
}

// Actualizar progreso del scraping
function updateScrapingProgress(progress) {
    const progressElement = document.getElementById('scraping-progress');
    if (progressElement && progress) {
        const percentage = Math.round((progress.completed / progress.total) * 100);
        
        progressElement.innerHTML = `
            <div class="bg-gray-700 rounded-full h-2 mb-2">
                <div class="bg-blue-600 h-2 rounded-full transition-all duration-300" style="width: ${percentage}%"></div>
            </div>
            <div class="text-xs text-gray-400">
                ${progress.completed} de ${progress.total} hoteles procesados (${percentage}%)
            </div>
        `;
    }
}

// Actualizar estado periodicamente
function updateScrapingStatusPeriodically() {
    let updates = 0;
    const maxUpdates = 12; // 1 minuto (5 segundos x 12)
    
    const interval = setInterval(() => {
        updateScrapingStatus();
        updates++;
        
        if (updates >= maxUpdates) {
            clearInterval(interval);
            console.log('⏰ Actualizacion periodica de scraping finalizada');
        }
    }, 5000);
}

// Obtener historial de scraping
function getScrapingHistory() {
    console.log('📈 Obteniendo historial de scraping...');
    
    fetch('/api/scraping/history')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                displayScrapingHistory(data.history);
                console.log('✅ Historial de scraping cargado');
            } else {
                showNotification('Error cargando historial: ' + data.error, 'error');
            }
        })
        .catch(error => {
            console.error('❌ Error cargando historial:', error);
            showNotification('Error de conexion', 'error');
        });
}

// Mostrar historial de scraping
function displayScrapingHistory(history) {
    const container = document.getElementById('scraping-history');
    if (!container || !history.length) return;
    
    container.innerHTML = history.map(entry => `
        <div class="bg-gray-700 rounded-lg p-3 border border-gray-600">
            <div class="flex justify-between items-start mb-2">
                <div>
                    <span class="text-sm font-medium text-white">${formatDate(entry.timestamp)}</span>
                    <span class="text-xs text-gray-400 ml-2">${formatTime(entry.timestamp)}</span>
                </div>
                <span class="px-2 py-1 rounded text-xs ${entry.success ? 'bg-green-900 text-green-300' : 'bg-red-900 text-red-300'}">
                    ${entry.success ? 'Exitoso' : 'Error'}
                </span>
            </div>
            <div class="text-sm text-gray-300">
                <div>Hoteles: ${entry.hotels_processed}</div>
                <div>Precios: ${entry.prices_found}</div>
                ${entry.duration ? `<div>Duracion: ${entry.duration}s</div>` : ''}
            </div>
        </div>
    `).join('');
}

// Configurar scraping automatico
function configureAutoScraping() {
    console.log('⚙️ Configurando scraping automatico...');
    
    const modalHtml = `
        <div id="auto-scraping-modal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div class="bg-gray-800 rounded-lg p-6 border border-gray-700 w-full max-w-md mx-4">
                <div class="flex items-center justify-between mb-4">
                    <h3 class="text-lg font-semibold text-white">
                        <i class="bi bi-clock mr-2 text-purple-500"></i>
                        Configurar Scraping Automatico
                    </h3>
                    <button onclick="closeAutoScrapingModal()" class="text-gray-400 hover:text-white">
                        <i class="bi bi-x-lg"></i>
                    </button>
                </div>
                
                <form onsubmit="submitAutoScrapingConfig(event)" class="space-y-4">
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">Intervalo de Ejecucion</label>
                        <select id="auto-interval" class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white">
                            <option value="30">Cada 30 minutos</option>
                            <option value="60" selected>Cada hora</option>
                            <option value="120">Cada 2 horas</option>
                            <option value="360">Cada 6 horas</option>
                            <option value="720">Cada 12 horas</option>
                            <option value="1440">Cada 24 horas</option>
                        </select>
                    </div>
                    
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">Dias de Busqueda</label>
                        <select id="auto-days" class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white">
                            <option value="7">7 dias</option>
                            <option value="14">14 dias</option>
                            <option value="20" selected>20 dias</option>
                            <option value="30">30 dias</option>
                        </select>
                    </div>
                    
                    <div class="flex items-center">
                        <input type="checkbox" id="auto-enabled" class="mr-2" checked>
                        <label for="auto-enabled" class="text-sm text-gray-300">Activar scraping automatico</label>
                    </div>
                    
                    <div class="bg-purple-900/20 border border-purple-700 rounded-lg p-3">
                        <div class="flex items-start">
                            <i class="bi bi-info-circle text-purple-500 mr-2 mt-0.5"></i>
                            <div>
                                <p class="text-purple-400 text-sm font-medium">Informacion</p>
                                <p class="text-purple-300 text-xs">El scraping automatico mantendra los precios actualizados segun el intervalo configurado.</p>
                            </div>
                        </div>
                    </div>
                    
                    <div class="flex items-center justify-end space-x-3 mt-6">
                        <button type="button" onclick="closeAutoScrapingModal()" 
                                class="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg">
                            Cancelar
                        </button>
                        <button type="submit" 
                                class="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg">
                            <i class="bi bi-check-circle mr-2"></i>
                            Guardar Configuracion
                        </button>
                    </div>
                </form>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', modalHtml);
}

// Cerrar modal de configuracion automatica
function closeAutoScrapingModal() {
    const modal = document.getElementById('auto-scraping-modal');
    if (modal) {
        modal.remove();
    }
}

// Enviar configuracion de scraping automatico
function submitAutoScrapingConfig(event) {
    event.preventDefault();
    console.log('💾 Guardando configuracion de scraping automatico...');
    
    const config = {
        enabled: document.getElementById('auto-enabled').checked,
        interval: parseInt(document.getElementById('auto-interval').value),
        days: parseInt(document.getElementById('auto-days').value)
    };
    
    showLoading();
    
    fetch('/api/scraping/auto-config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            showNotification('Configuracion guardada exitosamente', 'success');
            closeAutoScrapingModal();
            addActivityLog('CONFIG', `Scraping automatico configurado: ${config.enabled ? 'activado' : 'desactivado'}`);
            console.log('✅ Configuracion de scraping automatico guardada');
        } else {
            showNotification('Error guardando configuracion: ' + data.error, 'error');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('❌ Error guardando configuracion:', error);
        showNotification('Error de conexion', 'error');
    });
}

// Iniciar scraping personalizado
function startCustomScraping() {
    console.log('🎯 Iniciando scraping personalizado...');
    
    const hotelIds = prompt('Ingrese los IDs de hoteles separados por comas (o deje vacío para todos):');
    const requestBody = {
        mode: 'custom',
        hotel_ids: hotelIds ? hotelIds.split(',').map(id => id.trim()) : null
    };
    
    fetch('/api/scraping/start', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(requestBody)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Scraping personalizado iniciado', 'success');
            updateScrapingStatusPeriodically();
        } else {
            showNotification('Error iniciando scraping personalizado', 'error');
        }
    })
    .catch(error => {
        console.error('❌ Error iniciando scraping personalizado:', error);
        showNotification('Error iniciando scraping personalizado', 'error');
    });
}
