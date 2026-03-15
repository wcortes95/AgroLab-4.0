import pandas as pd
import models
from database import SessionLocal, engine
import os

from utils import normalizar_texto

# Asegurar que las tablas existan
models.Base.metadata.create_all(bind=engine)

def importar_desde_excel(ruta_archivo):
    print(f"Iniciando importación desde: {ruta_archivo}")
    if not os.path.exists(ruta_archivo):
        print(f"Error: No se encuentra el archivo en {ruta_archivo}")
        return

    try:
        # Leer el archivo Excel
        print("Leyendo archivo Excel (esto puede tardar)...")
        df = pd.read_excel(ruta_archivo)
        print(f"Archivo cargado. Total filas: {len(df)}")
        
        # Iniciar sesión de base de datos
        db = SessionLocal()
        
        registros_creados = 0
        
        for index, row in df.iterrows():
            # Función auxiliar para convertir a float manejando 'ND' o nulos
            def limpiar_valor(v):
                try:
                    if pd.isna(v) or str(v).strip().upper() == 'ND':
                        return 0.0
                    # Limpiar caracteres no numéricos si existen
                    val_str = str(v).replace(',', '.')
                    return float(val_str)
                except:
                    return 0.0

            # Mapear columnas del Excel al modelo de base de datos
            # Usar normalizar_texto para campos de texto
            nuevo_registro = models.AnalisisSuelo(
                municipio=normalizar_texto(str(row.get('Municipio', 'Desconocido'))),
                cultivo=normalizar_texto(str(row.get('Cultivo', 'Desconocido'))),
                edad_cultivo=limpiar_valor(row.get('Tiempo de establecimiento')), 
                textura_suelo='FRANCO', 
                ph=limpiar_valor(row.get('pH agua:suelo')),
                mo=limpiar_valor(row.get('Materia organica')),
                n=limpiar_valor(row.get('Nitrógeno total', 0)), 
                p=limpiar_valor(row.get('Fósforo Bray II')),
                k=limpiar_valor(row.get('Potasio intercambiable')),
                ca=limpiar_valor(row.get('Calcio intercambiable')),
                mg=limpiar_valor(row.get('Magnesio intercambiable')),
                na=limpiar_valor(row.get('Sodio intercambiable')),
                al=limpiar_valor(row.get('Aluminio intercambiable')), 
                h_al=limpiar_valor(row.get('Acidez Intercambiable')),
                b=limpiar_valor(row.get('Boro disponible')),      
                zn=limpiar_valor(row.get('Zinc disponible Olsen')),     
                s=limpiar_valor(row.get('Azufre Fosfato monocalcico')),    
                densidad_aparente=limpiar_valor(row.get('Densidad aparente', 1.0)) or 1.0,
                meta_rendimiento=1.0,
                num_plantas=1,
                area_sembrada=1.0
            )
            db.add(nuevo_registro)
            registros_creados += 1
            
            # Commit parcial cada 5000 registros para mayor eficiencia
            if registros_creados % 5000 == 0:
                db.commit()
                print(f"Progreso: {registros_creados} filas procesadas...")
        
        db.commit()
        db.close()
        print(f"Exito: Se han importado {registros_creados} registros desde el Excel.")

        
    except Exception as e:
        print(f"Error durante la importación: {str(e)}")

import sys

# Ejemplo de uso
if __name__ == "__main__":
    if len(sys.argv) > 1:
        archivo = sys.argv[1]
    else:
        archivo = input("Introduce la ruta completa del archivo Excel: ")
    importar_desde_excel(archivo)
