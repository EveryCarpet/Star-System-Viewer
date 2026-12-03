"""Only runtime time tables, not Skyfield's test kernels or test catalogs."""
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("skyfield", includes=[
    "data/iers.npz", "data/delta_t.npz", "data/historic_deltat.npy",
    "data/morrison_stephenson_deltat.npy", "data/nutation.npz",
])
