# Documentación Técnica: AgroLab 4.0

AgroLab es un sistema profesional de recomendación de fertilización diseñado para la agricultura tropical colombiana. Integra análisis de suelos, requerimientos por extracción nutricional, balances catiónicos y catálogos comerciales de insumos.

## 1. Arquitectura del Proyecto

El proyecto sigue una arquitectura desacoplada:
- **Backend**: FastAPI (Python 3.x) que gestiona la lógica matemática y la base de datos SQLite.
- **Frontend**: HTML5/JS Moderno con diseño responsivo basado en CSS variables y Grid.
- **Base de Datos**: SQLAlchemy + SQLite para persistencia de análisis y estadísticas regionales.

## 2. Motor de Cálculo Agronómico

El núcleo del sistema reside en `backend.py` y utiliza las siguientes variables críticas:

### A. Mineralización de Nitrógeno (MO)
La disponibilidad de Nitrógeno se calcula basándose en la altitud (temperatura) para estimar la tasa de mineralización de la Materia Orgánica:
- **< 1000 msnm**: 3% anual.
- **1000 - 2000 msnm**: 2% anual.
- **> 2000 msnm**: 1% anual.

### B. Eficiencia por pH y Textura
La eficiencia de los fertilizantes se ajusta dinámicamente:
- **pH**: Curvas de disponibilidad según acidez/alcalinidad.
- **Textura (12 Clases USDA)**: 
  - Suelos Arenosos: Ajuste por lixiviación (requiere + fraccionamiento).
  - Suelos Arcillosos: Ajuste por fijación de Fósforo.

### C. Enmiendas (Cochrane)
Cálculo de encalado mediante la fórmula de Cochrane optimizada para neutralización de Aluminio tóxico, ajustada a un **PRNT del 80%**.

### D. Balance de Cationes (CICE)
Interpretación de relaciones catiónicas críticas:
- **Ca/Mg**: Ideal entre 3 y 6.
- **Mg/K**: Ideal entre 2.5 y 4.0.
- **Saturación de Bases**: Alerta si es inferior al 50%.

## 3. Catálogo Comercial Integrado

El sistema permite elegir fuentes específicas y calcula dosis comerciales automáticas:
- **Nutrimón (Monómeros)**: Urea, DAP, MAP, KCl, SAM, Kieserita, Nitrato de Calcio.
- **Fervalle (Línea Thor)**: P-Thor, K-Thor, Ca-Thor, Mg-Thor, Zinc-Thor, Borozin.
- **Safer Agrobiológicos**: Safer-N, Safer-P, Safer-K, Safer-Mix, Safer-Calcio.

## 4. Componentes de Software

### Backend (`/backend`)
- `backend.py`: Servidor FastAPI y motor de lógica principal.
- `models.py`: Definición de tablas SQLAlchemy para `analisis_suelo`.
- `database.py`: Configuración de conexión SQLite.

### Frontend (`/frontend`)
- `index.html`: Interfaz de usuario con "Semáforo de Nutrientes" y formularios dinámicos.
- `main.js`: Lógica de comunicación con la API (puerto 8001) y exportación a PDF.

### Archivos de Configuración
- `requirements.txt`: Lista de librerías necesarias (FastAPI, Pandas, etc.).
- `setup_project.ps1`: Script para instalar todas las dependencias automáticamente.
- `.gitignore`: Configuración para evitar subir archivos temporales o bases de datos a repositorios.

## 5. Instrucciones de Uso

1. Si es la primera vez, ejecuta `setup_project.ps1` para instalar las librerías.
2. Ejecutar el script `start_agro.ps1` desde PowerShell para iniciar el sistema.
2. Ingresar los datos del análisis de laboratorio (pH, MO, Nutrientes en ppm o meq).
3. Seleccionar las preferencias de productos comerciales.
4. Presionar "Generar Recomendación TÉCNICA".
5. Descargar el reporte en PDF para entrega al agricultor.

---
*Desarrollado como una herramienta de precisión para el sector agrícola.*
