# Port iOS 13.7 → iPhone 5s (n53) · traspaso v2

Corrige a `PROMPT-macOS-n53.txt`. Revisado contra refract 1.0.1 (commit `51ffb14`) y contra el DeviceTree
y los kernels extraídos de los IPSW oficiales. **Nada se ha compilado ni probado en el teléfono todavía.**

## Correcciones al traspaso original

| Decía | Realidad |
| --- | --- |
| iOS 12 "nunca se toca" | Solo si se instala en particiones nuevas. El valor por defecto de refract es **sobrescribir s1/s2**. Poner `"default_placement": "new"` en `ports/n53.py` y usar siempre `--system new:13`. |
| Copiar j72 y ajustar nombres | Falta portar drivers de kernel propios del 5s (tabla de abajo). Es el trabajo principal. |
| Parche de activación (sección 7) | **Se mantiene, y va primero.** En j72 la activación normal funciona, pero con baseband sano. Aquí se sospecha baseband roto: ver la sección siguiente. |
| Touch ID casi seguro muerto | refract ya incluye un puente propio para el SEP de iOS 12 (`mesa_bridge`, GPL-3.0) para el mismo kernel j96 13.7. Está hecho para A8 y sin verificar, pero es un punto de partida. No hace falta el de surrealra1n. |
| El módem es distinto al del iPad | Es el mismo firmware: `Mav7Mav8-10.80.02` en n53 y j72. Lo no probado es la voz y la SIM. |
| `patches/device/j72/rootfs/model_files` | Ya no existe: está en `patches/device/s5l8960x/`. En `patches/device/j72/` solo queda `donor_whitelist.py`. |
| Userland del iPad mini 4 (j96) | Es una interfaz de iPad. Mejor donante: iPhone SE (n69) 13.7, misma pantalla de 4". |
| Sacar el ECID a mano | refract extrae el IM4M él mismo (etapa `extract-im4m`). |

**No ejecutar nunca `refract.py llb dfu` en un A7.** En el iPad mini 2 dejó el equipo sin arrancar hasta restaurar
con Finder, con borrado total. refract lo bloquea con `llb_dfu_blocked`: copiar ese campo a `devices/n53.py`.

## Baseband posiblemente roto: copia de la activación primero

Sospecha del dueño, **sin confirmar**. El traspaso original da el IMEI por válido, pero salió de un backup de iTunes,
que puede guardar un valor antiguo.

- Con el baseband muerto, el teléfono puede no volver a activarse tras un borrado. Por eso **no restaurar, no borrar
  y no actualizar** hasta aclararlo: restaurar iOS 12 deja de ser una red de seguridad.
- Diagnóstico: Ajustes > General > Información (IMEI y Firmware del módem) y `ideviceinfo -k BasebandVersion`.
- refract no guarda la activación: su copia automática solo cubre `state/` (tickets, particiones, piezas de sistema).
- Archivos a copiar del volumen Data de iOS 12, por ramdisk y en solo lectura (rutas por confirmar en el equipo):
  `activation_record.plist`, `IC-Info.sisv`, `com.apple.commcenter.device_specific_nobackup.plist` y `data_ark.plist`.
- Guardar con SHA-256 y dos copias fuera del teléfono. Contienen identificadores y claves: **nunca subirlos a GitHub**.
- Solo sirven para este mismo equipo. No está probado que iOS 13 acepte el registro emitido para iOS 12.
- Primer build sin la función `baseband` (como j85). Se añade después si el módem resulta sano.

## IPSW

| Archivo | Uso | SHA-256 |
| --- | --- | --- |
| `iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw` | base (n53) | `65bb7235c1c8c76c951a37c76746c3e7015fdbe9f05850e1a4705103c1f00238` |
| `iPad_64bit_TouchID_13.7_17H35_Restore.ipsw` | kernel (j96) y tabla de volúmenes (j97) | `a99f42f2c99b599b3b9357b2d45813dfe909604a78d6fc66c3d8b5f478f4f9d1` |
| `iPhone_4.0_64bit_13.7_17H35_Restore.ipsw` | **nuevo**: userland de iPhone SE (n69), 3,76 GB | `3ef97c85f1c9674aaab7d51642ff13a5feecc1e7ab05a2c4f057a37fbf8dee8f` |

Los drivers A7 se toman del kernel 12.5.8 del iPad Air. refract baja solo ese archivo suelto; no hace falta el IPSW entero.

## Datos para `devices/n53.py` (leídos del DeviceTree.n53ap)

- product `iPhone6,2` · model `n53ap` · product_id `2b39375b336c27517af4d033b22b5aade4b76148`
- pmu `d2045` · codec `cs42l67` · amp `cs35l19` · charger `n88`
- touch **`multi-touch,n51`** (no "n53")
- rootfs_entry `038-87199-058.dmg` · memoria: base `0x800000000`, 1 GB
- Userland n69 13.7: rootfs_entry `038-68356-036.dmg`
- Pendiente: `cl_platform` (enum de CoreLocation, está en `locationd`) y confirmar particiones con `slots identify`

## Drivers del 5s frente al iPad Air

| Hardware | Driver | ¿En el kernel j96 13.7? | Situación en refract |
| --- | --- | --- | --- |
| PMU d2045 | AppleD2045PMU | No | **Por portar**; hay modelo en D2089 (j72) y D2186 (n56). Crítico para arrancar |
| Panel | ApplePinotLCD | No | Portado para n56 |
| Alimentación de pantalla | AppleChestnutDisplayPMU | No | Portado para n56 |
| Bus MIPI DSI | AppleSamsungMIPIDSI | No | Ya en la lista de j72, sin uso real allí (su panel es eDP) |
| Retroiluminación lm3534 | AppleLMBacklight | Sí | Comprobar |
| Táctil | AppleMultitouchSPIC1F57 (parámetros) | No | Tomarlos del kernel n53, como hace j85 |
| Audio | AppleCS42L67Audio | No | Portado para n56 |
| Amplificador | AppleCS35L19Amp | Sí | Igual que j85 |
| Touch ID | AppleMesaSEPDriver y sensor | Sí | Falta adaptar el puente SEP |
| Wi-Fi | BCM43342 (`cabernet`) | — | j72 usa BCM4324: cambian firmware y rutas `4324b5` |

El motor asume direcciones del kernel de j72 o de iphone7. Los drivers exclusivos del 5s hay que tomarlos del
kernel n53 y emparejarlos de nuevo.

## Riesgo del userland n69

Los parches de userland de A7 (GPU, baseband, sensores) llevan posiciones fijas de la caché del iPad (j96).
Con la caché del iPhone SE hay que volver a derivarlas. El kernel es el mismo con cualquiera de los dos userlands.

## Orden de trabajo

0. Diagnosticar el baseband y copiar la activación, antes de cualquier escritura en el teléfono.
1. `devices/n53.py`, `ports/n53.py` (experimental, `default_placement: new`) y `donor_whitelist`.
2. Kernel sin teléfono: drivers A7 compartidos + D2045, MIPI DSI, Pinot, Chestnut y táctil.
3. Primer arranque: buscar pantalla, táctil y consola.
4. Userland n69: GPU, Wi-Fi, Bluetooth, sensores.
5. Audio, baseband, cámara. Touch ID al final.

## Reglas

- IPSW en el pendrive; clon y build en el SSD interno.
- Copia de seguridad completa y Buscar mi iPhone desactivado antes de escribir en el teléfono.
- Arranque siempre tethered. Anotar cada intento: build, fallo y cambio.
