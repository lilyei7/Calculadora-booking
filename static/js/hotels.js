// ===================================
// SISTEMA DE GESTION DE HOTELES
// ===================================

// Cargar lista de hoteles
function loadHotelsList() {
    console.log('🏨 Cargando lista de hoteles...');
    
    const container = document.getElementById('hotels-admin-list');
    if (!container) {
        console.error('❌ Contenedor hotels-admin-list no encontrado');
        return;
    }
    
    showLoading();
    
    fetch('/api/hotels')
        .then(response => {
            console.log('📡 Respuesta del API:', response.status);
            return response.json();
        })
        .then(data => {
            hideLoading();
            console.log('📦 Datos recibidos del API:', data);
            
            if (data.success) {
                const hotels = data.hoteles || [];
                console.log('🏨 Hoteles procesados:', hotels);
                displayHotelsList(hotels);
                console.log('✅ Lista de hoteles cargada:', hotels.length, 'hoteles');
            } else {
                console.error('❌ API retornó error:', data.error);
                showNotification('Error cargando hoteles: ' + data.error, 'error');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('❌ Error cargando hoteles:', error);
            showNotification('Error de conexion al cargar hoteles', 'error');
        });
}

// Mostrar lista de hoteles en el DOM
function displayHotelsList(hotels) {
    console.log('📋 Mostrando lista de hoteles:', hotels);
    
    const container = document.getElementById('hotels-admin-list');
    if (!container) {
        console.warn('⚠️ Contenedor hotels-admin-list no encontrado');
        return;
    }
    
    // Asegurar que hotels es un array
    if (!hotels || !Array.isArray(hotels)) {
        console.warn('⚠️ hotels no es un array válido:', hotels);
        hotels = [];
    }
    
    console.log('📊 Total de hoteles a mostrar:', hotels.length);
    
    if (hotels.length === 0) {
        container.innerHTML = `
            <div class="text-center py-8">
                <i class="bi bi-building text-4xl text-gray-500 mb-4"></i>
                <p class="text-gray-400">No hay hoteles configurados</p>
                <button onclick="openAddHotelModal()" class="mt-4 px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg">
                    <i class="bi bi-plus-circle mr-2"></i>
                    Agregar Primer Hotel
                </button>
            </div>
        `;
        return;
    }
    
    container.innerHTML = hotels.map(hotel => `
        <div class="bg-gray-700 rounded-lg p-4 border border-gray-600 hover:border-gray-500 transition-colors">
            <div class="flex items-center justify-between">
                <div class="flex-1">
                    <h4 class="font-semibold text-white mb-1">${hotel.nombre || 'Hotel sin nombre'}</h4>
                    <p class="text-sm text-gray-400 mb-2">${hotel.ubicacion || 'Sin ubicación'}</p>
                    <div class="flex items-center space-x-4 text-xs text-gray-500">
                        <span><i class="bi bi-link-45deg mr-1"></i>URL configurada</span>
                        <span class="${hotel.activo ? 'text-green-400' : 'text-red-400'}">
                            <i class="bi bi-circle-fill mr-1"></i>${hotel.activo ? 'Activo' : 'Inactivo'}
                        </span>
                    </div>
                </div>
                <div class="flex space-x-2 ml-4">
                    <button onclick="editHotel('${hotel.id}')" 
                            class="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm transition-colors duration-200"
                            title="Editar hotel">
                        <i class="bi bi-pencil"></i>
                    </button>
                    <button onclick="deleteHotel('${hotel.id}')" 
                            class="px-3 py-1 bg-red-600 hover:bg-red-700 text-white rounded text-sm transition-colors duration-200"
                            title="Eliminar hotel">
                        <i class="bi bi-trash"></i>
                    </button>
                </div>
            </div>
        </div>
    `).join('');
}

// Abrir modal para agregar nuevo hotel
function openAddHotelModal() {
    console.log('➕ Abriendo modal de agregar hotel');
    
    const modalHtml = `
        <div id="add-hotel-modal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div class="bg-gray-800 rounded-lg p-6 border border-gray-700 w-full max-w-md mx-4">
                <div class="flex items-center justify-between mb-4">
                    <h3 class="text-lg font-semibold text-white">
                        <i class="bi bi-building mr-2 text-green-500"></i>
                        Agregar Nuevo Hotel
                    </h3>
                    <button onclick="closeAddHotelModal()" class="text-gray-400 hover:text-white">
                        <i class="bi bi-x-lg"></i>
                    </button>
                </div>
                
                <form onsubmit="submitNewHotel(event)" class="space-y-4">
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">Nombre del Hotel *</label>
                        <input type="text" id="hotel-name" required 
                               class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-green-500 focus:border-transparent" 
                               placeholder="Ej: Hotel Barcelona Center">
                    </div>
                    
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">URL de Booking *</label>
                        <input type="url" id="hotel-url" required 
                               class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-green-500 focus:border-transparent" 
                               placeholder="https://www.booking.com/hotel/...">
                    </div>
                    
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">Ubicacion</label>
                        <input type="text" id="hotel-location" 
                               class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-green-500 focus:border-transparent" 
                               placeholder="Ej: Barcelona, España">
                    </div>
                    
                    <div class="bg-green-900/20 border border-green-700 rounded-lg p-3">
                        <div class="flex items-start">
                            <i class="bi bi-info-circle text-green-500 mr-2 mt-0.5"></i>
                            <div>
                                <p class="text-green-400 text-sm font-medium">Informacion</p>
                                <p class="text-green-300 text-xs">El hotel se agregara al sistema de monitoreo automatico de precios.</p>
                            </div>
                        </div>
                    </div>
                    
                    <div class="flex items-center justify-end space-x-3 mt-6">
                        <button type="button" onclick="closeAddHotelModal()" 
                                class="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg transition-colors duration-200">
                            Cancelar
                        </button>
                        <button type="submit" 
                                class="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors duration-200">
                            <i class="bi bi-plus-circle mr-2"></i>
                            Agregar Hotel
                        </button>
                    </div>
                </form>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', modalHtml);
}

// Cerrar modal de agregar hotel
function closeAddHotelModal() {
    const modal = document.getElementById('add-hotel-modal');
    if (modal) {
        modal.remove();
    }
}

// Enviar formulario de nuevo hotel
function submitNewHotel(event) {
    event.preventDefault();
    console.log('💾 Enviando datos de nuevo hotel...');
    
    const hotelData = {
        nombre: document.getElementById('hotel-name').value.trim(),
        url: document.getElementById('hotel-url').value.trim(),
        ubicacion: document.getElementById('hotel-location').value.trim()
    };
    
    // Validacion
    if (!hotelData.nombre || !hotelData.url) {
        showNotification('Por favor completa todos los campos obligatorios', 'warning');
        return;
    }
    
    showLoading();
    
    fetch('/api/hotels', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(hotelData)
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            showNotification('Hotel agregado exitosamente', 'success');
            closeAddHotelModal();
            loadHotelsList();
            addActivityLog('INFO', `Nuevo hotel agregado: ${hotelData.nombre}`);
            console.log('✅ Hotel agregado:', hotelData.nombre);
        } else {
            showNotification('Error al agregar hotel: ' + data.error, 'error');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('❌ Error agregando hotel:', error);
        showNotification('Error de conexion', 'error');
    });
}

// Editar hotel existente
function editHotel(hotelId) {
    console.log('✏️ Editando hotel ID:', hotelId);
    
    const modalHtml = `
        <div id="edit-hotel-modal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div class="bg-gray-800 rounded-lg p-6 border border-gray-700 w-full max-w-md mx-4">
                <div class="flex items-center justify-between mb-4">
                    <h3 class="text-lg font-semibold text-white">
                        <i class="bi bi-pencil mr-2 text-blue-500"></i>
                        Editar Hotel
                    </h3>
                    <button onclick="closeEditHotelModal()" class="text-gray-400 hover:text-white">
                        <i class="bi bi-x-lg"></i>
                    </button>
                </div>
                
                <form onsubmit="submitEditHotel(event, '${hotelId}')" class="space-y-4">
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">Nombre del Hotel *</label>
                        <input type="text" id="edit-hotel-name" required 
                               class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                    </div>
                    
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">URL de Booking *</label>
                        <input type="url" id="edit-hotel-url" required 
                               class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                    </div>
                    
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">Ubicacion</label>
                        <input type="text" id="edit-hotel-location" 
                               class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                    </div>
                    
                    <div class="bg-yellow-900/20 border border-yellow-700 rounded-lg p-3">
                        <div class="flex items-start">
                            <i class="bi bi-exclamation-triangle text-yellow-500 mr-2 mt-0.5"></i>
                            <div>
                                <p class="text-yellow-400 text-sm font-medium">Advertencia</p>
                                <p class="text-yellow-300 text-xs">Los cambios afectaran el monitoreo futuro de precios.</p>
                            </div>
                        </div>
                    </div>
                    
                    <div class="flex items-center justify-end space-x-3 mt-6">
                        <button type="button" onclick="closeEditHotelModal()" 
                                class="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg transition-colors duration-200">
                            Cancelar
                        </button>
                        <button type="submit" 
                                class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors duration-200">
                            <i class="bi bi-check-circle mr-2"></i>
                            Guardar Cambios
                        </button>
                    </div>
                </form>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    
    // Cargar datos actuales del hotel
    showLoading();
    fetch(`/api/hotels/${hotelId}`)
        .then(response => response.json())
        .then(data => {
            hideLoading();
            if (data.success) {
                document.getElementById('edit-hotel-name').value = data.hotel.nombre || '';
                document.getElementById('edit-hotel-url').value = data.hotel.url || '';
                document.getElementById('edit-hotel-location').value = data.hotel.ubicacion || '';
            } else {
                showNotification('Error al cargar datos del hotel', 'error');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('❌ Error cargando datos del hotel:', error);
            showNotification('Error de conexion', 'error');
        });
}

// Cerrar modal de editar hotel
function closeEditHotelModal() {
    const modal = document.getElementById('edit-hotel-modal');
    if (modal) {
        modal.remove();
    }
}

// Enviar formulario de editar hotel
function submitEditHotel(event, hotelId) {
    event.preventDefault();
    console.log('💾 Actualizando hotel ID:', hotelId);
    
    const hotelData = {
        nombre: document.getElementById('edit-hotel-name').value.trim(),
        url: document.getElementById('edit-hotel-url').value.trim(),
        ubicacion: document.getElementById('edit-hotel-location').value.trim()
    };
    
    if (!hotelData.nombre || !hotelData.url) {
        showNotification('Por favor completa todos los campos obligatorios', 'warning');
        return;
    }
    
    showLoading();
    
    fetch(`/api/hotels/${hotelId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(hotelData)
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            showNotification('Hotel actualizado exitosamente', 'success');
            closeEditHotelModal();
            loadHotelsList();
            addActivityLog('INFO', `Hotel actualizado: ${hotelData.nombre}`);
            console.log('✅ Hotel actualizado:', hotelData.nombre);
        } else {
            showNotification('Error al actualizar hotel: ' + data.error, 'error');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('❌ Error actualizando hotel:', error);
        showNotification('Error de conexion', 'error');
    });
}

// Eliminar hotel
function deleteHotel(hotelId) {
    console.log('🗑️ Eliminando hotel ID:', hotelId);
    
    if (confirm('¿Estas seguro de que deseas eliminar este hotel?\n\nEsta accion NO se puede deshacer y eliminara:\n- El hotel del sistema\n- Todos sus datos historicos\n- Su configuracion de monitoreo')) {
        showLoading();
        
        fetch(`/api/hotels/${hotelId}`, { method: 'DELETE' })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            if (data.success) {
                showNotification('Hotel eliminado exitosamente', 'success');
                loadHotelsList();
                addActivityLog('WARNING', `Hotel eliminado: ID ${hotelId}`);
                console.log('✅ Hotel eliminado exitosamente');
            } else {
                showNotification('Error al eliminar hotel: ' + data.error, 'error');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('❌ Error eliminando hotel:', error);
            showNotification('Error de conexion', 'error');
        });
    }
}
