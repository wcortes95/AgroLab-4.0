from database import SessionLocal
import models
from utils import normalizar_texto
import sys

def normalizar_base_datos():
    db = SessionLocal()
    try:
        print("Obteniendo registros...")
        # Procesar en lotes para evitar problemas de memoria
        batch_size = 1000
        total_procesados = 0
        
        while True:
            # Obtener registros que no están normalizados (esto es difícil de saber sin una bandera, 
            # así que simplemente los procesamos todos)
            registros = db.query(models.AnalisisSuelo).offset(total_procesados).limit(batch_size).all()
            
            if not registros:
                break
            
            for reg in registros:
                muni_orig = reg.municipio
                muni_norm = normalizar_texto(muni_orig)
                
                # Solo actualizar si cambió
                if muni_orig != muni_norm:
                    reg.municipio = muni_norm
                
                # También normalizar cultivo si es necesario
                cultivo_orig = reg.cultivo
                cultivo_norm = normalizar_texto(cultivo_orig)
                if cultivo_orig != cultivo_norm:
                    reg.cultivo = cultivo_norm

            db.commit()
            total_procesados += len(registros)
            print(f"Progreso: {total_procesados} registros procesados...")
            
        print(f"Éxito: Se han normalizado {total_procesados} registros.")
        
    except Exception as e:
        db.rollback()
        print(f"Error durante la normalización: {str(e)}")
    finally:
        db.close()

if __name__ == "__main__":
    normalizar_base_datos()
