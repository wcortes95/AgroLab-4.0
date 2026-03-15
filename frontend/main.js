// Función que interactúa con el backend para el cálculo de fertilización
async function calcularFertilizacion() {
    console.log("Iniciando cálculo de fertilización...");
    const divResultados = document.getElementById('resultados');
    
    try {
        // 1. Recopilar elementos del DOM de forma segura
        const getVal = (id) => {
            const el = document.getElementById(id);
            if (!el) {
                console.error(`Error: Elemento con id '${id}' no encontrado.`);
                throw new Error(`Error interno: Campo '${id}' no encontrado en la página.`);
            }
            return el.value;
        };

        const phInput = getVal('ph');
        const moInput = getVal('mo');
        const nInput = getVal('n');
        const pInput = getVal('p');
        const kInput = getVal('k');
        const caInput = getVal('ca');
        const mgInput = getVal('mg');
        const textura_suelo = getVal('textura');
        const cultivo = getVal('cultivo');
        const municipio = getVal('municipio');
        const edadInput = getVal('edad');
        const areaInput = getVal('area');
        const plantsInput = getVal('plantas');
        const metaInput = getVal('meta');
        const altitudInput = getVal('altitud');
        const bInput = getVal('b');
        const znInput = getVal('zn');
        const sInput = getVal('s');
        const alInput = getVal('al');
        const naInput = getVal('na');
        const h_alInput = getVal('h_al');
        const daInput = getVal('da');
        const tipo_recom = getVal('tipo_recom');
        const etapa_fenologica = getVal('etapa');
        const prod_n = getVal('prod_n');
        const prod_p = getVal('prod_p');
        const prod_k = getVal('prod_k');
        const prod_ca = getVal('prod_ca');
        const prod_mg = getVal('prod_mg');
        const prod_s = getVal('prod_s');
        const prod_b = getVal('prod_b');
        const prod_zn = getVal('prod_zn');
        const plan_reporte = getVal('plan_reporte');

        // Recopilar elementos para validación visual
        const ids = [
            'ph', 'mo', 'n', 'p', 'k', 'ca', 'mg', 'edad', 'municipio', 
            'area', 'plantas', 'meta', 'altitud', 'b', 'zn', 's', 'al', 
            'na', 'h_al', 'da', 'tipo_recom', 'etapa', 'cultivo', 'textura',
            'prod_n', 'prod_p', 'prod_k', 'prod_ca', 'prod_mg', 'prod_s', 'prod_b', 'prod_zn',
            'plan_reporte'
        ];

        
        const elements = {};
        ids.forEach(id => {
            const el = document.getElementById(id);
            if (el) elements[id] = el;
        });

        // Restaurar estilos de error previos
        Object.values(elements).forEach(el => { if(el) el.style.borderColor = ''; });
        
        // Verificar campos vacíos y validez numérica
        let hayErrores = false;
        const camposNoNumericos = [
            'municipio', 'tipo_recom', 'etapa', 'cultivo', 'textura',
            'prod_n', 'prod_p', 'prod_k', 'prod_ca', 'prod_mg', 'prod_s', 'prod_b', 'prod_zn'
        ];

        for (const [key, el] of Object.entries(elements)) {
            const valor = el.value.trim();
            
            // 1. Validar que no esté vacío
            if (valor === '') {
                el.style.borderColor = 'var(--error)';
                hayErrores = true;
                continue;
            }
            
            // 2. Validar números (solo para campos que deben ser numéricos)
            if (!camposNoNumericos.includes(key)) {
                if (isNaN(valor) || isNaN(parseFloat(valor))) {
                    el.style.borderColor = 'var(--error)';
                    hayErrores = true;
                }
            }
        }

        if (hayErrores) {
            mostrarErrorValidacion("Por favor complete todos los campos resaltados en rojo correctamente.");
            return;
        }

        const datosFormulario = {
            ph: parseFloat(phInput),
            mo: parseFloat(moInput),
            n: parseFloat(nInput),
            p: parseFloat(pInput),
            k: parseFloat(kInput),
            ca: parseFloat(caInput),
            mg: parseFloat(mgInput),
            textura_suelo: textura_suelo,
            cultivo: cultivo,
            municipio: municipio,
            edad_cultivo: parseInt(edadInput),
            area_sembrada: parseFloat(areaInput),
            num_plantas: parseInt(plantsInput),
            meta_rendimiento: parseFloat(metaInput) || 1.0,
            altitud: parseFloat(altitudInput) || 1000.0,
            b: parseFloat(bInput) || 0.0,
            zn: parseFloat(znInput) || 0.0,
            s: parseFloat(sInput) || 0.0,
            al: parseFloat(alInput) || 0.0,
            na: parseFloat(naInput) || 0.0,
            h_al: parseFloat(h_alInput) || 0.0,
            densidad_aparente: parseFloat(daInput) || 1.0,
            tipo_recomendacion: tipo_recom,
            etapa_fenologica: etapa_fenologica,
            preferencia_n: prod_n,
            preferencia_p: prod_p,
            preferencia_k: prod_k,
            preferencia_ca: prod_ca,
            preferencia_mg: prod_mg,
            preferencia_s: prod_s,
            preferencia_b: prod_b,
            preferencia_zn: prod_zn,
            plan_reporte: plan_reporte
        };

        console.log("Enviando datos:", datosFormulario);

        divResultados.innerHTML = `
            <div class="loadingp">
                <div class="spinner"></div>
                Analizando muestra y generando reporte...
            </div>
        `;

        // 2. Enviar los datos al backend
        const apiUrl = "/calcular";
        
        console.log(`Conectando a API en: ${apiUrl}`);

        const respuesta = await fetch(apiUrl, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(datosFormulario)
        });

        if (!respuesta.ok) {
            const errorText = await respuesta.text();
            throw new Error(`Error del servidor (${respuesta.status}): ${errorText || respuesta.statusText}`);
        }

        const recomendaciones = await respuesta.json();
        console.log("Respuesta recibida:", recomendaciones);
        
        let htmlResultados = `
            <div class="report-header">
                <div>
                    <h3>Reporte Técnico</h3>
                    <span class="badge" style="margin-top: 5px; display: inline-block;">Completado</span>
                </div>
                <button onclick="descargarPDF()" style="width: auto; margin: 0; padding: 0.5rem 1rem; background-color: var(--secondary); font-size: 0.875rem;">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-right: 0.25rem;"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
                    Descargar PDF
                </button>
            </div>
            <ul>
        `;
        
        for (const [clave, valor] of Object.entries(recomendaciones)) {
            htmlResultados += `
                <li>
                    <strong>${clave}</strong> 
                    <span class="value">${valor}</span>
                </li>
            `;
        }
        
        htmlResultados += '</ul>';
        divResultados.innerHTML = htmlResultados;

    } catch (error) {
        console.error("Error completo:", error);
        divResultados.innerHTML = `
            <div style="color: var(--error); padding: 1rem; border: 1px solid #fecaca; background: #fef2f2; border-radius: var(--radius-md);">
                <p style="margin: 0; font-weight: 600;">Error al generar recomendación</p>
                <p style="margin: 0.5rem 0 0 0; font-size: 0.875rem;">${error.message}</p>
                <p style="margin: 0.5rem 0 0 0; font-size: 0.75rem; color: #991b1b;">Consulte la consola del navegador para más detalles.</p>
            </div>
        `;
    }
}

