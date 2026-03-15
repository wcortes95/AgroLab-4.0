from backend import calcular_fertilizacion

# Datos de prueba ajustados a las nuevas unidades (ppm, meq/100g)
ph = 5.2
mo = 1.5
n = 30
p = 20
k = 0.3  # meq/100g
ca = 5.0 # meq/100g
mg = 1.2 # meq/100g
textura_suelo = "Franco"
cultivo = "cacao"
edad_cultivo = 36 # meses
municipio = "NEIVA"
meta_rendimiento = 1.2
tipo_recomendacion = "convencional"
etapa_fenologica = "floracion"
altitud = 1200

res = calcular_fertilizacion(
    ph=ph, 
    mo=mo, 
    n=n, 
    p=p, 
    k=k, 
    ca=ca, 
    mg=mg, 
    textura_suelo=textura_suelo, 
    cultivo=cultivo, 
    edad_cultivo=edad_cultivo,
    municipio=municipio,
    meta_rendimiento=meta_rendimiento,
    tipo_recomendacion=tipo_recomendacion,
    etapa_fenologica=etapa_fenologica,
    altitud=altitud
)

print("\n--- RESULTADOS DE PRUEBA ---")
for clave, valor in res.items():
    print(f"{clave}: {valor}")
