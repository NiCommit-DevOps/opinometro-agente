"""Mide la exactitud del router con 16 mensajes etiquetados. Necesita la llave de Gemini.

    .venv\\Scripts\\python.exe evaluar_enrutador.py

Adaptado de `07-router-especialistas/evaluar_enrutador.py` del repositorio de clase
`kenjikv/patrones-agenticos`.
"""

import json
import sys

from app.clientes.llm import ClienteLLM
from app.config import RAIZ, cargar_config
from app.patrones.router.enrutador import Enrutador


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    cliente = ClienteLLM(cargar_config())
    enrutador = Enrutador(cliente)
    casos = json.loads((RAIZ / "datos" / "casos_enrutador.json").read_text(encoding="utf-8"))

    aciertos = 0
    for caso in casos:
        ruta = enrutador.clasificar([*caso.get("anteriores", []), {"role": "user", "content": caso["mensaje"]}])
        destino = enrutador.destino_final(ruta)
        acierto = destino == caso["esperada"]
        aciertos += acierto
        print(f"{'OK   ' if acierto else 'FALLO'} {destino:<17} {ruta.confianza:.2f}  {caso['mensaje'][:70]}")
        if not acierto:
            print(f"      Se esperaba {caso['esperada']}. Motivo del router: {ruta.motivo}")

    print(f"\nExactitud: {aciertos}/{len(casos)} = {aciertos / len(casos):.0%}")
    print(f"Costo en el plan de pago: {cliente.uso.costo_usd:.6f} USD")


if __name__ == "__main__":
    main()
