# Third-party licenses / 第三者ライセンス

This repository’s own source is MIT. Dependencies pulled by `scripts/vendor-deps.ps1`
keep their original licenses. They are not re-licensed as MIT.

このリポジトリ自身のソースは MIT です。`scripts/vendor-deps.ps1` が取得する依存は
元のライセンスのままです。MIT に再ライセンスしません。

| Component | License | Role |
| --- | --- | --- |
| [rawpy](https://github.com/letmaik/rawpy) | MIT | DNG decode helper |
| [LibRaw](https://www.libraw.org/about) (via rawpy wheels) | LGPL-2.1 **or** CDDL-1.0 | RAW/DNG engine. Official rawpy wheels omit GPL demosaic packs. |
| [NumPy](https://numpy.org/) | BSD-3-Clause | Pixel arrays in the helper |
| [CPython](https://docs.python.org/3/license.html) embeddable | PSF License | Helper interpreter (MSVC), because GIMP’s Python is MinGW |
| [libgimp](https://gitlab.gnome.org/GNOME/gimp) / GIMP 3 GI | LGPLv3+ | Plug-in API. GIMP’s LICENSE treats PDB/libgimp plug-ins as mere aggregation, so they need not be GPL. |
| GEGL (used through GIMP) | LGPLv3+ | Pixel buffers |

If you redistribute a built plug-in folder (`vendor/` + `runtime/`), include those
packages’ license files as shipped (rawpy’s `LICENSE` and `LICENSE.LibRaw`,
NumPy’s `LICENSE.txt`, Python’s `LICENSE.txt`).
