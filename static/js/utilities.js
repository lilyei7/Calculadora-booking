// ===================================
// FUNCIONES UTILITARIAS GLOBALES
// ===================================

// ===== FORMATEO DE DATOS =====

// Formatear fecha
function formatDate(dateString) {
    if (!dateString) return 'N/A';
    
    try {
        const date = new Date(dateString);
        return date.toLocaleDateString('es-ES', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    } catch (error) {
        console.warn('⚠️ Error formateando fecha:', dateString);
        return 'Fecha invalida';
    }
}

// Formatear hora
function formatTime(dateString) {
    if (!dateString) return 'N/A';
    
    try {
        const date = new Date(dateString);
        return date.toLocaleTimeString('es-ES', {
            hour: '2-digit',
            minute: '2-digit'
        });
    } catch (error) {
        console.warn('⚠️ Error formateando hora:', dateString);
        return 'Hora invalida';
    }
}

// Formatear fecha y hora completa
function formatDateTime(dateString) {
    if (!dateString) return 'N/A';
    
    try {
        const date = new Date(dateString);
        return date.toLocaleString('es-ES', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    } catch (error) {
        console.warn('⚠️ Error formateando fecha/hora:', dateString);
        return 'Fecha/hora invalida';
    }
}

// Formatear precio
function formatPrice(price) {
    if (price === null || price === undefined || isNaN(price)) return 'N/A';
    
    try {
        return '€' + parseFloat(price).toLocaleString('es-ES', {
            minimumFractionDigits: 0,
            maximumFractionDigits: 2
        });
    } catch (error) {
        console.warn('⚠️ Error formateando precio:', price);
        return 'Precio invalido';
    }
}

// Formatear numero
function formatNumber(number) {
    if (number === null || number === undefined || isNaN(number)) return '0';
    
    try {
        return parseFloat(number).toLocaleString('es-ES');
    } catch (error) {
        console.warn('⚠️ Error formateando numero:', number);
        return '0';
    }
}

// ===== VALIDACIONES =====

// Validar email
function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

// Validar URL
function isValidUrl(url) {
    try {
        new URL(url);
        return true;
    } catch {
        return false;
    }
}

// Validar precio
function isValidPrice(price) {
    const num = parseFloat(price);
    return !isNaN(num) && num >= 0 && num <= 999999;
}

// Validar texto (no vacio)
function isValidText(text, minLength = 1) {
    return text && text.trim().length >= minLength;
}

// ===== UTILIDADES DOM =====

// Mostrar elemento
function showElement(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.classList.remove('hidden');
    }
}

// Ocultar elemento
function hideElement(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.classList.add('hidden');
    }
}

// Alternar visibilidad
function toggleElement(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.classList.toggle('hidden');
    }
}

// Limpiar formulario
function clearForm(formId) {
    const form = document.getElementById(formId);
    if (form) {
        form.reset();
        
        // Limpiar errores de validacion
        const errorElements = form.querySelectorAll('.error-message');
        errorElements.forEach(el => el.remove());
        
        // Remover clases de error
        const inputElements = form.querySelectorAll('input, select, textarea');
        inputElements.forEach(el => {
            el.classList.remove('border-red-500', 'border-red-600');
            el.classList.add('border-gray-600');
        });
    }
}

// Establecer valor de input
function setInputValue(inputId, value) {
    const input = document.getElementById(inputId);
    if (input) {
        input.value = value || '';
    }
}

// Obtener valor de input
function getInputValue(inputId) {
    const input = document.getElementById(inputId);
    return input ? input.value.trim() : '';
}

// ===== NOTIFICACIONES Y LOADING =====

// Mostrar indicador de carga
function showLoading(message = 'Cargando...') {
    let loadingElement = document.getElementById('global-loading');
    
    if (!loadingElement) {
        loadingElement = document.createElement('div');
        loadingElement.id = 'global-loading';
        loadingElement.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50';
        loadingElement.innerHTML = `
            <div class="bg-gray-800 rounded-lg p-6 flex items-center space-x-3 border border-gray-700">
                <div class="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-500"></div>
                <span class="text-white">${message}</span>
            </div>
        `;
        document.body.appendChild(loadingElement);
    }
    
    loadingElement.classList.remove('hidden');
}

