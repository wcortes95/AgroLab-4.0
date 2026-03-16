import datetime
from sqlalchemy import Column, Integer, Float, String, DateTime

try:
    from database import Base
except ImportError:
    from .database import Base

class AnalisisSuelo(Base):
    __tablename__ = "analisis_suelo"

    id = Column(Integer, primary_key=True, index=True)
    
    # Clasificación Geográfica
    municipio = Column(String, index=True)
    
    # Parámetros del Cultivo
    cultivo = Column(String, index=True)
    edad_cultivo = Column(Integer)
    num_plantas = Column(Integer)
    area_sembrada = Column(Float)
    
    # Parámetros Físicos
    textura_suelo = Column(String)
    
    # Parámetros Químicos (Resultados del Lab)
    ph = Column(Float)
    mo = Column(Float)
    n = Column(Float)
    p = Column(Float)
    k = Column(Float)
    ca = Column(Float)
    mg = Column(Float)
    na = Column(Float, default=0.0)
    al = Column(Float, default=0.0)
    h_al = Column(Float, default=0.0)
    b = Column(Float, default=0.0)
    zn = Column(Float, default=0.0)
    s = Column(Float, default=0.0)
    
    # Parámetros Físicos Avanzados
    densidad_aparente = Column(Float, default=1.0)
    
    # Meta
    meta_rendimiento = Column(Float, default=1.0)
    tipo_recomendacion = Column(String, default="convencional")
    etapa_fenologica = Column(String, default="produccion")
    altitud = Column(Float, default=1000.0)
    fecha_creacion = Column(DateTime, default=datetime.datetime.utcnow)
