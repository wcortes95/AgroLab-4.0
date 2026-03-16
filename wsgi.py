import sys

project_home = '/home/agrolab/AgroLab'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

from a2wsgi import ASGIMiddleware
from backend.backend import app as fastapi_app

application = ASGIMiddleware(fastapi_app)