// Ocultar indicador de carga
function hideLoading() {
    const loadingElement = document.getElementById('global-loading');
    if (loadingElement) {
        loadingElement.classList.add('hidden');
    }
}

// Mostrar notificacion
function showNotification(message, type = 'info', duration = 5000) {
    const colors = {
        success: 'bg-green-600 border-green-500',
        error: 'bg-red-600 border-red-500',
        warning: 'bg-yellow-600 border-yellow-500',
        info: 'bg-blue-600 border-blue-500'
    };
    
    const icons = {
        success: 'bi-check-circle',
        error: 'bi-x-circle',
        warning: 'bi-exclamation-triangle',
        info: 'bi-info-circle'
    };
    
    const notification = document.createElement('div');
    notification.className = `fixed top-4 right-4 ${colors[type]} text-white px-4 py-3 rounded-lg border shadow-lg z-50 max-w-sm transition-all duration-300`;
    notification.innerHTML = `
        <div class="flex items-center space-x-2">
            <i class="bi ${icons[type]}"></i>
            <span class="text-sm">${message}</span>
            <button onclick="this.parentElement.parentElement.remove()" class="ml-2 text-white opacity-70 hover:opacity-100">
                <i class="bi bi-x"></i>
            </button>
        </div>
    `;
    
    document.body.appendChild(notification);
    
    // Auto-remove despues del tiempo especificado
    if (duration > 0) {
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, duration);
    }
    
    console.log(`📢 Notificacion [${type.toUpperCase()}]: ${message}`);
}

// ===== UTILIDADES DE DATOS =====

// Sanitizar string para HTML
function sanitizeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// Escapar caracteres especiales para regex
function escapeRegex(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// Generar ID unico
function generateUniqueId() {
    return 'id_' + Math.random().toString(36).substr(2, 9) + '_' + Date.now();
}

// Copiar texto al portapapeles
async function copyToClipboard(text) {
    try {
        await navigator.clipboard.writeText(text);
        showNotification('Texto copiado al portapapeles', 'success');
        return true;
    } catch (error) {
        console.error('❌ Error copiando al portapapeles:', error);
        showNotification('Error copiando al portapapeles', 'error');
        return false;
    }
}

// ===== UTILIDADES DE URL Y NAVEGACION =====

// Obtener parametros de URL
function getUrlParams() {
    const params = new URLSearchParams(window.location.search);
    const result = {};
    for (const [key, value] of params) {
        result[key] = value;
    }
    return result;
}

// Establecer parametro de URL
function setUrlParam(key, value) {
    const url = new URL(window.location);
    url.searchParams.set(key, value);
    window.history.replaceState({}, '', url);
}

// Remover parametro de URL
function removeUrlParam(key) {
    const url = new URL(window.location);
    url.searchParams.delete(key);
    window.history.replaceState({}, '', url);
}

// ===== UTILIDADES DE ALMACENAMIENTO =====

// Guardar en localStorage
function saveToStorage(key, value) {
    try {
        localStorage.setItem(key, JSON.stringify(value));
        return true;
    } catch (error) {
        console.error('❌ Error guardando en localStorage:', error);
        return false;
    }
}

// Cargar de localStorage
function loadFromStorage(key, defaultValue = null) {
    try {
        const item = localStorage.getItem(key);
        return item ? JSON.parse(item) : defaultValue;
    } catch (error) {
        console.error('❌ Error cargando de localStorage:', error);
        return defaultValue;
    }
}

// Remover de localStorage
function removeFromStorage(key) {
    try {
        localStorage.removeItem(key);
        return true;
    } catch (error) {
        console.error('❌ Error removiendo de localStorage:', error);
        return false;
    }
}

// ===== UTILIDADES DE RENDIMIENTO =====

// Debounce function
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Throttle function
function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    }
}

