# iOS 13.7 → iPhone 5s (n53)

Notas y bitácora de un intento de portar iPadOS/iOS 13.7 al iPhone 5s (`iPhone6,2`, board `n53ap`, A7)
usando el framework **[refract](https://github.com/CelestialSayuki/refract)** (GPL-3.0, de CelestialSayuki),
que ya tiene verificado el iPad Air (j72), un A7 casi gemelo.

Proyecto de hobby sobre un equipo propio. El arranque es siempre *tethered*. Y totalmente vibecoded.

## Estado

Fase de planificación. Nada compilado ni probado en el teléfono todavía.

- `TRASPASO-n53-v2.md` — plan técnico: qué reutiliza refract, qué drivers hay que portar, qué IPSW hacen falta.
- `bitacora.md` — registro de cada intento (build, fallo, cambio).

## Bloqueo actual

El equipo está con **Bloqueo de Activación (Activation Lock)**. Antes de cualquier trabajo con iOS 13 hay que
resolverlo por la vía oficial de Apple (prueba de compra en el Soporte de Apple, recuperación de cuenta en
iforgot.apple.com). El port no evita ese candado.

## Qué NO va en este repo

Nada que identifique al equipo o a su dueño: **IMEI, número de serie, ECID, el IM4M/APTicket, ni los archivos
de activación** (`activation_record.plist`, `IC-Info.sisv`, etc.). Esos se guardan solo fuera de aquí.

## Licencia

Documentación bajo la licencia que elija el autor del repo. El trabajo de código derivado de refract queda
sujeto a GPL-3.0. Este repo no contiene firmware de Apple.
