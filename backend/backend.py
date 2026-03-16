import math
import os
import logging
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from fastapi import FastAPI

app = FastAPI(title="AgroLab API")

@app.get("/")
def root():
    return {"mensaje": "AgroLab funcionando"}

@app.get("/saludo")
def saludo():
    return {"mensaje": "Hola desde AgroLab"}
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Importar configuración y modelos de BD
try:
    import models
    from database import SessionLocal, engine
except ImportError:
    from . import models
    from .database import SessionLocal, engine

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# Configurar CORS para permitir que el frontend se comunique con esta API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permite cualquier origen (útil para pruebas locales)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Definir la estructura de datos que esperamos recibir del frontend
class DatosFertilizacion(BaseModel):
    ph: float
    mo: float
    n: float
    p: float
    k: float
    ca: float
    mg: float
    na: float = 0.0
    al: float = 0.0
    h_al: float = 0.0
    textura_suelo: str
    cultivo: str = "cacao"
    municipio: str
    edad_cultivo: int
    num_plantas: int
    area_sembrada: float
    densidad_aparente: float = 1.0
    b: float = 0.0
    zn: float = 0.0
    s: float = 0.0
    meta_rendimiento: float = 1.0
    tipo_recomendacion: str = "convencional"
    etapa_fenologica: str = "produccion"
    altitud: float = 1000.0
    preferencia_n: str = "automatico"
    preferencia_p: str = "automatico"
    preferencia_k: str = "automatico"
    preferencia_ca: str = "automatico"
    preferencia_mg: str = "automatico"
    preferencia_s: str = "automatico"
    preferencia_b: str = "automatico"
    preferencia_zn: str = "automatico"
    plan_reporte: str = "basico" # "basico" o "premium"

try:
    from utils import normalizar_texto
except ImportError:
    from .utils import normalizar_texto

# --- UTILIDADES DE INTERPRETACIÓN AGRONÓMICA (Semáforo Dinámico) ---
def obtener_metas_agronomicas(altitud, textura):
    """
    Retorna los rangos y valores promedio ideales según altitud y las 12 clases texturales USDA.
    """
    textura = textura.lower()
    
    # 1. Rangos de Materia Orgánica según Altitud (Clima)
    if altitud < 1000:
        mo_rangos, mo_ideal = [2.0, 3.5], 2.8
    elif altitud < 2000:
        mo_rangos, mo_ideal = [3.0, 5.0], 4.0
    else:
        mo_rangos, mo_ideal = [5.0, 8.0], 6.5

    # 2. Rangos de Nutrientes según Textura (Agrupación de las 12 clases)
    # Grupo Grueso (Arenosos)
    if any(x in textura for x in ["arenoso", "arenoso franco", "franco arenoso"]):
        p_rangos, p_ideal = [15, 25], 20
        k_rangos, k_ideal = [80, 150], 110
        ca_rangos, ca_ideal = [400, 800], 600
        mg_rangos, mg_ideal = [80, 150], 115
    # Grupo Fino (Arcillosos y Franco-Arcillosos)
    elif any(x in textura for x in ["arcilloso", "arcillo", "arcilla"]):
        p_rangos, p_ideal = [25, 40], 32
        k_rangos, k_ideal = [150, 250], 200
        ca_rangos, ca_ideal = [800, 1500], 1200
        mg_rangos, mg_ideal = [150, 250], 200
    # Grupo Medio (Francos y Limosos)
    else:
        p_rangos, p_ideal = [20, 30], 25
        k_rangos, k_ideal = [120, 200], 160
        ca_rangos, ca_ideal = [600, 1200], 900
        mg_rangos, mg_ideal = [100, 200], 150

    return {
        "ph": ([5.5, 7.0], 6.25),
        "mo": (mo_rangos, mo_ideal),
        "p": (p_rangos, p_ideal),
        "k": (k_rangos, k_ideal),
        "ca": (ca_rangos, ca_ideal),
        "mg": (mg_rangos, mg_ideal),
        "s": ([10, 20], 15)
    }

def interpretar_nivel(valor, rangos, ideal, unidad=""):
    """
    Categoriza un valor y muestra el promedio/ideal de referencia.
    """
    bajo, medio = rangos
    if valor < bajo:
        estado = "<span style='color: #ef4444;'>🔴 BAJO</span>"
    elif valor <= medio:
        estado = "<span style='color: #eab308;'>🟡 MEDIO</span>"
    else:
        estado = "<span style='color: #10b981;'>🟢 ALTO</span>"
        
    return f"{estado} ({valor} {unidad}) | <b>Ref: {ideal} {unidad}</b>"

# --- VALIDACIÓN TÉCNICA (Lógica IA de Anomalías) ---
def validar_anomalias(datos):
    alertas = []
    logger.info(f"IA: Validando datos: pH={datos.ph}, MO={datos.mo}, P={datos.p}, Al={datos.al}")
    
    # Rangos altitudinales y densidades óptimas por cultivo (Colombia)
    # Formato: (min_alt, max_alt, clima, densidad_ideal_ha)
    aptitud_cultivo = {
        "cacao": (0, 1200, "Cálido", 1111),      # 3x3m
        "cafe": (1000, 2000, "Templado", 5000),  # 1.5x1.3m aprox
        "maiz": (0, 2800, "Amplio", 60000),      # Plantas/ha
        "frijol": (1000, 2500, "Templado", 100000), 
        "papa": (2000, 3200, "Frío", 33000), 
        "arandano": (1800, 2800, "Frío", 4000),
        "sacha inchi": (0, 1200, "Cálido", 1100)
    }
    
    cultivo = datos.cultivo.lower().strip()
    altitud = datos.altitud
    num_plantas = datos.num_plantas
    area = datos.area_sembrada
    
    if cultivo in aptitud_cultivo:
        min_alt, max_alt, clima, dens_ideal = aptitud_cultivo[cultivo]
        
        # 1. Validación de Altitud
        if altitud < min_alt:
            alertas.append(f"⚠️ <b>Aptitud Climática</b>: Altitud ({altitud} msnm) inferior al rango óptimo para {cultivo.upper()}.")
        elif altitud > max_alt:
            alertas.append(f"⚠️ <b>Aptitud Climática</b>: Altitud ({altitud} msnm) superior al rango óptimo para {cultivo.upper()}.")
        else:
            alertas.append(f"✅ <b>Aptitud Climática</b>: Altitud ideal (Piso: {clima}).")

        # 2. Validación de Densidad de Siembra
        if area > 0:
            densidad_actual = num_plantas / area
            desviacion = ((densidad_actual - dens_ideal) / dens_ideal) * 100
            
            if abs(desviacion) > 30:
                sentido = "alta" if desviacion > 0 else "baja"
                alertas.append(f"⚠️ <b>Densidad de Siembra</b>: Tienes una densidad muy {sentido} ({round(densidad_actual)} plantas/ha). El promedio ideal es ~{dens_ideal}. Esto afectará la competencia por nutrientes.")
            else:
                alertas.append(f"✅ <b>Densidad de Siembra</b>: Correcta ({round(densidad_actual)} plantas/ha).")


    # pH extremo
    if datos.ph < 3.5 or datos.ph > 9.0:
        alertas.append(f"⚠️ <b>Anomalía de pH</b>: El valor {datos.ph} es extremadamente inusual para suelos agrícolas. Por favor, verifique el equipo de medición.")
    
    # Materia Orgánica sospechosa (Un 80% es imposible en suelo mineral y raro incluso en orgánicos)
    if datos.mo > 10.0:
        if datos.mo > 50.0:
            alertas.append(f"❌ <b>ERROR CRÍTICO MO</b> ({datos.mo}%): Este valor indica que la muestra es abono puro o turba, no suelo mineral. Los cálculos de fertilización no serán válidos.")
        else:
            alertas.append(f"⚠️ <b>Materia Orgánica Muy Alta</b> ({datos.mo}%): Nivel inusual. Verifique si la unidad es correcta o si la muestra tiene exceso de residuos vegetales.")
    
    # Nutrientes en niveles de toxicidad
    if datos.p > 100:
        alertas.append(f"⚠️ <b>Exceso de Fósforo</b> ({datos.p} ppm): Niveles por encima de 100 ppm pueden causar bloqueos severos de Zinc y Hierro.")
    
    if datos.al > 4.0:
        alertas.append(f"⚠️ <b>Toxicidad Crítica de Al</b> ({datos.al} meq): El nivel de aluminio es extremadamente alto y limitará el crecimiento radicular.")
        
    # Inconsistencia Física
    if datos.densidad_aparente < 0.6 or datos.densidad_aparente > 1.7:
        alertas.append(f"⚠️ <b>Densidad Aparente Inusual</b> ({datos.densidad_aparente}): Rango normal para suelos agrícolas es 0.8 - 1.6 g/cm³.")
        
    # Inconsistencia de Edad vs Etapa Fenológica (Ajustado a MESES)
    etapa = datos.etapa_fenologica.lower()
    # Si tiene más de 24 meses (2 años) y sigue en establecimiento (excepto en perennes de muy lento crecimiento, pero 24 es un buen umbral)
    if datos.edad_cultivo > 24 and etapa == "establecimiento":
        alertas.append(f"⚠️ <b>Inconsistencia de Etapa</b>: Un cultivo de {datos.edad_cultivo} meses no debería estar en etapa de 'Establecimiento'. Por favor, verifique si la etapa correcta es 'Producción' o 'Mantenimiento'.")
    
    # Si tiene menos de 2 meses y ya está en producción (muy raro incluso en ciclo corto)
    if datos.edad_cultivo < 2 and etapa in ["floracion", "cuajado", "llenado"]:
        alertas.append(f"⚠️ <b>Inconsistencia de Edad</b>: Un cultivo de solo {datos.edad_cultivo} meses es poco probable que esté en etapa de {etapa.upper()}.")

    logger.info(f"IA: Alertas generadas: {len(alertas)}")
    return alertas

