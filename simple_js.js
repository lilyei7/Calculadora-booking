// SCRIPT JAVASCRIPT LIMPIO - SIN CARACTERES ESPECIALES
console.log('Script JavaScript cargado correctamente');

// Global variables
let priceChart;
let currentView = 'dashboard';

// Initialize app
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM cargado - Inicializando aplicacion');
    initializeChart();
    loadInitialData();
    setActiveNavLink('dashboard');
});

// View management
function showView(viewName) {
    console.log('showView llamada con:', viewName);
    // Hide all views
    document.querySelectorAll('.view-content').forEach(view => {
        view.classList.add('hidden');
    });
    
    // Show selected view
    const targetView = document.getElementById(viewName + '-view');
    if (targetView) {
        targetView.classList.remove('hidden');
        currentView = viewName;
        setActiveNavLink(viewName);
        loadViewData(viewName);
    }
}

function openAddHotelModal() {
    console.log('openAddHotelModal llamada');
    alert('Funcion openAddHotelModal funcionando correctamente!');
}

function startFullScraping() {
    console.log('startFullScraping llamada');
    alert('Funcion startFullScraping funcionando correctamente!');
}

function resetDatabase() {
    console.log('resetDatabase llamada');
    if (confirm('ELIMINAR TODA LA BASE DE DATOS? Esta accion eliminara todos los datos.')) {
        alert('Funcion resetDatabase funcionando correctamente!');
    }
}

function editHotel(hotelId) {
    console.log('editHotel llamada con ID:', hotelId);
    alert('Funcion editHotel funcionando correctamente para hotel: ' + hotelId);
}

function deleteHotel(hotelId) {
    console.log('deleteHotel llamada con ID:', hotelId);
    if (confirm('Eliminar hotel ' + hotelId + '?')) {
        alert('Funcion deleteHotel funcionando correctamente para hotel: ' + hotelId);
    }
}

// Placeholder functions
function initializeChart() {
    console.log('Chart inicializado');
}

function loadInitialData() {
    console.log('Datos iniciales cargados');
}

function setActiveNavLink(viewName) {
    console.log('Nav link activo:', viewName);
}

function loadViewData(viewName) {
    console.log('Datos de vista cargados:', viewName);
}

console.log('Todas las funciones JavaScript definidas correctamente');
