# Third-party notices — OGR FEM2D

OGR FEM2D is free software under the **GNU Affero General Public License v3.0 or later**
(`LICENSE`). The source of each version is at its tag,
`https://github.com/samuelsl27/OGR-FEM2D/tree/vX.Y.Z` (Help > About OGR FEM2D gives the
link of the version installed).

The installed program carries the libraries below, each under its own licence. They are
kept as separate files in the program's folder: the libraries under the LGPL (Qt,
PySide6, shiboken6, GEOS) can be replaced by other builds of the same version.

*Written by `packaging/notices.py` from the environment the program is frozen in and from
`rust/Cargo.lock`; do not edit by hand.*

## Python distributions

| Distribution | Version | Licence | Source |
|---|---|---|---|
| charset-normalizer | 3.5.2 | MIT | https://github.com/jawah/charset_normalizer/blob/master/CHANGELOG.md |
| contourpy | 1.4.0 | BSD-3-Clause | https://github.com/contourpy/contourpy |
| cycler | 0.12.1 | BSD License | https://matplotlib.org/cycler/ |
| ezdxf | 1.4.5 | MIT License | https://github.com/mozman/ezdxf |
| fonttools | 4.68.0 | MIT | http://github.com/fonttools/fonttools |
| h5py | 3.16.0 | BSD-3-Clause | https://www.h5py.org/ |
| kiwisolver | 1.5.1 | BSD License | https://github.com/nucleic/kiwi |
| matplotlib | 3.11.2 | Python Software Foundation License | https://matplotlib.org |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | https://numpy.org |
| ogr-core | 0.2.36 | GNU Affero General Public License v3 or later (AGPLv3+) | https://opengeorock.org |
| ogr-gui | 0.2.0 | GNU Affero General Public License v3 or later (AGPLv3+) | https://opengeorock.org |
| packaging | 26.3 | Apache-2.0 OR BSD-2-Clause | https://packaging.pypa.io/ |
| pillow | 13.0.0 | MIT-CMU | https://pillow.readthedocs.io/en/stable/releasenotes/index.html |
| pyparsing | 3.3.3 | MIT | https://pyparsing-docs.readthedocs.io/en/latest/ |
| PySide6 | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| PySide6_Addons | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| PySide6_Essentials | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| PySide6_Pdf | 6.12.0.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| PySide6_WebEngine | 6.12.0.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| python-dateutil | 4.0.0 | BSD-3-Clause | https://github.com/dateutil/dateutil |
| QtAwesome | 1.4.2 | MIT License | https://github.com/spyder-ide/qtawesome |
| QtPy | 2.4.3 | MIT License | https://github.com/spyder-ide/qtpy |
| reportlab | 5.1.0 | BSD License | https://www.reportlab.com/ |
| scipy | 1.18.1 | BSD License | https://scipy.org/ |
| shapely | 2.2.0 | BSD-3-Clause | https://shapely.readthedocs.io/ |
| shiboken6 | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| typing_extensions | 4.16.0 | PSF-2.0 | https://github.com/python/typing_extensions/issues |
| tzdata | 2026.6 | Apache-2.0 | https://github.com/python/tzdata |

## Native libraries inside those distributions

| Library | Licence | Comes with | Source |
|---|---|---|---|
| Python | PSF-2.0 | the interpreter | https://www.python.org |
| Qt 6 | LGPL-3.0-only | PySide6 | https://download.qt.io/official_releases/qt/ |
| HDF5 | BSD-3-Clause (HDF5 licence) | h5py | https://github.com/HDFGroup/hdf5 |
| GEOS | LGPL-2.1-or-later | shapely | https://github.com/libgeos/geos |
| OpenBLAS | BSD-3-Clause | numpy, scipy | https://github.com/OpenMathLib/OpenBLAS |
| libjpeg-turbo, libpng, zlib, FreeType and the other image libraries | their own (IJG, libpng, Zlib, FTL) | pillow, matplotlib | https://github.com/python-pillow/Pillow |
| Font Awesome Free (icons) | CC BY 4.0 and SIL OFL 1.1 | qtawesome | https://github.com/FortAwesome/Font-Awesome |

## Crates of the engine (`rust/Cargo.lock`)

The compiled engine (`ogr_fem2d._engine`) is built from these crates; the MIT,
Apache-2.0, BSD and Zlib licences ask that their notices go with it: each crate's
licence text is in its source, at the repository given.

