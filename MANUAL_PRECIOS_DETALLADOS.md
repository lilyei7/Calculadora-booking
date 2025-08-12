# 📊 Página de Precios Detallados - Manual de Usuario

## 🎯 Nueva Funcionalidad: Ver Precios Día por Día

¡Su sistema ahora incluye una página completa para analizar el historial de precios en tiempo real con filtros avanzados!

## 🚀 **Acceso a la Página**

### **Métodos de Acceso:**
1. **Desde el Dashboard**: Clic en botón "📊 Ver Precios Detallados"
2. **URL Directa**: http://localhost:5000/precios
3. **Navegación**: Botones en la parte superior de cualquier página

## 🔍 **Características Principales**

### **1. Filtros Inteligentes**
- **🏨 Por Hotel**: Selecciona hotel específico o "Todos los hoteles"
- **📅 Rango de Fechas**: 
  - Campo "Desde": Fecha inicial de consulta
  - Campo "Hasta": Fecha final de consulta  
  - **Por defecto**: Últimos 7 días
- **🔍 Botón Filtrar**: Aplica los filtros seleccionados
- **🗑️ Botón Limpiar**: Elimina todos los filtros

### **2. Estadísticas en Tiempo Real**
- **📊 Total Registros**: Cantidad de consultas filtradas
- **💵 Precio Promedio**: Precio promedio de los resultados
- **📉 Precio Mínimo**: Precio más bajo encontrado
- **📈 Precio Máximo**: Precio más alto encontrado
- **💰 Ganancia Total**: Suma de todas las ganancias

### **3. Tabla Detallada de Precios**
Muestra cada consulta individual con:
- **🏨 Hotel**: Nombre del hotel consultado
- **📅 Fecha Estancia**: Fecha para la cual se consultó el precio
- **💵 Precio Original**: Precio obtenido de Booking.com
- **💰 Precio con Aumento**: Precio original + porcentaje configurado
- **📈 % Aumento**: Porcentaje de markup aplicado
- **💎 Ganancia**: Diferencia entre precio original y aumentado
- **🕒 Consultado**: Fecha y hora de la consulta

### **4. Paginación Inteligente**
- **50 registros por página** para rendimiento óptimo
- **Navegación**: Botones "Anterior" y "Siguiente"
- **Páginas numeradas**: Acceso directo a páginas específicas
- **Indicador de página actual** resaltado

## 🎮 **Cómo Usar los Filtros**

### **Ejemplo 1: Ver precios de un hotel específico**
1. Seleccionar hotel en dropdown "Hotel"
2. Clic en "🔍 Filtrar"
3. Ver solo los datos de ese hotel

### **Ejemplo 2: Analizar última semana**
1. Configurar "Desde": hace 7 días
2. Configurar "Hasta": hoy
3. Clic en "🔍 Filtrar"
4. Ver tendencia semanal

### **Ejemplo 3: Comparar hoteles en fechas específicas**
1. Dejar "Hotel" en "Todos los hoteles"
2. Configurar rango de fechas específico
3. Clic en "🔍 Filtrar"
4. Comparar precios entre hoteles

## 📈 **Casos de Uso Prácticos**

### **📊 Análisis de Tendencias**
- **Pregunta**: "¿Cómo han variado los precios esta semana?"
- **Acción**: Filtrar por últimos 7 días y observar la columna "Precio Original"

### **🏨 Comparación de Hoteles**  
- **Pregunta**: "¿Qué hotel tiene mejores precios?"
- **Acción**: Sin filtro de hotel, observar estadísticas de precio promedio

### **💰 Análisis de Ganancias**
- **Pregunta**: "¿Cuánto hemos ganado este mes?"
- **Acción**: Filtrar por fechas del mes y ver "Ganancia Total"

### **🕒 Monitoreo de Actividad**
- **Pregunta**: "¿Cuándo fue la última consulta exitosa?"
- **Acción**: Sin filtros, ver la primera fila (ordenado por más reciente)

## ⚡ **Funciones Automáticas**

### **🔄 Auto-actualización**
- **Frecuencia**: Cada 60 segundos
- **Beneficio**: Datos siempre actualizados sin recargar página

### **📱 Diseño Responsivo**
- **Desktop**: Vista completa con todas las columnas
- **Mobile**: Tabla adaptada para pantallas pequeñas

### **🎨 Indicadores Visuales**
- **💚 Precio Original**: Verde (ingreso)
- **🔴 Precio Aumentado**: Rojo (precio final)
- **🟡 Ganancia**: Amarillo (beneficio)
- **🔵 Hotel**: Azul (identificación)

## 🛠️ **Controles Adicionales**

### **🔄 Botón Actualizar**
- **Ubicación**: Esquina superior derecha de la tabla
- **Función**: Recarga inmediata de datos
- **Uso**: Cuando quieres ver cambios sin esperar auto-refresh

### **🏠 Navegación**
- **Dashboard**: Regresa al panel principal
- **📊 Precios Activo**: Indica página actual
- **🔧 Estado API**: Verifica estado del sistema

## 📊 **Interpretación de Datos**

### **Colores en la Tabla:**
- **Verde**: Precios originales (lo que cobrar Booking.com)
- **Rojo**: Precios con aumento (lo que cobraríamos)
- **Amarillo**: Ganancia pura por reserva
- **Gris**: Fechas y timestamps

### **Orden de Datos:**
- **Por defecto**: Más reciente primero
- **Lógica**: Ver últimas consultas exitosas arriba

## 🚨 **Solución de Problemas**

### **"No hay datos para mostrar"**
- **Causa**: Filtros muy restrictivos o sin datos en ese rango
- **Solución**: Ampliar rango de fechas o limpiar filtros

### **"Error cargando datos"**
- **Causa**: Problema de conexión con base de datos
- **Solución**: Recargar página o verificar estado del sistema

### **Tabla vacía al inicio**
- **Causa**: Sistema recién iniciado sin consultas
- **Solución**: Esperar a que el sistema haga consultas o usar datos de ejemplo

## 📈 **Tips para Análisis Efectivo**

### **1. Análisis Semanal**
- Filtrar últimos 7 días
- Observar patrones de precio por día de semana
- Identificar días más caros (generalmente fin de semana)

### **2. Comparación Mensual**
- Comparar mismo período mes anterior
- Identificar tendencias estacionales
- Ajustar estrategias de precios

### **3. Optimización de Ganancias**
- Observar margen promedio actual
- Identificar hoteles más rentables
- Ajustar porcentajes por hotel si es necesario

---

## 🎉 **¡Su Sistema Completo!**

Con esta nueva página, su calculadora de web scraping es ahora una **solución empresarial completa** que incluye:

✅ **Dashboard principal** con resumen
✅ **Página de precios detallados** con filtros
✅ **Base de datos SQLite** confiable  
✅ **API REST** completa
✅ **Actualización en tiempo real**
✅ **Paginación inteligente**
✅ **Filtros avanzados**
✅ **Estadísticas automáticas**

**🌐 Acceda ahora: http://localhost:5000/precios**
