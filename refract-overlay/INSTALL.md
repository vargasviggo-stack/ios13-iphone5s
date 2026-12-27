# Overlay n53 para refract

Archivos nuevos para añadir el iPhone 5s (`n53`) a [refract](https://github.com/CelestialSayuki/refract).
No modifican archivos de refract salvo una línea en `ports/ipsw_sources.py` (abajo).

## Aplicar sobre un clon de refract

```sh
git clone --recursive https://github.com/CelestialSayuki/refract.git
# copiar el overlay dentro del clon:
cp refract-overlay/devices/n53.py                     refract/devices/
cp refract-overlay/ports/n53.py                       refract/ports/
mkdir -p refract/patches/device/n53
cp refract-overlay/patches/device/n53/donor_whitelist.py refract/patches/device/n53/
```

Después, añadir a mano esta entrada a la tupla `_FILES` de `refract/ports/ipsw_sources.py`
(base del 5s; verificada con HEAD contra Apple el 2026-12-27):

```python
("2026WinterFCS/fullrestores/047-28551/FB7714DB-6E9C-4750-8012-082B09341569/iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw",
 "65bb7235c1c8c76c951a37c76746c3e7015fdbe9f05850e1a4705103c1f00238", 3017069797),
```

## Estado

El perfil carga y `refract` selecciona correctamente la cadena de parches de `n53-ios13`
(sin baseband ni factorydata, como el build del iPad mini 2). **Aún no construye un kernel usable.**

### Lo que falta (lo gordo)

1. **Config de port del kernel iphone6.** El 5s usa `kernelcache.release.iphone6`, distinto del
   `kernelcache.release.ipad4` de los iPad A7. Las direcciones de `patches/shared/impl/carry/native13.py`
   son del kernel del iPad y **no** valen. Hay que volver a emparejar con el motor epitaxy contra el
   kernel iphone6 y crear la config propia. Es el trabajo principal.
2. **Archivos de modelo iPhone + RegulatoryImages A/B** (N51/N53): `device/s5l8960x/.../model_files.py`
   está escrito para la imagen única del iPad.
3. **Device tree 4"** (1136×640) y confirmar si hay volumen de baseband con `slots identify`.
4. Más adelante: userland de iPhone SE (n69) 13.7 en vez del iPad mini 4 (j96).

Nada de esto toca el teléfono; se trabaja en la Mac sin el equipo. El arranque real queda pendiente
de resolver antes el Bloqueo de Activación por la vía oficial de Apple.
