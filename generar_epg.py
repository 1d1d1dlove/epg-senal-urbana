import urllib.request
import re
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import xml.etree.ElementTree as ET

URL = "https://urbanaonline.com.ar"
CHANNEL_ID = "SenalUrbana.ar"
TIMEZONE = "-0300"

DIAS_MAP = {
    "lunes": [0], "martes": [1], "miercoles": [2], "miércoles": [2],
    "jueves": [3], "viernes": [4], "sabado": [5], "sábado": [5],
    "sabados": [5], "sábados": [5], "domingo": [6], "domingos": [6],
    "lunes a viernes": [0, 1, 2, 3, 4],
    "sabados y domingos": [5, 6], "sábados y domingos": [5, 6]
}

def obtener_programas():
    req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
    html = urllib.request.urlopen(req).read().decode('utf-8')
    soup = BeautifulSoup(html, 'html.parser')
    
    texto = soup.get_text("\n")
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    
    programas_por_dia = {i: [] for i in range(7)}
    
    for i, linea in enumerate(lineas):
        match_hora = re.search(r'(\d{2}):(\d{2})\s*HS', linea, re.IGNORECASE)
        if match_hora:
            # Ignorar los que son solo Radio 98.9
            if "RADIO 98.9" in linea.upper() and "TV" not in linea.upper():
                continue
                
            hora = int(match_hora.group(1))
            minuto = int(match_hora.group(2))
            
            # Buscar título y días en las líneas siguientes
            titulo = ""
            dias_texto = ""
            for offset in range(1, 5):
                if i + offset < len(lineas):
                    cand = lineas[i + offset]
                    if cand in ["✦", "▣", "♫"] or "SEÑAL URBANA" in cand.upper():
                        continue
                    if not titulo:
                        titulo = cand
                    elif not dias_texto:
                        dias_texto = cand.lower()
                        break
            
            dias_indices = DIAS_MAP.get(dias_texto, [])
            for d in dias_indices:
                programas_por_dia[d].append((hora, minuto, titulo))
                
    for d in range(7):
        programas_por_dia[d].sort(key=lambda x: (x[0], x[1]))
    return programas_por_dia

def generar_xml(programas_por_dia):
    tv = ET.Element("tv", {"generator-info-name": "SenalUrbanaEPG"})
    
    channel = ET.SubElement(tv, "channel", {"id": CHANNEL_ID})
    ET.SubElement(channel, "display-name").text = "Señal Urbana+"
    
    hoy = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Generar grilla para los próximos 3 días
    for delta in range(3):
        fecha = hoy + timedelta(days=delta)
        dia_semana = fecha.weekday()
        progs = programas_por_dia.get(dia_semana, [])
        
        if not progs:
            progs = [(0, 0, "Programación Señal Urbana+")]
        elif progs[0][0] > 0:
            progs.insert(0, (0, 0, "Programación Musical / Continuidad"))
            
        for idx, (h, m, titulo) in enumerate(progs):
            inicio = fecha.replace(hour=h, minute=m)
            if idx + 1 < len(progs):
                nh, nm, _ = progs[idx + 1]
                fin = fecha.replace(hour=nh, minute=nm)
            else:
                fin = fecha + timedelta(days=1)
                
            prog_el = ET.SubElement(tv, "programme", {
                "start": inicio.strftime(f"%Y%m%d%H%M%S {TIMEZONE}"),
                "stop": fin.strftime(f"%Y%m%d%H%M%S {TIMEZONE}"),
                "channel": CHANNEL_ID
            })
            ET.SubElement(prog_el, "title", {"lang": "es"}).text = titulo
            ET.SubElement(prog_el, "desc", {"lang": "es"}).text = "Transmisión en vivo desde Verónica y Punta Indio."

    tree = ET.ElementTree(tv)
    ET.indent(tree, space="  ")
    tree.write("epg.xml", encoding="utf-8", xml_declaration=True)

if __name__ == "__main__":
    progs = obtener_programas()
    generar_xml(progs)
