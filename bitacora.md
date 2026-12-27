# Bitácora

Un intento por entrada. Sin datos del equipo (IMEI/serial/ECID).

Formato:

```
## AAAA-MM-DD — <título corto>
- Objetivo:
- Build / comando:
- Resultado:
- Error (texto exacto / log):
- Cambio aplicado:
- Siguiente paso:
```

---

## 2026-12-27 — Arranque del proyecto
- Objetivo: revisar viabilidad del port n53 contra refract 1.0.1.
- Resultado: viable con trabajo de drivers. Baseband del 5s = mismo firmware que el iPad Air celular (`Mav7Mav8-10.80.02`).
- Bloqueo encontrado: el equipo tiene Activation Lock; el 2FA de la cuenta falla. Pendiente vía oficial de Apple.
- Siguiente paso: resolver la cuenta/candado antes de escribir en el teléfono; en paralelo, montar el perfil n53 (sin tocar el equipo).

## 2026-12-27 — Perfil n53 creado y validado (sin tocar el teléfono)
- Hecho: `devices/n53.py`, `ports/n53.py`, `patches/device/n53/donor_whitelist.py` (overlay en `refract-overlay/`).
- Datos del 5s leídos del DeviceTree.n53ap real: pmu d2045, codec cs42l67, amp cs35l19, charger n88, touch multi-touch,n51.
- Validación: el perfil importa y refract selecciona la cadena de `n53-ios13` (5 grupos; sin baseband ni factorydata).
- Pendiente principal: la config de port del kernel (el 5s usa kernelcache.release.iphone6, no el del iPad; direcciones a re-derivar).
- Bloqueo de proyecto: Activation Lock sin resolver por vía oficial de Apple; sin eso no hay arranque usable.
