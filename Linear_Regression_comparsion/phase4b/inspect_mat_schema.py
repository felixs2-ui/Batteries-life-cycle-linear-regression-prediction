"""Read-only, outcome-blind first look at the official Batch 9 HDF5 structure."""
from pathlib import Path

import h5py


PATH = Path(__file__).parent / "external_data" / "2019-01-24_batchdata_updated_struct_errorcorrect.mat"


def describe(name, item):
    if isinstance(item, h5py.Dataset):
        print(name, "dataset", item.shape, item.dtype)
    else:
        print(name, "group", list(item.keys())[:30])


with h5py.File(PATH, "r") as handle:
    print("Root:", list(handle.keys()))
    batch = handle["batch"]
    print("Batch fields (excluding outcome values):")
    for name, item in batch.items():
        describe(name, item)
    for name in ("summary", "cycles"):
        if name not in batch:
            continue
        reference = batch[name][0, 0]
        print("First", name, "object:")
        for field, item in handle[reference].items():
            describe(field, item)
    print("First cell metadata (no lifetime):")
    for name in ("barcode", "channel_id", "policy", "policy_readable"):
        ref = batch[name][0, 0]
        value = handle[ref][()]
        print(name, value.shape, value.dtype, value.flatten()[:50])
    summary = handle[batch["summary"][0, 0]]
    print("First summary cycle labels:", summary["cycle"][0, :105])
    cycles = handle[batch["cycles"][0, 0]]
    for name in ("I", "V", "t", "Qd", "Qdlin"):
        value = handle[cycles[name][10, 0]][()]
        print("Cycle position 10", name, value.shape, value.dtype, value.flatten()[:5])
    vd = handle[batch["Vdlin"][0, 0]][()].flatten()
    print("Vdlin grid:", len(vd), vd[:3], vd[-3:])
    print("barcode attrs:", dict(handle[batch["barcode"][0, 0]].attrs))