// Función auxiliar para mostrar errores de validación sin borrar el formulario
function mostrarErrorValidacion(mensaje) {
    const divResultados = document.getElementById('resultados');
    divResultados.innerHTML = `
        <div style="color: #991b1b; padding: 1rem; border: 1px solid #fecaca; background: #fef2f2; border-radius: var(--radius-md);">
            <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.25rem;">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
                <p style="margin: 0; font-weight: 600;">Error de Validación</p>
            </div>
            <p style="margin: 0; font-size: 0.875rem;">${mensaje}</p>
        </div>
    `;
}

// Función para exportar el reporte a PDF usando html2pdf.js
function descargarPDF() {
    const elemento = document.getElementById('resultados');
    
    // Configuración para el PDF
    const opciones = {
        margin:       10,
        filename:     'Reporte_Fertilizacion_AgroLab.pdf',
        image:        { type: 'jpeg', quality: 0.98 },
        html2canvas:  { scale: 2 },
        jsPDF:        { unit: 'mm', format: 'a4', orientation: 'portrait' }
    };

    // Generar el PDF
    html2pdf().set(opciones).from(elemento).save();
}

// Cargar lista de municipios y configurar eventos al iniciar
document.addEventListener('DOMContentLoaded', async () => {
    console.log("DOM cargado. Configurando eventos...");
    
    // Configurar el evento del botón de forma explícita
    const btn = document.getElementById('btnCalcular');
    if (btn) {
        btn.addEventListener('click', () => {
            console.log("Botón pulsado detectado por EventListener.");
            calcularFertilizacion();
        });
        console.log("EventListener añadido al botón 'btnCalcular'.");
    } else {
        console.error("No se encontró el botón 'btnCalcular' en el DOM.");
    }

    try {
        const respuesta = await fetch("/municipios");
        if (respuesta.ok) {
            const municipios = await respuesta.json();
            const datalist = document.getElementById('municipios-list');
            if (datalist) {
                municipios.forEach(m => {
                    const option = document.createElement('option');
                    option.value = m;
                    datalist.appendChild(option);
                });
                console.log("Municipios cargados en el datalist.");
            }
        }
    } catch (error) {
        console.error("No se pudo cargar la lista de municipios:", error);
    }

    // Lógica para ocultar meta de rendimiento si no es etapa productiva
    const etapaSelect = document.getElementById('etapa');
    const edadInput = document.getElementById('edad');
    const metaGroup = document.getElementById('meta_group');
    const cultivoSelect = document.getElementById('cultivo');

    function actualizarVisibilidadMeta() {
        const etapa = etapaSelect.value;
        const edad = parseInt(edadInput.value) || 0;
        const cultivo = cultivoSelect.value;

        // Definir meses para inicio de producción aproximados
        const inicioProduccion = {
            'cacao': 24,
            'cafe': 18,
            'maiz': 3,
            'frijol': 2,
            'papa': 3,
            'arandano': 12,
            'sacha inchi': 8
        };

        const mesesMinimos = inicioProduccion[cultivo] || 12;
        const esEtapaProductiva = ["floracion", "cuajado", "llenado"].includes(etapa);
        
        if (esEtapaProductiva || edad >= mesesMinimos) {
            metaGroup.style.display = 'flex';
        } else {
            metaGroup.style.display = 'none';
            document.getElementById('meta').value = "0"; // Reset si no es productivo
        }
    }

    if (etapaSelect && edadInput && cultivoSelect) {
        etapaSelect.addEventListener('change', actualizarVisibilidadMeta);
        edadInput.addEventListener('input', actualizarVisibilidadMeta);
        cultivoSelect.addEventListener('change', actualizarVisibilidadMeta);
        actualizarVisibilidadMeta(); // Ejecutar al cargar
    }
});
