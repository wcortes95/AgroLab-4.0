import unicodedata
import re

def normalizar_texto(texto):
    """
    Normaliza el texto:
    - Elimina tildes y caracteres especiales.
    - Convierte a mayúsculas.
    - Elimina espacios extras.
    """
    if not texto or not isinstance(texto, str):
        return ""
    
    # Eliminar acentos
    texto = unicodedata.normalize('NFD', texto)
    texto = texto.encode('ascii', 'ignore').decode("utf-8")
    
    # Convertir a mayúsculas y quitar espacios extras
    texto = texto.upper().strip()
    
    # Eliminar caracteres no alfanuméricos excepto espacios
    texto = re.sub(r'[^A-Z0-9\s]', '', texto)
    
    # Reemplazar múltiples espacios por uno solo
    texto = re.sub(r'\s+', ' ', texto)
    
    return texto