# Definir una función para calcular la recomendación de fertilización
def calcular_fertilizacion(ph, mo, n, p, k, ca, mg, textura_suelo, cultivo, edad_cultivo, municipio=None, db: Session = None, num_plantas: int = 1, area_sembrada: float = 1.0, b: float = 0.0, zn: float = 0.0, s: float = 0.0, meta_rendimiento: float = 1.0, al: float = 0.0, na: float = 0.0, h_al: float = 0.0, densidad_aparente: float = 1.0, tipo_recomendacion: str = "convencional", etapa_fenologica: str = "produccion", altitud: float = 1000.0, pref_n="automatico", pref_p="automatico", pref_k="automatico", pref_ca="automatico", pref_mg="automatico", pref_s="automatico", pref_b="automatico", pref_zn="automatico", plan_reporte="basico"):

    # --- 1. SEMÁFORO DE NUTRIENTES (Interpretación Dinámica) ---
    metas = obtener_metas_agronomicas(altitud, textura_suelo)
    
    # Conversión para el semáforo (Valores internos para comparación)
    # K, Ca, Mg entran en meq/100g, el semáforo usa ppm internamente para los rangos
    k_ppm = k * 390
    ca_ppm = ca * 200
    mg_ppm = mg * 120

    semaforo = {
        "pH (Acidez)": interpretar_nivel(ph, *metas["ph"]),
        "Materia Orgánica (%)": interpretar_nivel(mo, *metas["mo"], "%"),
        "Fósforo (P)": interpretar_nivel(p, *metas["p"], "ppm"),
        "Potasio (K)": interpretar_nivel(k_ppm, *metas["k"], "ppm (eq a " + str(k) + " meq)"),
        "Calcio (Ca)": interpretar_nivel(ca_ppm, *metas["ca"], "ppm (eq a " + str(ca) + " meq)"),
        "Magnesio (Mg)": interpretar_nivel(mg_ppm, *metas["mg"], "ppm (eq a " + str(mg) + " meq)"),
        "Azufre (S)": interpretar_nivel(s, *metas["s"], "ppm"),
    }

    # --- 2. CONTEXTO REGIONAL (Estadísticas basadas en Historial) ---
    contexto_regional = None
    if municipio and db:
        from sqlalchemy import func
        muni_norm = normalizar_texto(municipio)
        logger.info(f"REGIONAL: Buscando datos para municipio normalizado: '{muni_norm}' (Original: '{municipio}')")
        
        # Consulta para promedios históricos del municipio
        stats = db.query(
            func.avg(models.AnalisisSuelo.ph).label("avg_ph"),
            func.avg(models.AnalisisSuelo.mo).label("avg_mo"),
            func.avg(models.AnalisisSuelo.p).label("avg_p"),
            func.avg(models.AnalisisSuelo.k).label("avg_k"),
            func.count(models.AnalisisSuelo.id).label("total")
        ).filter(models.AnalisisSuelo.municipio == muni_norm).first()
        
        logger.info(f"REGIONAL: Resultado query: total={stats.total}, ph={stats.avg_ph}")

        if stats and stats.total >= 3: # Umbral de confianza
            contexto_regional = (
                f"En <b>{muni_norm}</b>, basado en {stats.total} análisis previos, "
                f"el pH promedio es {round(stats.avg_ph, 1)} y la MO es {round(stats.avg_mo, 1)}%. "
                f"Su finca está {'por encima' if ph > stats.avg_ph else 'por debajo'} del promedio local en acidez."
            )
        else:
            contexto_regional = f"Datos históricos limitados para <b>{muni_norm}</b> ({stats.total if stats else 0} registros). Generando perfil inicial para la zona."
    # Lógica de pH y Materia Orgánica
    recomendacion_pH = ""
    if ph < 5.5:
        # Recomendación de encalado basada en aluminio si está presente
        if al > 0.5:
            recomendacion_pH = f"Suelo Ácido con toxicidad por Aluminio ({al} cmol/kg). Aplicar enmiendas calcáreas para neutralizar el Al+3. Se sugiere aplicar cal dolomítica según saturación."
        else:
            recomendacion_pH = "Aplicar enmiendas calcáreas (cal agrícola o dolomita) antes de la fertilización para mejorar la disponibilidad de nutrientes."
    elif ph > 7.3:
        recomendacion_pH = "Rango Alcalino. Aplicar correctivos acidificantes (azufre elemental) y preferir fertilizantes amoniacales."
    else:
        recomendacion_pH = "Rango de pH óptimo (5.5 - 7.0)."

    if mo < 2.5:
        recomendacion_MO = "Incorporar materia orgánica estabilizada (3-5 ton/ha) para mejorar la fertilidad física y biológica."
    else:
        recomendacion_MO = "Niveles adecuados de materia orgánica."

    # Lógica de Nutrientes basada en Extracción, Rendimiento y Etapa
    req_n, req_p, req_k = 0, 0, 0
    req_ca, req_mg, req_s = 0, 0, 0
    req_b, req_zn = 0, 0
    
    cultivo = cultivo.lower().strip()
    etapa = etapa_fenologica.lower().strip()
    
    # Si no es productivo (edad en meses o etapa), la meta de rendimiento es 0
    # Definir meses para inicio de producción aproximados
    inicio_prod_meses = {
        'cacao': 24, 'cafe': 18, 'maiz': 3, 'frijol': 2, 'papa': 3, 'arandano': 12, 'sacha inchi': 8
    }
    meses_min = inicio_prod_meses.get(cultivo, 12)
    es_productivo = etapa in ["floracion", "cuajado", "llenado"] or edad_cultivo >= meses_min
    
    meta_final = meta_rendimiento if es_productivo else 0.0
    
    # Valores de extracción aproximados (kg de nutriente por tonelada de cosecha)
    # Ref: CORPOICA/AGROSAVIA para Colombia
    if "cacao" in cultivo:
        if edad_cultivo < 36: # Levante (Cacao tarda ~3 años en ser plenamente productivo)
            base_n, base_p, base_k = 80, 40, 60
            base_ca, base_mg, base_s = 30, 20, 10
            base_b, base_zn = 0.5, 0.8
            recomendacion_edad = f"Etapa de Levante ({edad_cultivo} meses): Enfoque en desarrollo radicular y formación estructural."
        else: # Adulto (Producción)
            ext_n, ext_p, ext_k = 40, 15, 65
            ext_ca, ext_mg, ext_s = 20, 15, 8
            ext_b, ext_zn = 0.3, 0.5
            
            base_n = ext_n * meta_final + 20 
            base_p = ext_p * meta_final + 10
            base_k = ext_k * meta_final + 30
            base_ca = ext_ca * meta_final + 10
            base_mg = ext_mg * meta_final + 10
            base_s = ext_s * meta_final + 5
            base_b = ext_b * meta_final + 0.2
            base_zn = ext_zn * meta_final + 0.3
            recomendacion_edad = f"Etapa Adulta ({edad_cultivo} meses) en fase de {etapa.upper()} (Meta: {meta_final} t/ha)."
            
    elif "cafe" in cultivo or "café" in cultivo:
        ext_n, ext_p, ext_k = 45, 12, 55
        ext_ca, ext_mg, ext_s = 25, 12, 10
        ext_b, ext_zn = 0.4, 0.6
        
        base_n = ext_n * meta_final + 30
        base_p = ext_p * meta_final + 15
        base_k = ext_k * meta_final + 40
        base_ca = ext_ca * meta_final + 15
        base_mg = ext_mg * meta_final + 12
        base_s = ext_s * meta_final + 8
        base_b = ext_b * meta_final + 0.3
        base_zn = ext_zn * meta_final + 0.4
        recomendacion_edad = f"Café ({edad_cultivo} meses) en etapa de {etapa.upper()} (Meta: {meta_final} t/ha)."
    elif "maiz" in cultivo or "maíz" in cultivo:
        ext_n, ext_p, ext_k = 22, 9, 20
        ext_ca, ext_mg, ext_s = 4, 5, 4
        ext_b, ext_zn = 0.05, 0.1
        
        base_n = ext_n * meta_final + 20
        base_p = ext_p * meta_final + 10
        base_k = ext_k * meta_final + 15
        base_ca = ext_ca * meta_final + 5
        base_mg = ext_mg * meta_final + 5
        base_s = ext_s * meta_final + 5
        base_b = ext_b * meta_final + 0.1
        base_zn = ext_zn * meta_final + 0.2
        recomendacion_edad = f"Maíz ({edad_cultivo} meses) en etapa de {etapa.upper()} (Meta: {meta_final} t/ha)."
    elif "frijol" in cultivo:
        ext_n, ext_p, ext_k = 30, 10, 25
        ext_ca, ext_mg, ext_s = 5, 4, 3
        ext_b, ext_zn = 0.04, 0.08
        
        base_n = (ext_n * meta_final * 0.5) + 10
        base_p = ext_p * meta_final + 10
        base_k = ext_k * meta_final + 15
        base_ca = ext_ca * meta_final + 5
        base_mg = ext_mg * meta_final + 4
        base_s = ext_s * meta_final + 3
        base_b = ext_b * meta_final + 0.1
        base_zn = ext_zn * meta_final + 0.1
        recomendacion_edad = f"Frijol ({edad_cultivo} meses) en etapa de {etapa.upper()} (Meta: {meta_final} t/ha)."
    elif "papa" in cultivo:
        ext_n, ext_p, ext_k = 4.5, 2.0, 8.0
        ext_ca, ext_mg, ext_s = 1.5, 1.2, 1.0
        ext_b, ext_zn = 0.02, 0.04
        
        base_n = ext_n * meta_final + 40 
        base_p = ext_p * meta_final + 30
        base_k = ext_k * meta_final + 50
        base_ca = ext_ca * meta_final + 15
        base_mg = ext_mg * meta_final + 10
        base_s = ext_s * meta_final + 10
        base_b = ext_b * meta_final + 0.2
        base_zn = ext_zn * meta_final + 0.3
        recomendacion_edad = f"Papa ({edad_cultivo} meses) en etapa de {etapa.upper()} (Meta: {meta_final} t/ha)."
    elif "arandano" in cultivo or "arándano" in cultivo:
        ext_n, ext_p, ext_k = 8, 3, 6
        ext_ca, ext_mg, ext_s = 2, 1.5, 1.2
        ext_b, ext_zn = 0.02, 0.03
        
        base_n = ext_n * meta_final + 10
        base_p = ext_p * meta_final + 5
        base_k = ext_k * meta_final + 8
        base_ca = ext_ca * meta_final + 5
        base_mg = ext_mg * meta_final + 3
        base_s = ext_s * meta_final + 3
        base_b = ext_b * meta_final + 0.1
        base_zn = ext_zn * meta_final + 0.1
        recomendacion_edad = f"Arándano ({edad_cultivo} meses) en etapa de {etapa.upper()} (Meta: {meta_final} t/ha)."
    elif "sacha" in cultivo:
        ext_n, ext_p, ext_k = 30, 10, 25
        ext_ca, ext_mg, ext_s = 6, 5, 4
        ext_b, ext_zn = 0.06, 0.1
        
        base_n = ext_n * meta_final + 20
        base_p = ext_p * meta_final + 10
        base_k = ext_k * meta_final + 20
        base_ca = ext_ca * meta_final + 8
        base_mg = ext_mg * meta_final + 6
        base_s = ext_s * meta_final + 5
        base_b = ext_b * meta_final + 0.1
        base_zn = ext_zn * meta_final + 0.2
        recomendacion_edad = f"Sacha Inchi ({edad_cultivo} meses) en etapa de {etapa.upper()} (Meta: {meta_final} t/ha)."
    else:
        base_n, base_p, base_k = 120, 60, 100
        base_ca, base_mg, base_s = 40, 20, 15
        base_b, base_zn = 1.0, 1.5
        recomendacion_edad = f"Plan estándar ({edad_cultivo} meses) basado en mantenimiento general."

    # Factores de ajuste por etapa fenológica (Refinado para todos los nutrientes)
    # [N, P, K, Ca, Mg, S, B, Zn]
    factores = {
        "establecimiento": [0.8, 1.6, 0.7, 1.2, 1.0, 0.9, 1.1, 1.4],
        "crecimiento":      [1.3, 1.1, 0.9, 1.0, 1.2, 1.1, 1.0, 1.3],
        "floracion":        [1.0, 1.5, 1.2, 1.1, 1.0, 1.2, 1.8, 1.2],
        "cuajado":          [1.1, 1.2, 1.3, 1.5, 1.4, 1.2, 1.4, 1.1],
        "llenado":          [1.2, 1.0, 1.7, 1.2, 1.3, 1.1, 1.1, 1.0],
        "proteccion":       [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
    }
    
    f = factores.get(etapa, [1.0] * 8)
    req_n, req_p, req_k = base_n * f[0], base_p * f[1], base_k * f[2]
    req_ca, req_mg, req_s = base_ca * f[3], base_mg * f[4], base_s * f[5]
    req_b, req_zn = base_b * f[6], base_zn * f[7]

    # -----------------------------------------------------------------
    # CÁLCULOS MATEMÁTICOS: Conversión y Eficiencia por Textura USDA
    # -----------------------------------------------------------------
    textura = textura_suelo.lower()
    
    # 1. Ajuste de Densidad Aparente (DA) basado en las 12 clases texturales
    # Valores promedio de DA (g/cm3) para cada clase
    clases_da = {
        "arenoso": 1.55,
        "arenoso franco": 1.50,
        "franco arenoso": 1.45,
        "franco": 1.35,
        "franco limoso": 1.30,
        "limoso": 1.25,
        "franco arcillo arenoso": 1.40,
        "franco arcilloso": 1.30,
        "franco arcillo limoso": 1.25,
        "arcillo arenoso": 1.35,
        "arcillo limoso": 1.20,
        "arcilloso": 1.15
    }
    
    if densidad_aparente == 1.0:
        da = clases_da.get(textura, 1.30)
    else:
        da = densidad_aparente

    profundidad = 20
    # Masa de suelo por ha (ton/ha) = Área (10,000 m2) * Profundidad (0.2 m) * DA (ton/m3)
    masa_suelo_ha = 10000 * (profundidad / 100) * da 
    factor_conversion = (da * profundidad) / 10 # Convierte ppm a kg/ha en 20cm
    
    # 2. Lógica Refinada de Disponibilidad de Nitrógeno (Mineralización)
    # En el trópico, el N disponible depende de la mineralización de la MO según la altitud (temperatura)
    if altitud < 1000:
        tasa_mineralizacion = 0.03 # 3% anual (Cálido)
    elif altitud < 2000:
        tasa_mineralizacion = 0.02 # 2% anual (Templado)
    else:
        tasa_mineralizacion = 0.01 # 1% anual (Frío)
        
    n_disp_kg = mo * masa_suelo_ha * 0.5 * tasa_mineralizacion
    
    # 3. Ajuste de Eficiencia de Nutrientes según pH y Textura
    if ph < 4.5:
        ef_n, ef_p, ef_k = 0.30, 0.10, 0.30
        ef_ca, ef_mg = 0.20, 0.20
    elif ph < 5.0:
        ef_n, ef_p, ef_k = 0.50, 0.20, 0.50
        ef_ca, ef_mg = 0.40, 0.40
    elif ph < 6.0:
        ef_n, ef_p, ef_k = 0.70, 0.45, 0.70
        ef_ca, ef_mg = 0.60, 0.60
    elif ph < 7.2:
        ef_n, ef_p, ef_k = 0.90, 0.65, 0.90 # Rango óptimo
        ef_ca, ef_mg = 0.85, 0.85
    elif ph < 8.0:
        ef_n, ef_p, ef_k = 0.80, 0.40, 0.80
        ef_ca, ef_mg = 0.70, 0.70
    else: # Muy alcalino
        ef_n, ef_p, ef_k = 0.60, 0.25, 0.60
        ef_ca, ef_mg = 0.50, 0.50
    
    num_aplicaciones = 3 # Base estándar
    notas_textura = []

    if "arenoso" in textura:
        ef_n -= 0.15 # Alta lixiviación de N
        ef_k -= 0.10 # Pérdida de K
        num_aplicaciones = 5  # Requiere más fraccionamiento
        notas_textura.append(f"Suelo {textura_suelo.upper()}: Alta permeabilidad. Requiere fertilización muy fraccionada.")
    elif "arcilloso" in textura or "arcillo" in textura:
        ef_p -= 0.10 # Fijación de P
        num_aplicaciones = 2  # Alta retención
        notas_textura.append(f"Suelo {textura_suelo.upper()}: Alta retención. Cuidado con el drenaje y la fijación de Fósforo.")
    else:
        notas_textura.append(f"Suelo {textura_suelo.upper()}: Textura balanceada.")

    # 4. Disponibilidad en Suelo (kg/ha)
    # N disponible ya fue calculado por mineralización arriba.
    p_disp_kg = p * factor_conversion
    # K, Ca, Mg vienen en meq/100g. Conversión a ppm:
    # K: 1 meq = 390 ppm, Ca: 1 meq = 200 ppm, Mg: 1 meq = 120 ppm
    k_disp_kg = (k * 390) * factor_conversion 
    ca_disp_kg = (ca * 200) * factor_conversion
    mg_disp_kg = (mg * 120) * factor_conversion
    s_disp_kg = s * factor_conversion
    
    # 5. Cálculos reales de dosis (Déficit ajustado por eficiencia)
    dosis_n = max(0, (req_n - n_disp_kg) / ef_n)
    dosis_p2o5 = max(0, (req_p - p_disp_kg) / ef_p) * 2.29 # P a P2O5
    dosis_k2o = max(0, (req_k - k_disp_kg) / ef_k) * 1.20 # K a K2O
    
    dosis_ca = max(0, (req_ca - ca_disp_kg) / ef_ca)
    dosis_mg = max(0, (req_mg - mg_disp_kg) / ef_mg)
    dosis_s = max(0, req_s - s_disp_kg)
    dosis_b = max(0, req_b - b)
    dosis_zn = max(0, req_zn - zn)

    
    recomendacion_N = f"Déficit estimado de Nitrógeno: Aplicar {round(dosis_n, 1)} kg/ha de N (utilizar asimilables como Urea o Nitratos)." if dosis_n > 0 else "Niveles de Nitrógeno suficientes."
    recomendacion_P = f"Déficit estimado de Fósforo: Aplicar {round(dosis_p2o5, 1)} kg/ha de P2O5 (fuentes: DAP, MAP, o Roca Fosfórica si el pH es ácido)." if dosis_p2o5 > 0 else "Niveles de Fósforo suficientes."
    recomendacion_K = f"Déficit estimado de Potasio: Aplicar {round(dosis_k2o, 1)} kg/ha de K2O (fuentes: KCl o Sulfato de Potasio)." if dosis_k2o > 0 else "Niveles de Potasio adecuados."
    
    recomendacion_CaMgS = (
        f"Dosis de refuerzo: Ca: {round(dosis_ca, 1)} kg/ha | "
        f"Mg: {round(dosis_mg, 1)} kg/ha | "
        f"S: {round(dosis_s, 1)} kg/ha."
    )

    # -----------------------------------------------------------------
    # CÁLCULOS AVANZADOS: CICE y Balance de Cationes
    # -----------------------------------------------------------------
    # K, Ca, Mg ya vienen en meq/100g desde el frontend
    meq_ca = ca 
    meq_mg = mg 
    meq_k = k
    meq_na = na / 230 if na > 5 else na
    meq_al = al 
    
    cice = meq_ca + meq_mg + meq_k + meq_na + meq_al
    
    sat_ca = (meq_ca / cice * 100) if cice > 0 else 0
    sat_mg = (meq_mg / cice * 100) if cice > 0 else 0
    sat_k = (meq_k / cice * 100) if cice > 0 else 0
    sat_al = (meq_al / cice * 100) if cice > 0 else 0
    
    relacion_ca_mg = meq_ca / meq_mg if meq_mg > 0 else 0
    relacion_mg_k = meq_mg / meq_k if meq_k > 0 else 0
    relacion_k_mg = meq_k / meq_mg if meq_mg > 0 else 0 # Importante para antagonismos
    relacion_ca_mg_k = (meq_ca + meq_mg) / meq_k if meq_k > 0 else 0
    
    sat_bases = ((meq_ca + meq_mg + meq_k + meq_na) / cice * 100) if cice > 0 else 0
    
    # Recomendaciones basadas en Balances (Optimizadas)
    recom_balances = []
    if sat_al > 15:
        recom_balances.append(f"Toxicidad por Aluminio detectada ({round(sat_al,1)}% de saturación). El encalado es OBLIGATORIO.")
    
    # Relación Ca/Mg (Ideal: 3 - 6)
    if relacion_ca_mg < 3:
        recom_balances.append("Relación Ca/Mg baja (<3). Riesgo de deficiencia de Calcio. Usar Cal Agrícola.")
    elif relacion_ca_mg > 6:
        recom_balances.append("Relación Ca/Mg alta (>6). El exceso de Calcio podría bloquear el Magnesio.")
    
    # Relación Mg/K (Ideal: 2.5 - 4.0 para cacao/café)
    if relacion_mg_k < 2.5:
        recom_balances.append(f"Relación Mg/K baja ({round(relacion_mg_k, 1)}). El exceso de Potasio está bloqueando al Magnesio.")
    elif relacion_mg_k > 10:
        recom_balances.append("Relación Mg/K muy alta. Posible deficiencia de Potasio inducida.")

    # Relación (Ca+Mg)/K (Ideal: 10 - 40)
    if relacion_ca_mg_k < 10:
        recom_balances.append("Balance Bases/Potasio bajo (<10). Suelo con desbalance hacia el Potasio.")
    elif relacion_ca_mg_k > 40:
        recom_balances.append("Balance Bases/Potasio alto (>40). El exceso de Ca+Mg puede limitar la absorción de K.")
        
    if sat_k < 3:
        recom_balances.append(f"Baja saturación de Potasio ({round(sat_k,1)}%). Ideal: 3-5% para frutales.")
        
    if sat_bases < 50 and ph < 5.5:
        recom_balances.append(f"Saturación de bases baja ({round(sat_bases, 1)}%). Suelo desaturado, requiere enmiendas.")

    recomendacion_bases = " | ".join(recom_balances) if recom_balances else "Equilibrio catiónico adecuado."
    cice_info = f"CICE: {round(cice, 2)} | Sat. Bases: {round(sat_bases, 1)}% | Sat. Al: {round(sat_al, 1)}% | Ca/Mg: {round(relacion_ca_mg, 1)} | Mg/K: {round(relacion_mg_k, 1)}."

    # Lógica de Microelementos
    recom_micro = []
    if dosis_b > 0:
        recom_micro.append(f"Boro bajo: Aplicar {round(dosis_b, 2)} kg/ha de Boro activo (ej. Borozin o Solubor).")
    if dosis_zn > 0:
        recom_micro.append(f"Zinc bajo: Aplicar {round(dosis_zn, 2)} kg/ha de Zinc (ej. Sulfato de Zinc) para vigor.")
    if s < 10.0:
        recom_micro.append(f"Azufre bajo ({s} ppm): Usar fuentes sulfatadas.")
    
    recomendacion_micro = " | ".join(recom_micro) if recom_micro else "Niveles de microelementos (B, Zn, S) dentro de rangos normales."

    # -----------------------------------------------------------------
    # CÁLCULO DE ENCALAMIENTO (Fórmula de Cochrane optimizada)
    # -----------------------------------------------------------------
    # Req Cal (t/ha) = 1.5 * [Al - (RAS * CICE / 100)]
    # Se añade factor de PRNT (Poder Relativo de Neutralización Total)
    prnt = 0.80 # Asumimos una cal de 80% PRNT (Estándar en Colombia)
    ras_permitida = 15 if "cacao" in cultivo else 20
    
    dosis_cal = 0
    if sat_al > ras_permitida:
        # Fórmula de Cochrane para neutralización de Al
        dosis_cal = 1.5 * (meq_al - (ras_permitida * cice / 100))
        dosis_cal = (dosis_cal / prnt) # Ajuste por calidad de la cal
        dosis_cal = max(0, round(dosis_cal, 2))
        
    if dosis_cal > 0:
        recomendacion_encalado = f"<b>Requerimiento de Cal: {dosis_cal} ton/ha</b> (Ajustado a PRNT 80%). Aplicar cal dolomítica (si Mg es bajo) o cal agrícola al voleo e incorporar 2 meses antes de la fertilización química."
    elif ph < 5.5:
        recomendacion_encalado = "Suelo con acidez moderada. Se sugiere 1.0 ton/ha de cal como mantenimiento para prevenir resacidificación."
    else:
        recomendacion_encalado = "No se requiere encalamiento correctivo."

    # -----------------------------------------------------------------
    # CÁLCULO COMERCIAL (Convencional Nutrimón vs Orgánico Safer)
    # -----------------------------------------------------------------
    if tipo_recomendacion == "organica":
        # MODO ORGÁNICO (Safer Agrobiológicos)
        # Productos Clave: Safer-Mix (MO), Safer-P (Fósforo), Safer-K (Potasio)
        
        # Ajuste por preferencias si el usuario eligió Safer específicamente o dejó automático
        fuente_n = pref_n if pref_n != "automatico" else "Safer-N"
        fuente_p = pref_p if pref_p != "automatico" else "Safer-P"
        fuente_k = pref_k if pref_k != "automatico" else "Safer-K"
        fuente_ca = pref_ca if pref_ca != "automatico" else "Safer-Calcio"
        fuente_mg = pref_mg if pref_mg != "automatico" else "Safer-Magnesio"
        fuente_s = pref_s if pref_s != "automatico" else "Safer-S"
        fuente_b = pref_b if pref_b != "automatico" else "Safer-Boro"
        fuente_zn = pref_zn if pref_zn != "automatico" else "Safer-Zinc"

        kg_safer_mix = (max(dosis_n, dosis_p2o5, dosis_k2o) / 0.04) if dosis_n > 0 else 2000
        total_safer_mix = kg_safer_mix * area_sembrada
        
        recomendacion_comercial = (
            f"<b>Estrategia Orgánica Personalizada:</b><br>"
            f"• <b>Base Orgánica</b>: ~{round(total_safer_mix)} kg de Safer-Mix.<br>"
            f"• <b>Fuentes NPK</b>: {fuente_n}, {fuente_p}, {fuente_k}.<br>"
            f"• <b>Refuerzos Seleccionados</b>: {fuente_ca}, {fuente_mg}, {fuente_s}.<br>"
            f"• <b>Micros Personalizados</b>: {fuente_b}, {fuente_zn}."
        )

        # Refuerzo por Etapa (Safer)
        protocolo_safer = {
            "establecimiento": ("Safer-Raíz", "Safer-Micorrizas"),
            "crecimiento": ("Safer-N", "Safer-Amino"),
            "floracion": ("Safer-Boro", "Safer-Calcio"),
            "cuajado": ("Safer-Fung", "Safer-Amino"),
            "llenado": ("Safer-K", "Safer-Maduración"),
            "proteccion": ("Safer-Biocontrol", "Safer-Mix")
        }

        if etapa in protocolo_safer:
            p1, p2 = protocolo_safer[etapa]
            recomendacion_comercial += f"<br><br><b>Refuerzo Safer para {etapa.upper()}:</b><br>• {p1} + {p2} (Aplicación según ficha técnica)."

        gr_planta_mix = round((kg_safer_mix * (1/num_aplicaciones) * 1000) / num_plantas, 1) if num_plantas > 0 else 0
        cronograma = (
            f"Manejo Orgánico con Safer ({num_aplicaciones} aplicaciones al año):<br>"
            f"• <b>Al Suelo</b>: {gr_planta_mix}g de Safer-Mix por sitio.<br>"
            f"• <b>Inóculo</b>: Aplicar microorganismos (Safer-P/K) en drench en cada ciclo.<br>"
            f"• <b>Foliar</b>: Safer-Amino para recuperación post-estrés."
        )
        
    else:
        # MODO CONVENCIONAL (Nutrimón - Monómeros)
        # 1. Definir fuentes NPK según preferencia o automático
        fuente_n = pref_n if pref_n != "automatico" else "Urea (Nutrimon)"
        fuente_p = pref_p if pref_p != "automatico" else "DAP (Nutrimon)"
        fuente_k = pref_k if pref_k != "automatico" else "KCl (Nutrimon)"
        fuente_ca = pref_ca if pref_ca != "automatico" else "Cal Agricola"
        fuente_mg = pref_mg if pref_mg != "automatico" else "Kieserita (Nutrimon)"
        fuente_s = pref_s if pref_s != "automatico" else "Azufre Elemental"
        fuente_b = pref_b if pref_b != "automatico" else "Solubor"
        fuente_zn = pref_zn if pref_zn != "automatico" else "Zinc-Thor (Fervalle)"

        # Lógica de cálculo simplificada para fuentes personalizadas
        # Nitrógeno
        if "Urea" in fuente_n: conc_n = 0.46
        elif "SAM" in fuente_n or "Sulfato" in fuente_n: conc_n = 0.21
        elif "Nitrato de Calcio" in fuente_n: conc_n = 0.15
        elif "Safer-N" in fuente_n: conc_n = 0.10
        else: conc_n = 0.46

        # Fósforo
        if "DAP" in fuente_p: conc_p = 0.46
        elif "MAP" in fuente_p: conc_p = 0.61
        elif "Fosmac" in fuente_p: conc_p = 0.38 # 0-38-7
        elif "Roca" in fuente_p: conc_p = 0.28
        elif "Safer-P" in fuente_p: conc_p = 0.12
        else: conc_p = 0.46

        # Potasio
        if "KCl" in fuente_k: conc_k = 0.60
        elif "Sulfato" in fuente_k: conc_k = 0.50
        elif "Nitrato de Potasio" in fuente_k: conc_k = 0.44
        elif "Potasium" in fuente_k: conc_k = 0.45
        elif "Potasium Grand" in fuente_k: conc_k = 0.50 # Estimado para engorde
        elif "Safer-K" in fuente_k: conc_k = 0.15
        else: conc_k = 0.60
        
        # Concentraciones para secundarios y micros (Refinado con Catálogo Fervalle Colombia)
        # Calcio
        if "Cal Agricola" in fuente_ca: conc_ca = 0.40 # 40% CaO
        elif "Yeso" in fuente_ca: conc_ca = 0.22 # 22% CaO
        elif "Calbomic" in fuente_ca: conc_ca = 0.23 # 23% CaO
        elif "Safer-Calcio" in fuente_ca: conc_ca = 0.10 
        else: conc_ca = 0.26 

        # Magnesio
        if "Kieserita" in fuente_mg: conc_mg = 0.25 # 25% MgO
        elif "Sulfato de Magnesio" in fuente_mg: conc_mg = 0.16 # 16% MgO
        elif "Calbomic" in fuente_mg: conc_mg = 0.03 # 3% MgO
        elif "Cal Dolomita" in fuente_mg: conc_mg = 0.12 
        elif "Safer-Magnesio" in fuente_mg: conc_mg = 0.08 
        else: conc_mg = 0.16 

        # Azufre
        if "Azufre Elemental" in fuente_s: conc_s = 0.90 # 90% S
        elif "SAM" in fuente_s or "Sulfato" in fuente_s: conc_s = 0.24 # 24% S
        elif "Nematvalle" in fuente_s: conc_s = 0.60 # 60% SO3 -> ~24% S (usando SO3 como referencia de riqueza)
        elif "Safer-S" in fuente_s: conc_s = 0.05 
        else: conc_s = 0.18 

        # Boro
        if "Qualis" in fuente_b: conc_b = 0.03 # 3% B
        elif "Solubor" in fuente_b: conc_b = 0.20 # 20% B
        elif "Safer-Boro" in fuente_b: conc_b = 0.02 
        else: conc_b = 0.10 

        # Zinc
        if "Zinc-Thor" in fuente_zn: conc_zn = 0.10 # 10% Zn
        elif "Brotovalle" in fuente_zn: conc_zn = 0.05 # Zn, Mn, Cu orgánicos
        elif "Safer-Zinc" in fuente_zn: conc_zn = 0.03 
        else: conc_zn = 0.10 


        # Identificar si los productos son líquidos o sólidos (Refinado con Catálogo Real)
        def es_liquido(nombre):
            # Líquidos según catálogo Colombia: Silium, Cuvalle, Brotovalle, Calbomic, Potasium, Fosmac, Blem, Killon, Ramac, Qualis, Zinc-Thor
            # Orgánicos Safer son mayormente líquidos.
            liquidos_keywords = [
                "Silium", "Cuvalle", "Brotovalle", "Calbomic", "Potasium", "Fosmac", 
                "Blem", "Killon", "Ramac", "Qualis", "Zinc-Thor",
                "Safer-N", "Safer-P", "Safer-K", "Safer-Calcio", "Safer-Magnesio", "Safer-S", "Safer-Boro", "Safer-Zinc"
            ]
            return any(l in nombre for l in liquidos_keywords)


        def obtener_presentacion(nombre):
            return "Líquido" if es_liquido(nombre) else "Sólido"

        unidad_n = "L" if es_liquido(fuente_n) else "kg"
        unidad_p = "L" if es_liquido(fuente_p) else "kg"
        unidad_k = "L" if es_liquido(fuente_k) else "kg"
        unidad_ca = "L" if es_liquido(fuente_ca) else "kg"
        unidad_mg = "L" if es_liquido(fuente_mg) else "kg"
        unidad_s = "L" if es_liquido(fuente_s) else "kg"
        unidad_b = "L" if es_liquido(fuente_b) else "kg"
        unidad_zn = "L" if es_liquido(fuente_zn) else "kg"

        total_fuente_n = (dosis_n / conc_n) * area_sembrada if conc_n > 0 else 0
        total_fuente_p = (dosis_p2o5 / conc_p) * area_sembrada if conc_p > 0 else 0
        total_fuente_k = (dosis_k2o / conc_k) * area_sembrada if conc_k > 0 else 0
        
        total_fuente_ca = (dosis_ca / conc_ca) * area_sembrada if dosis_ca > 0 and conc_ca > 0 else 0
        total_fuente_mg = (dosis_mg / conc_mg) * area_sembrada if dosis_mg > 0 and conc_mg > 0 else 0
        total_fuente_s = (dosis_s / conc_s) * area_sembrada if dosis_s > 0 and conc_s > 0 else 0
        total_fuente_b = (dosis_b / conc_b) * area_sembrada if dosis_b > 0 and conc_b > 0 else 0
        total_fuente_zn = (dosis_zn / conc_zn) * area_sembrada if dosis_zn > 0 and conc_zn > 0 else 0
        
        recomendacion_comercial = (
            f"<b>Estrategia Comercial Personalizada:</b><br>"
            f"• <b>Nitrógeno ({fuente_n})</b> [{obtener_presentacion(fuente_n)}]: ~{round(total_fuente_n, 1)} {unidad_n}<br>"
            f"• <b>Fósforo ({fuente_p})</b> [{obtener_presentacion(fuente_p)}]: ~{round(total_fuente_p, 1)} {unidad_p}<br>"
            f"• <b>Potasio ({fuente_k})</b> [{obtener_presentacion(fuente_k)}]: ~{round(total_fuente_k, 1)} {unidad_k}"
        )
        
        extras = []
        if total_fuente_ca > 0: extras.append(f"• <b>Calcio ({fuente_ca})</b> [{obtener_presentacion(fuente_ca)}]: ~{round(total_fuente_ca, 1)} {unidad_ca}")
        if total_fuente_mg > 0: extras.append(f"• <b>Magnesio ({fuente_mg})</b> [{obtener_presentacion(fuente_mg)}]: ~{round(total_fuente_mg, 1)} {unidad_mg}")
        if total_fuente_s > 0: extras.append(f"• <b>Azufre ({fuente_s})</b> [{obtener_presentacion(fuente_s)}]: ~{round(total_fuente_s, 1)} {unidad_s}")
        if total_fuente_b > 0: extras.append(f"• <b>Boro ({fuente_b})</b> [{obtener_presentacion(fuente_b)}]: ~{round(total_fuente_b, 1)} {unidad_b}")
        if total_fuente_zn > 0: extras.append(f"• <b>Zinc ({fuente_zn})</b> [{obtener_presentacion(fuente_zn)}]: ~{round(total_fuente_zn, 1)} {unidad_zn}")
        
        if extras:
            recomendacion_comercial += "<br><br><b>Refuerzos Seleccionados:</b><br>" + "<br>".join(extras)


        # -----------------------------------------------------------------
        # LÓGICA DE CRONOGRAMA TÉCNICO DETALLADO (AJUSTADO POR TIPO DE PRODUCTO Y CANTIDADES)
        # -----------------------------------------------------------------
        # Separar productos sólidos y líquidos para el cronograma
        productos_suelo = []
        productos_foliar = []
        
        # Calcular cantidades por aplicación individual
        factor_app = 1 / num_aplicaciones
        
        if total_fuente_n > 0:
            item = f"{fuente_n}: {round(total_fuente_n * factor_app, 2)} {unidad_n}"
            (productos_foliar if unidad_n == "L" else productos_suelo).append(item)
        if total_fuente_p > 0:
            item = f"{fuente_p}: {round(total_fuente_p * factor_app, 2)} {unidad_p}"
            (productos_foliar if unidad_p == "L" else productos_suelo).append(item)
        if total_fuente_k > 0:
            item = f"{fuente_k}: {round(total_fuente_k * factor_app, 2)} {unidad_k}"
            (productos_foliar if unidad_k == "L" else productos_suelo).append(item)
        if total_fuente_ca > 0:
            item = f"{fuente_ca}: {round(total_fuente_ca * factor_app, 2)} {unidad_ca}"
            (productos_foliar if unidad_ca == "L" else productos_suelo).append(item)
        if total_fuente_mg > 0:
            item = f"{fuente_mg}: {round(total_fuente_mg * factor_app, 2)} {unidad_mg}"
            (productos_foliar if unidad_mg == "L" else productos_suelo).append(item)
        if total_fuente_s > 0:
            item = f"{fuente_s}: {round(total_fuente_s * factor_app, 2)} {unidad_s}"
            (productos_foliar if unidad_s == "L" else productos_suelo).append(item)
        if total_fuente_b > 0:
            item = f"{fuente_b}: {round(total_fuente_b * factor_app, 2)} {unidad_b}"
            (productos_foliar if unidad_b == "L" else productos_suelo).append(item)
        if total_fuente_zn > 0:
            item = f"{fuente_zn}: {round(total_fuente_zn * factor_app, 2)} {unidad_zn}"
            (productos_foliar if unidad_zn == "L" else productos_suelo).append(item)
        
        meses_etapa = {
            "establecimiento": ["Mes 1 (Siembra)", "Mes 3", "Mes 6"],
            "crecimiento": ["Mes 1 (Inicio)", "Mes 4", "Mes 8"],
            "floracion": ["Pre-floración", "Floración (Pico)", "Post-floración"],
            "cuajado": ["Cuajado", "Llenado inicial", "Llenado final"],
            "llenado": ["Mes 1", "Mes 2", "Mes 3 (Cosecha)"],
            "proteccion": ["Cada 4 meses", "Mantenimiento 1", "Mantenimiento 2"]
        }
        
        intervalos = meses_etapa.get(etapa, ["Aplicación 1", "Aplicación 2", "Aplicación 3"])
        if num_aplicaciones == 5: intervalos = ["Mes 1", "Mes 3", "Mes 5", "Mes 7", "Mes 9"]
        elif num_aplicaciones == 2: intervalos = ["Inicio de Lluvias", "Pico de Llenado"]

        items_cronograma = []
        for i in range(num_aplicaciones):
            mes = intervalos[i] if i < len(intervalos) else f"Aplicación {i+1}"
            detalle = []
            if productos_suelo: 
                detalle.append(f"<b>Suelo (kg)</b>: {', '.join(productos_suelo)}")
            if productos_foliar: 
                detalle.append(f"<b>Foliar/Drench (L)</b>: {', '.join(productos_foliar)}")
            
            items_cronograma.append(f"• <b>{mes}</b>:<br> &nbsp;&nbsp;" + "<br> &nbsp;&nbsp;".join(detalle))

        cronograma = (
            f"<b>Plan de Fertilización Fraccionado ({num_aplicaciones} aplicaciones):</b><br>" + 
            "<br>".join(items_cronograma) +
            f"<br><br><i>Cantidades calculadas para un área de {area_sembrada} ha.</i>"
        )




    # --- 5. RESULTADOS FINALES ---
    # Filtrar resultados según el plan seleccionado
    if plan_reporte == "basico":
        recomendaciones = {
            "RESULTADO": f"<h3 style='color: #059669; border-bottom: 2px solid #059669; padding-bottom: 5px;'>REPORTE BÁSICO (GRATUITO)</h3>",
            "Estrategia por Etapa": recomendacion_edad,
            "Semáforo de Nutrientes": "<br>".join([f"• <b>{k}</b>: {v}" for k, v in semaforo.items()]),
            "Requerimiento de Nitrógeno (N)": recomendacion_N,
            "Requerimiento de Fósforo (P)": recomendacion_P,
            "Requerimiento de Potasio (K)": recomendacion_K,
            "Aviso Premium": "<div style='background: #fffbeb; border: 1px solid #fcd34d; padding: 10px; border-radius: 8px; margin-top: 10px; color: #92400e;'><b>¡Mejora a PREMIUM!</b><br>Obtén el Plan Comercial Sugerido (Nutrimón, Fervalle, Safer), el Cronograma de Aplicación detallado por meses, Balance Catiónico y Estadísticas Regionales.</div>"
        }
    else:
        recomendaciones = {
            "RESULTADO": f"<h3 style='color: #059669; border-bottom: 2px solid #059669; padding-bottom: 5px;'>REPORTE PREMIUM (FULL)</h3>",
            "Estrategia por Etapa": recomendacion_edad,
            "Semáforo de Nutrientes": "<br>".join([f"• <b>{k}</b>: {v}" for k, v in semaforo.items()]),
            "Requerimiento de Nitrógeno (N)": recomendacion_N,
            "Requerimiento de Fósforo (P)": recomendacion_P,
            "Requerimiento de Potasio (K)": recomendacion_K,
            "Nutrientes Secundarios (Ca, Mg, S)": recomendacion_CaMgS,
            "Microelementos (B, Zn)": recomendacion_micro,
            "Enmiendas y Acidez": recomendacion_encalado,
            "Balance Catiónico (CICE)": cice_info,
            "Relaciones y Alertas": recomendacion_bases,
            "Plan Comercial Sugerido": recomendacion_comercial,
            "Cronograma de Aplicación": cronograma
        }



    if contexto_regional:
        recomendaciones["Contexto Geográfico"] = contexto_regional

    return recomendaciones

# Dependencia para obtener la sesión de la base de datos
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Ruta API para calcular la fertilización
@app.post("/calcular")
def api_calcular(datos: DatosFertilizacion, db: Session = Depends(get_db)):
    # 1. Validación de IA (Anomalías)
    alertas_ia = validar_anomalias(datos)
    
    # 2. Normalizar antes de guardar
    muni_final = normalizar_texto(datos.municipio)
    cultivo_final = normalizar_texto(datos.cultivo)
    
    # 3. Guardar en base de datos
    nuevo_analisis = models.AnalisisSuelo(
        municipio=muni_final,
        cultivo=cultivo_final,
        edad_cultivo=datos.edad_cultivo,
        textura_suelo=datos.textura_suelo,
        ph=datos.ph,
        mo=datos.mo,
        n=datos.n,
        p=datos.p,
        k=datos.k,
        ca=datos.ca,
        mg=datos.mg,
        na=datos.na,
        al=datos.al,
        h_al=datos.h_al,
        num_plantas=datos.num_plantas,
        area_sembrada=datos.area_sembrada,
        densidad_aparente=datos.densidad_aparente,
        b=datos.b,
        zn=datos.zn,
        s=datos.s,
        meta_rendimiento=datos.meta_rendimiento,
        tipo_recomendacion=datos.tipo_recomendacion
    )
    db.add(nuevo_analisis)
    db.commit()
    db.refresh(nuevo_analisis)

    # 4. Cálculo de Fertilización con preferencias
    recomendaciones = calcular_fertilizacion(
        ph=datos.ph, 
        mo=datos.mo, 
        n=datos.n, 
        p=datos.p, 
        k=datos.k, 
        ca=datos.ca, 
        mg=datos.mg, 
        textura_suelo=datos.textura_suelo,
        cultivo=datos.cultivo,
        edad_cultivo=datos.edad_cultivo,
        municipio=datos.municipio,
        db=db,
        num_plantas=datos.num_plantas,
        area_sembrada=datos.area_sembrada,
        altitud=datos.altitud,
        b=datos.b,
        zn=datos.zn,
        s=datos.s,
        meta_rendimiento=datos.meta_rendimiento,
        al=datos.al,
        na=datos.na,
        h_al=datos.h_al,
        densidad_aparente=datos.densidad_aparente,
        tipo_recomendacion=datos.tipo_recomendacion,
        etapa_fenologica=datos.etapa_fenologica,
        pref_n=datos.preferencia_n,
        pref_p=datos.preferencia_p,
        pref_k=datos.preferencia_k,
        pref_ca=datos.preferencia_ca,
        pref_mg=datos.preferencia_mg,
        pref_s=datos.preferencia_s,
        pref_b=datos.preferencia_b,
        pref_zn=datos.preferencia_zn,
        plan_reporte=datos.plan_reporte  # ✅ Bug corregido: pasar plan seleccionado
    )

    # 5. Inyectar alertas de IA si existen  ✅ Bug corregido: indentación
    if alertas_ia:
        recomendaciones["Validación Técnica (IA)"] = "<br>".join(alertas_ia)

    return recomendaciones

@app.get("/historial")
def api_historial(db: Session = Depends(get_db)):
    # Retornar los últimos 10 análisis ordenados por fecha descendente
    registros = db.query(models.AnalisisSuelo).order_by(models.AnalisisSuelo.fecha_creacion.desc()).limit(10).all()
    return registros

@app.get("/municipios")
def api_municipios(db: Session = Depends(get_db)):
    # Retornar lista de municipios únicos para el datalist del frontend
    municipios = db.query(models.AnalisisSuelo.municipio).distinct().all()
    # Convertir de lista de tuplas a lista de strings y ordenar
    lista_municipios = sorted([m[0] for m in municipios if m[0]])
    return lista_municipios

# --- SERVIR FRONTEND (Unificado para Despliegue) ---
# Intentar localizar la carpeta frontend en diferentes ubicaciones (Local vs Nube)
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if not os.path.exists(frontend_path):
    frontend_path = "frontend" # Fallback para entornos donde la estructura cambie

if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")
    
    @app.get("/")
    async def read_index():
        return FileResponse(os.path.join(frontend_path, "index.html"))
    
    # Servir archivos del root del frontend (como main.js)
    @app.get("/{file_path:path}")
    async def serve_frontend_files(file_path: str):
        full_path = os.path.join(frontend_path, file_path)
        if os.path.isfile(full_path):
            return FileResponse(full_path)
        return FileResponse(os.path.join(frontend_path, "index.html"))

# Ejecución del servidor (FastAPI + Uvicorn)
if __name__ == "__main__":
    import uvicorn
    # Usar puerto de variable de entorno (para Render/Railway) o 8000 por defecto
    port = int(os.environ.get("PORT", 8000))
    print(f"Iniciando servidor de AgroLab en puerto {port}...")
    uvicorn.run(app, host="0.0.0.0", port=port)

