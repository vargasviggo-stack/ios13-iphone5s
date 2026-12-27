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
