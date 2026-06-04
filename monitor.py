import requests
import time
import json
import os
from datetime import datetime

# ─────────────────────────────────────────
# CONFIGURACIÓN — edita esto
# ─────────────────────────────────────────
TELEGRAM_TOKEN = "8941041976:AAHCMUPZlg_yvECBPomDrZ7eVtCG-r39R9E"
TELEGRAM_CHAT_ID = "8354798288"
CHECK_INTERVAL = 300  # segundos entre cada revisión (300 = 5 minutos)

# Lista de conciertos a monitorear
# Agrega tantos como quieras
CONCIERTOS = [
    {
        "nombre": "STRAY 25",
        "url": "https://www.ticketmaster.com.mx/straycity-mexico-city-ciudad-de-mexico-25-09-2026/event/1400649DA6177249",  # URL del evento
    },
    {
        "nombre": "STRAY 26",
        "url": "https://www.ticketmaster.com.mx/straycity-mexico-city-ciudad-de-mexico-26-09-2026/event/1400649DA6FD73ED",
    },
]

# ─────────────────────────────────────────
# LÓGICA DEL BOT (no necesitas editar esto)
# ─────────────────────────────────────────

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "es-MX,es;q=0.9",
}

# Frases que Ticketmaster México usa cuando NO hay boletos
FRASES_AGOTADO = [
    "sold out",
    "agotado",
    "no hay boletos disponibles",
    "not available",
    "no tickets available",
    "oferta terminada",
]

# Frases que indican que SÍ hay boletos
FRASES_DISPONIBLE = [
    "comprar boletos",
    "buy tickets",
    "agregar al carrito",
    "add to cart",
    "seleccionar asientos",
    "find tickets",
]

estado_previo = {}  # guarda si cada evento estaba agotado o no


def enviar_telegram(mensaje):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    data = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": mensaje,
        "parse_mode": "HTML",
    }
    try:
        r = requests.post(url, data=data, timeout=10)
        r.raise_for_status()
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ Telegram enviado")
    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ Error Telegram: {e}")


def revisar_concierto(concierto):
    nombre = concierto["nombre"]
    url = concierto["url"]

    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        html = r.text.lower()

        tiene_disponible = any(f in html for f in FRASES_DISPONIBLE)
        tiene_agotado = any(f in html for f in FRASES_AGOTADO)

        # Determinar estado actual
        if tiene_disponible and not tiene_agotado:
            estado_actual = "disponible"
        elif tiene_agotado and not tiene_disponible:
            estado_actual = "agotado"
        elif tiene_disponible and tiene_agotado:
            estado_actual = "disponible"  # Si hay ambas, priorizar disponible
        else:
            estado_actual = "desconocido"

        estado_ant = estado_previo.get(nombre, "desconocido")

        print(f"[{datetime.now().strftime('%H:%M:%S')}] {nombre}: {estado_actual} (antes: {estado_ant})")

        # ¡Alerta! Si cambió de agotado a disponible
        if estado_ant == "agotado" and estado_actual == "disponible":
            mensaje = (
                f"🎟️ <b>¡BOLETOS LIBERADOS!</b>\n\n"
                f"🎵 <b>{nombre}</b>\n"
                f"🔗 {url}\n\n"
                f"⚡ ¡Date prisa, pueden agotarse rápido!"
            )
            enviar_telegram(mensaje)

        # Primera vez que lo detectamos disponible (sin historial previo)
        elif estado_ant == "desconocido" and estado_actual == "disponible":
            mensaje = (
                f"ℹ️ <b>Concierto con boletos disponibles detectado</b>\n\n"
                f"🎵 <b>{nombre}</b>\n"
                f"🔗 {url}"
            )
            enviar_telegram(mensaje)

        estado_previo[nombre] = estado_actual

    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ Error revisando {nombre}: {e}")


def main():
    print("🤖 Bot de Ticketmaster iniciado")
    print(f"📋 Monitoreando {len(CONCIERTOS)} concierto(s)")
    print(f"⏱️  Revisando cada {CHECK_INTERVAL // 60} minutos\n")

    # Mensaje de inicio a Telegram
    enviar_telegram(
        f"🤖 <b>Bot iniciado</b>\n"
        f"Monitoreando {len(CONCIERTOS)} concierto(s) cada {CHECK_INTERVAL // 60} min."
    )

    while True:
        for concierto in CONCIERTOS:
            revisar_concierto(concierto)
            time.sleep(3)  # pausa entre cada concierto para no parecer bot
        
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 💤 Esperando {CHECK_INTERVAL // 60} min...\n")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