// ===== UTILIDADES DE FECHA =====

// Obtener fecha actual en formato ISO
function getCurrentDate() {
    return new Date().toISOString().split('T')[0];
}

// Obtener fecha actual mas dias
function getDatePlusDays(days) {
    const date = new Date();
    date.setDate(date.getDate() + days);
    return date.toISOString().split('T')[0];
}

// Calcular diferencia en dias
function getDaysDifference(date1, date2) {
    const oneDay = 24 * 60 * 60 * 1000;
    const firstDate = new Date(date1);
    const secondDate = new Date(date2);
    
    return Math.round(Math.abs((firstDate - secondDate) / oneDay));
}

// ===== UTILIDADES DE ARCHIVOS =====

// Validar tipo de archivo
function isValidFileType(file, allowedTypes) {
    return allowedTypes.includes(file.type);
}

// Formatear tamaño de archivo
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// ===== UTILIDADES DE ANIMACION =====

// Animar scroll hacia elemento
function scrollToElement(elementId, offset = 0) {
    const element = document.getElementById(elementId);
    if (element) {
        const elementPosition = element.getBoundingClientRect().top + window.pageYOffset;
        window.scrollTo({
            top: elementPosition - offset,
            behavior: 'smooth'
        });
    }
}

// Animar aparicion de elemento
function fadeIn(elementId, duration = 300) {
    const element = document.getElementById(elementId);
    if (element) {
        element.style.opacity = '0';
        element.style.transition = `opacity ${duration}ms`;
        element.classList.remove('hidden');
        
        setTimeout(() => {
            element.style.opacity = '1';
        }, 10);
    }
}

// Animar desaparicion de elemento
function fadeOut(elementId, duration = 300) {
    const element = document.getElementById(elementId);
    if (element) {
        element.style.transition = `opacity ${duration}ms`;
        element.style.opacity = '0';
        
        setTimeout(() => {
            element.classList.add('hidden');
            element.style.opacity = '';
            element.style.transition = '';
        }, duration);
    }
}

// ===== REGISTRO DE ACTIVIDAD =====

// Agregar entrada al log de actividad
function addActivityLog(type, message) {
    const logEntry = {
        id: generateUniqueId(),
        type: type,
        message: message,
        timestamp: new Date().toISOString()
    };
    
    // Agregar al array global si existe
    if (typeof activityLog !== 'undefined') {
        activityLog.unshift(logEntry);
        
        // Mantener solo los ultimos 100 registros
        if (activityLog.length > 100) {
            activityLog = activityLog.slice(0, 100);
        }
        
        // Actualizar display si esta visible
        updateActivityDisplay();
    }
    
    console.log(`📝 [${type}] ${message}`);
}

// Limpiar log de actividad
function clearActivityLog() {
    if (typeof activityLog !== 'undefined') {
        activityLog.length = 0;
        updateActivityDisplay();
        showNotification('Log de actividad limpiado', 'success');
    }
}

// Exportar log de actividad
function exportActivityLog() {
    if (typeof activityLog !== 'undefined' && activityLog.length > 0) {
        const data = JSON.stringify(activityLog, null, 2);
        const blob = new Blob([data], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        
        const a = document.createElement('a');
        a.href = url;
        a.download = `activity_log_${getCurrentDate()}.json`;
        a.click();
        
        URL.revokeObjectURL(url);
        showNotification('Log de actividad exportado', 'success');
    }
}

// ===== UTILIDADES DE CONSOLA =====

// Log con estilo para desarrollo
function devLog(message, type = 'info') {
    if (typeof isDevelopment !== 'undefined' && isDevelopment) {
        const styles = {
            info: 'color: #3B82F6; font-weight: bold;',
            success: 'color: #10B981; font-weight: bold;',
            warning: 'color: #F59E0B; font-weight: bold;',
            error: 'color: #EF4444; font-weight: bold;'
        };
        
        console.log(`%c[DEV] ${message}`, styles[type] || styles.info);
    }
}

console.log('🔧 Utilidades cargadas exitosamente');
