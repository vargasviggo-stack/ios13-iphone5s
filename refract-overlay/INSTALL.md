# n53 overlay for refract

New files that add the iPhone 5s (`n53`) to [refract](https://github.com/CelestialSayuki/refract).
They do not modify any refract file except one line in `ports/ipsw_sources.py` (below).

## Apply onto a refract checkout

```sh
git clone --recursive https://github.com/CelestialSayuki/refract.git
# copy the overlay into the checkout:
cp refract-overlay/devices/n53.py                     refract/devices/
cp refract-overlay/ports/n53.py                       refract/ports/
mkdir -p refract/patches/device/n53
cp refract-overlay/patches/device/n53/donor_whitelist.py refract/patches/device/n53/
```

Then add this entry by hand to the `_FILES` tuple in `refract/ports/ipsw_sources.py`
(the 5s base; verified with a HEAD request against Apple on 2026-12-27):

```python
("2026WinterFCS/fullrestores/047-28551/FB7714DB-6E9C-4750-8012-082B09341569/iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw",
 "65bb7235c1c8c76c951a37c76746c3e7015fdbe9f05850e1a4705103c1f00238", 3017069797),
```

## Status

The profile loads and refract selects the `n53-ios13` patch chain correctly
(no baseband, no factorydata, like the iPad mini 2 build). **It does not build a usable kernel yet.**

### Open items (the big ones)

1. **iphone6 kernel port config.** The 5s uses `kernelcache.release.iphone6`, different from the A7 iPads'
   `kernelcache.release.ipad4`. The addresses in `patches/shared/impl/carry/native13.py` are the iPad's
   and do **not** apply. They must be re-matched with the epitaxy engine against the iphone6 kernel, as a
   new config. This is the main work.
2. **iPhone model files + A/B RegulatoryImages** (N51/N53): `device/s5l8960x/.../model_files.py` is written
   for the iPad's single image.
3. **4" device tree** (1136×640) and confirming whether a baseband volume exists with `slots identify`.
4. Later: iPhone SE (n69) 13.7 userland instead of the iPad mini 4 (j96).

None of this touches a phone; it is done on the Mac without the device. A real boot also depends on
Activation Lock being cleared first through Apple's official process (see the repo README).

> Inline code comments in the overlay follow refract's upstream house style (Chinese) so the files stay
> easy to merge upstream. Ask if you want them in English instead.
