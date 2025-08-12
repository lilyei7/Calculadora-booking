console.log('Script JavaScript cargado correctamente - VERSION LIMPIA');

// Global variables
let priceChart;
let currentView = 'dashboard';

// Initialize app
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM cargado - Inicializando aplicacion');
    setActiveNavLink('dashboard');
});

// View management
function showView(viewName) {
    console.log('showView llamada con:', viewName);
    document.querySelectorAll('.view-content').forEach(view => {
        view.classList.add('hidden');
    });
    
    const targetView = document.getElementById(viewName + '-view');
    if (targetView) {
        targetView.classList.remove('hidden');
        currentView = viewName;
        setActiveNavLink(viewName);
    }
}

function openAddHotelModal() {
    console.log('openAddHotelModal llamada');
    alert('Funcion Agregar Hotel funcionando correctamente!');
}

function startFullScraping() {
    console.log('startFullScraping llamada');
    if (confirm('Iniciar scraping completo de 20 dias para todos los hoteles?')) {
        alert('Iniciando scraping...');
    }
}

function resetDatabase() {
    console.log('resetDatabase llamada');
    if (confirm('ELIMINAR TODA LA BASE DE DATOS? Esta accion eliminara todos los datos.')) {
        if (confirm('CONFIRMACION FINAL: Realmente deseas BORRAR TODO?')) {
            alert('Reset de base de datos confirmado!');
        }
    }
}

function editHotel(hotelId) {
    console.log('editHotel llamada con ID:', hotelId);
    alert('Editando hotel ID: ' + hotelId);
}

function deleteHotel(hotelId) {
    console.log('deleteHotel llamada con ID:', hotelId);
    if (confirm('Eliminar hotel ' + hotelId + '?')) {
        alert('Hotel ' + hotelId + ' eliminado!');
    }
}

function setActiveNavLink(viewName) {
    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.remove('bg-blue-600');
    });
    
    const activeLink = document.querySelector(`[onclick="showView('${viewName}')"]`);
    if (activeLink) {
        activeLink.classList.add('bg-blue-600');
    }
}

console.log('Todas las funciones JavaScript definidas correctamente');
