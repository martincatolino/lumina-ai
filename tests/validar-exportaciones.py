"""Validación estática; no requiere n8n, credenciales ni conexión a Internet."""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
files = sorted((root / "workflows").glob("*.json"))
assert len(files) == 8, f"Se esperaban 8 workflows, hay {len(files)}"
workflows = {f.name: json.loads(f.read_text(encoding="utf-8")) for f in files}
ids = {w["id"] for w in workflows.values()}
assert len(ids) == 8

for filename, w in workflows.items():
    assert w["active"] is False, filename
    assert not w.get("pinData"), filename
    assert not w.get("shared"), filename
    names = {n["name"] for n in w["nodes"]}
    assert len(names) == len(w["nodes"]), filename
    for node in w["nodes"]:
        assert not node.get("credentials"), (filename, node["name"])
        dest = node.get("parameters", {}).get("workflowId")
        if dest:
            assert dest["value"] in ids, (filename, node["name"])
    for src, groups in w["connections"].items():
        assert src in names, (filename, src)
        for outputs in groups.values():
            for link in outputs:
                for edge in link:
                    assert edge["node"] in names, (filename, edge)

wa = workflows["06-whatsapp-integration.json"]
nodes = {n["name"]: n for n in wa["nodes"]}
condition = nodes["Detectar_Creacion_Ticket"]["parameters"]["conditions"]["conditions"][0]
assert condition["rightValue"] == "CREAR"
assert condition["operator"]["type"] == "string" and condition["operator"]["operation"] == "equals"
expr = condition["leftValue"]
match = re.search(r"/(.+?)/i\.test\(", expr)
assert match and "? 'CREAR' : 'CONSULTA'" in expr
pattern = re.compile(match.group(1), re.I)
cases = [
    ("Hola", False), ("¿Cuál es el estado del sprint?", False),
    ("CREAR TICKET | Validar historial | Revisar pedidos.", True),
    ("crear ticket | Bug | Descripción", True),
    ("CREAR TICKET | | descripción", False),
    ("CREAR TICKET | título |   ", False),
    ("CREAR TICKET | título", False),
    ("No CREAR TICKET | título | descripción", False),
    ("CREAR TICKET | título | descripción | adicional", False),
]
for message, expected in cases:
    assert bool(pattern.fullmatch(message.strip())) == expected, message

routes = wa["connections"]["Detectar_Creacion_Ticket"]["main"]
assert routes[0][0]["node"] == "Ejecutar_Creacion_Jira"
assert routes[1][0]["node"] == "Consultar_Lumina_AI"
assert wa["connections"]["If"]["main"][0][0]["node"] == "Detectar_Creacion_Ticket"
assert "CONFIGURE_AUTHORIZED_SENDER_WA_ID" in json.dumps(nodes["If"])
assert nodes["Ejecutar_Creacion_Jira"]["onError"] == "continueErrorOutput"
assert nodes["Consultar_Lumina_AI"]["onError"] == "continueErrorOutput"
assert not nodes["Ejecutar_Creacion_Jira"].get("retryOnFail")
main = workflows["01-main-ai-agent.json"]
agent = next(n for n in main["nodes"] if n["name"] == "LUMINA AI - Main Agent")
prompt = agent["parameters"]["options"]["systemMessage"]
assert prompt.strip() == (root / "documentacion/system-prompt.txt").read_text(encoding="utf-8").strip()
assert prompt.strip() in (root / "README.md").read_text(encoding="utf-8")
assert main["connections"]["Documentacion_Lumina_Shop"]["ai_tool"][0][0]["node"] == agent["name"]
assert main["connections"]["Groq Chat Model"]["ai_languageModel"][0][0]["node"] == agent["name"]

# Buscar indicios genéricos de tokens incrustados; no es un escáner exhaustivo.
secrets = re.compile(r"(gsk_[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9_-]{20,}|EAA[A-Za-z0-9_-]{30,}|ATATT[A-Za-z0-9_-]{20,}|eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,})")
for f in files:
    assert not secrets.search(f.read_text(encoding="utf-8")), f"Posible secreto en {f.name}"

print(f"OK: {len(files)} exports JSON, conexiones y subworkflows coherentes.")
print(f"OK: {len(cases)} casos de ruteo comprobados con el patrón exportado.")
print("OK: credenciales retiradas, prompt completo y rutas de error verificadas.")
print("Nota: validación estática; no prueba conectividad ni funcionamiento de los proveedores externos.")