| Crate | Version | Licence | Repository |
|---|---|---|---|
| aho-corasick | 1.1.5 | Unlicense OR MIT | https://github.com/BurntSushi/aho-corasick |
| atomic-wait | 1.1.0 | BSD-2-Clause | https://github.com/m-ou-se/atomic-wait |
| autocfg | 1.5.1 | Apache-2.0 OR MIT | https://github.com/cuviper/autocfg |
| bitflags | 2.13.2 | MIT OR Apache-2.0 | https://github.com/bitflags/bitflags |
| bytemuck | 1.25.2 | Zlib OR Apache-2.0 OR MIT | https://github.com/Lokathor/bytemuck |
| bytemuck_derive | 1.12.1 | Zlib OR Apache-2.0 OR MIT | https://github.com/Lokathor/bytemuck |
| byteorder | 1.5.1 | Unlicense OR MIT | https://github.com/BurntSushi/byteorder |
| cfg-if | 1.0.5 | MIT OR Apache-2.0 | https://github.com/rust-lang/cfg-if |
| crossbeam | 0.8.5 | MIT OR Apache-2.0 | https://github.com/crossbeam-rs/crossbeam |
| crossbeam-channel | 0.5.17 | MIT OR Apache-2.0 | https://github.com/crossbeam-rs/crossbeam |
| crossbeam-deque | 0.8.8 | MIT OR Apache-2.0 | https://github.com/crossbeam-rs/crossbeam |
| crossbeam-epoch | 0.9.21 | MIT OR Apache-2.0 | https://github.com/crossbeam-rs/crossbeam |
| crossbeam-queue | 0.3.14 | MIT OR Apache-2.0 | https://github.com/crossbeam-rs/crossbeam |
| crossbeam-utils | 0.8.23 | MIT OR Apache-2.0 | https://github.com/crossbeam-rs/crossbeam |
| crunchy | 0.2.4 | MIT | https://github.com/eira-fransham/crunchy |
| defer | 0.2.1 | MIT/Apache-2.0 | https://github.com/andrewhickman/defer/ |
| dyn-stack | 0.13.2 | MIT | https://codeberg.org/sarah-quinones/dyn-stack |
| dyn-stack-macros | 0.1.3 | MIT | https://github.com/kitegi/dynstack/ |
| either | 1.19.0 | MIT OR Apache-2.0 | https://github.com/rayon-rs/either |
| enum-as-inner | 0.6.1 | MIT/Apache-2.0 | https://github.com/bluejekyll/enum-as-inner |
| equator | 0.2.2 | MIT | https://github.com/sarah-ek/equator/ |
| equator | 0.4.2 | MIT | https://github.com/sarah-ek/equator/ |
| equator | 0.6.0 | MIT | https://github.com/sarah-ek/equator/ |
| equator-macro | 0.2.1 | MIT | https://github.com/sarah-ek/equator/ |
| equator-macro | 0.4.2 | MIT | https://github.com/sarah-ek/equator/ |
| equator-macro | 0.6.0 | MIT | https://github.com/sarah-ek/equator/ |
| faer | 0.24.4 | MIT | https://codeberg.org/sarah-quinones/faer |
| faer-traits | 0.24.0 | MIT | https://codeberg.org/sarah-quinones/faer |
| gemm | 0.19.0 | MIT | https://github.com/sarah-ek/gemm/ |
| gemm-c32 | 0.19.0 | MIT | https://github.com/sarah-ek/gemm/ |
| gemm-c64 | 0.19.0 | MIT | https://github.com/sarah-ek/gemm/ |
| gemm-common | 0.19.0 | MIT | https://github.com/sarah-ek/gemm/ |
| gemm-f16 | 0.19.0 | MIT | https://github.com/sarah-ek/gemm/ |
| gemm-f32 | 0.19.0 | MIT | https://github.com/sarah-ek/gemm/ |
| gemm-f64 | 0.19.0 | MIT | https://github.com/sarah-ek/gemm/ |
| generativity | 1.2.1 | MIT OR Apache-2.0 | https://github.com/CAD97/generativity |
| generator | 0.8.13 | MIT/Apache-2.0 | https://github.com/Xudong-Huang/generator-rs.git |
| half | 2.7.1 | MIT OR Apache-2.0 | https://github.com/VoidStarKat/half-rs |
| heck | 0.5.0 | MIT OR Apache-2.0 | https://github.com/withoutboats/heck |
| hermit-abi | 0.5.3 | MIT OR Apache-2.0 | https://github.com/hermit-os/hermit-rs |
| interpol | 0.2.1 | MIT | https://github.com/tanakh/interpol |
| lazy_static | 1.5.1 | MIT OR Apache-2.0 | https://github.com/rust-lang-nursery/lazy-static.rs |
| libc | 0.2.191 | MIT OR Apache-2.0 | https://github.com/rust-lang/libc |
| libm | 0.2.16 | MIT | https://github.com/rust-lang/compiler-builtins |
| log | 0.4.35 | MIT OR Apache-2.0 | https://github.com/rust-lang/log |
| loom | 0.7.3 | MIT | https://github.com/tokio-rs/loom |
| matchers | 0.2.0 | MIT | https://github.com/hawkw/matchers |
| matrixmultiply | 0.3.11 | MIT/Apache-2.0 | https://github.com/bluss/matrixmultiply/ |
| memchr | 2.8.3 | Unlicense OR MIT | https://github.com/BurntSushi/memchr |
| nano-gemm | 0.2.2 | MIT | https://github.com/sarah-ek/nano-gemm/ |
| nano-gemm-c32 | 0.2.1 | MIT | https://github.com/sarah-ek/nano-gemm/ |
| nano-gemm-c64 | 0.2.1 | MIT | https://github.com/sarah-ek/nano-gemm/ |
| nano-gemm-codegen | 0.2.1 | MIT | https://github.com/sarah-ek/nano-gemm/ |
| nano-gemm-core | 0.2.1 | MIT | https://github.com/sarah-ek/nano-gemm/ |
| nano-gemm-f32 | 0.2.1 | MIT | https://github.com/sarah-ek/nano-gemm/ |
| nano-gemm-f64 | 0.2.1 | MIT | https://github.com/sarah-ek/nano-gemm/ |
| ndarray | 0.17.2 | MIT OR Apache-2.0 | https://github.com/rust-ndarray/ndarray |
| nu-ansi-term | 0.50.3 | MIT | https://github.com/nushell/nu-ansi-term |
| num-complex | 0.4.6 | MIT OR Apache-2.0 | https://github.com/rust-num/num-complex |
| num-integer | 0.1.47 | MIT OR Apache-2.0 | https://github.com/rust-num/num-integer |
| num-traits | 0.2.19 | MIT OR Apache-2.0 | https://github.com/rust-num/num-traits |
| num_cpus | 1.17.0 | MIT OR Apache-2.0 | https://github.com/seanmonstar/num_cpus |
| numpy | 0.30.0 | BSD-2-Clause | https://github.com/PyO3/rust-numpy |
| ogr-fem2d-engine | 0.0.185 | AGPL-3.0-or-later | this program |
| once_cell | 1.21.4 | MIT OR Apache-2.0 | https://github.com/matklad/once_cell |
| paste | 1.0.15 | MIT OR Apache-2.0 | https://github.com/dtolnay/paste |
| pin-project-lite | 0.2.19 | Apache-2.0 OR MIT | https://github.com/taiki-e/pin-project-lite |
| portable-atomic | 1.15.0 | Apache-2.0 OR MIT | https://github.com/taiki-e/portable-atomic |
| portable-atomic-util | 0.2.8 | Apache-2.0 OR MIT | https://github.com/taiki-e/portable-atomic-util |
| private-gemm-x86 | 0.1.22 | MIT | https://github.com/sarah-quinones/gemm-x64-v2/ |
| proc-macro2 | 1.0.107 | MIT OR Apache-2.0 | https://github.com/dtolnay/proc-macro2 |
| pulp | 0.22.3 | MIT | https://github.com/sarah-quinones/pulp/ |
| pulp-wasm-simd-flag | 0.1.1 | MIT | https://github.com/sarah-quinones/pulp/ |
| pyo3 | 0.30.1 | MIT OR Apache-2.0 | https://github.com/pyo3/pyo3 |
| pyo3-build-config | 0.30.1 | MIT OR Apache-2.0 | https://github.com/pyo3/pyo3 |
| pyo3-ffi | 0.30.1 | MIT OR Apache-2.0 | https://github.com/pyo3/pyo3 |
| pyo3-macros | 0.30.1 | MIT OR Apache-2.0 | https://github.com/pyo3/pyo3 |
| pyo3-macros-backend | 0.30.1 | MIT OR Apache-2.0 | https://github.com/pyo3/pyo3 |
| qd | 0.8.0 | MIT | https://github.com/sarah-quinones/qd/ |
| quote | 1.0.47 | MIT OR Apache-2.0 | https://github.com/dtolnay/quote |
| raw-cpuid | 11.6.0 | MIT | https://github.com/gz/rust-cpuid |
| rawpointer | 0.2.1 | MIT/Apache-2.0 | https://github.com/bluss/rawpointer/ |
| rayon | 1.12.0 | MIT OR Apache-2.0 | https://github.com/rayon-rs/rayon |
| rayon-core | 1.13.0 | MIT OR Apache-2.0 | https://github.com/rayon-rs/rayon |
| reborrow | 0.5.5 | MIT | https://github.com/sarah-ek/reborrow/ |
| regex-automata | 0.4.19 | MIT OR Apache-2.0 | https://github.com/rust-lang/regex |
| regex-syntax | 0.8.12 | MIT OR Apache-2.0 | https://github.com/rust-lang/regex |
| rustc-hash | 2.1.3 | Apache-2.0 OR MIT | https://github.com/rust-lang/rustc-hash |
| same-file | 1.0.6 | Unlicense/MIT | https://github.com/BurntSushi/same-file |
| scoped-tls | 1.0.1 | MIT/Apache-2.0 | https://github.com/alexcrichton/scoped-tls |
| seq-macro | 0.3.6 | MIT OR Apache-2.0 | https://github.com/dtolnay/seq-macro |
| sharded-slab | 0.1.7 | MIT | https://github.com/hawkw/sharded-slab |
| smallvec | 1.16.6 | MIT OR Apache-2.0 | https://github.com/smallvec/smallvec |
| spindle | 0.2.6 | MIT | https://github.com/sarah-quinones/spindle |
| syn | 1.0.109 | MIT OR Apache-2.0 | https://github.com/dtolnay/syn |
| syn | 2.0.119 | MIT OR Apache-2.0 | https://github.com/dtolnay/syn |
| syn | 3.0.9 | MIT OR Apache-2.0 | https://github.com/dtolnay/syn |
| sysctl | 0.6.0 | MIT | https://github.com/johalun/sysctl-rs |
| target-lexicon | 0.13.5 | Apache-2.0 WITH LLVM-exception | https://github.com/bytecodealliance/target-lexicon |
| thiserror | 1.0.69 | MIT OR Apache-2.0 | https://github.com/dtolnay/thiserror |
| thiserror-impl | 1.0.69 | MIT OR Apache-2.0 | https://github.com/dtolnay/thiserror |
| thread_local | 1.1.10 | MIT OR Apache-2.0 | https://github.com/Amanieu/thread_local-rs |
| tracing | 0.1.44 | MIT | https://github.com/tokio-rs/tracing |
| tracing-core | 0.1.36 | MIT | https://github.com/tokio-rs/tracing |
| tracing-log | 0.2.0 | MIT | https://github.com/tokio-rs/tracing |
| tracing-subscriber | 0.3.23 | MIT | https://github.com/tokio-rs/tracing |
| unicode-ident | 1.0.27 | (MIT OR Apache-2.0) AND Unicode-3.0 | https://github.com/dtolnay/unicode-ident |
| valuable | 0.1.1 | MIT | https://github.com/tokio-rs/valuable |
| version_check | 0.9.5 | MIT/Apache-2.0 | https://github.com/SergioBenitez/version_check |
| walkdir | 2.5.1 | Unlicense/MIT | https://github.com/BurntSushi/walkdir |
| winapi-util | 0.1.11 | Unlicense OR MIT | https://github.com/BurntSushi/winapi-util |
| windows-core | 0.100.0 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows-implement | 0.100.0 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows-interface | 0.100.0 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows-link | 0.100.0 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows-link | 0.2.1 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows-result | 0.100.0 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows-strings | 0.100.0 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows-sys | 0.42.0 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows-sys | 0.61.2 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows_aarch64_gnullvm | 0.42.2 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows_aarch64_msvc | 0.42.2 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows_i686_gnu | 0.42.2 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows_i686_msvc | 0.42.2 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows_x86_64_gnu | 0.42.2 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows_x86_64_gnullvm | 0.42.2 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| windows_x86_64_msvc | 0.42.2 | MIT OR Apache-2.0 | https://github.com/microsoft/windows-rs |
| zerocopy | 0.8.66 | BSD-2-Clause OR Apache-2.0 OR MIT | https://github.com/google/zerocopy |
| zerocopy-derive | 0.8.66 | BSD-2-Clause OR Apache-2.0 OR MIT | https://github.com/google/zerocopy |
