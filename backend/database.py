import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base

# Ruta absoluta de la BD (relativa al directorio de este archivo)
# Esto evita crear 2 archivos .db distintos según el directorio de trabajo
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLALCHEMY_DATABASE_URL = f"sqlite:///{os.path.join(_BASE_DIR, 'fertilizantes.db')}"

# engine es el motor encargado de enviar instrucciones a la bd
# connect_args={"check_same_thread": False} es necesario para SQLite en FastAPI
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# SessionLocal representa una "sesión" individual con la BD
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class del que heredarán nuestros modelos
Base = declarative_base()
