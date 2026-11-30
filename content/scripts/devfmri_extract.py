#!/usr/bin/env python3
"""Extract the teaching files data/devfmri_*.csv from the nilearn copy of the development fMRI dataset.

Source: OpenNeuro ds000228 (Richardson et al. 2018, CC0), preprocessed with fMRIPrep 1.3.0.post2 and downsampled
to 4 mm by the nilearn team ("MAIN Nilearn tutorial data", https://osf.io/5hju4/, CC BY 4.0), as returned by
nilearn.datasets.fetch_development_fmri(n_subjects=40) with reduce_confounds=False; atlas: Schaefer 2018,
100 parcels, 7 networks, 2 mm (CBIG, MIT licence), from nilearn.datasets.fetch_atlas_schaefer_2018.

    python -I devfmri_extract.py NILEARN_DATA_DIR [OUT_DIR]

NILEARN_DATA_DIR must contain development_fmri/development_fmri/ and schaefer_2018/ as nilearn downloads them.
OUT_DIR defaults to ../data next to this script. Needs numpy, pandas, nibabel and nilearn (tested with 0.13.0).

What is done (and what is not):
- the atlas is resampled to the 4 mm BOLD grid with nearest-neighbour interpolation;
- per subject, voxels whose signal is constant over time (outside the brain mask) are left out, and the remaining
  voxels of each parcel are averaged;
- each parcel signal is expressed as percent signal change relative to its own temporal mean, 100 * (x / mean - 1);
- no detrending, filtering, confound regression or scrubbing.
"""
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
import pandas as pd
from nilearn import image

src = Path(sys.argv[1])
out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[1] / "data"
dev = src / "development_fmri" / "development_fmri"
atl = src / "schaefer_2018"

# ---------------------------------------------------------------- participants
pheno = pd.read_csv(dev / "participants.tsv", sep="\t")
bold = sorted(dev.glob("sub-*_task-pixar_space-MNI152NLin2009cAsym_desc-preproc_bold.nii.gz"))
subs = [f.name.split("_")[0] for f in bold]
pheno = pheno.set_index("participant_id").loc[subs].reset_index()
part = pd.DataFrame({
    "participant_id": pheno["participant_id"],
    "age": pheno["Age"].round(2),
    "group": pheno["Child_Adult"],
    "age_group": pheno["AgeGroup"],
    "sex": pheno["Gender"],
    "handedness": pheno["Handedness"],
})

# ---------------------------------------------------------------- atlas on the BOLD grid
labels = pd.read_csv(atl / "Schaefer2018_100Parcels_7Networks_order.txt", sep="\t", header=None)[1].tolist()
atlas_img = nib.load(atl / "Schaefer2018_100Parcels_7Networks_order_FSLMNI152_2mm.nii.gz")
ref = nib.load(bold[0])
lab4 = np.asarray(image.resample_to_img(atlas_img, ref, interpolation="nearest", force_resample=True,
                                        copy_header=True).dataobj).astype(int)
n_roi = len(labels)
assert set(np.unique(lab4)) == set(range(n_roi + 1)), "a parcel was lost in resampling"

# parcel centroids in MNI mm from the 2 mm atlas
lab2 = np.asarray(atlas_img.dataobj).astype(int)
ijk = np.argwhere(lab2 > 0)
xyz = nib.affines.apply_affine(atlas_img.affine, ijk)
cent = np.array([xyz[lab2[tuple(ijk.T)] == k].mean(0) for k in range(1, n_roi + 1)])
short = [s.replace("7Networks_", "") for s in labels]
nodes = pd.DataFrame({
    "roi": range(n_roi), "name": short,
    "hemi": [s.split("_")[0] for s in short],
    "network": [s.split("_")[1] for s in short],
    "x": cent[:, 0].round(1), "y": cent[:, 1].round(1), "z": cent[:, 2].round(1),
    "n_vox_4mm": [int((lab4 == k).sum()) for k in range(1, n_roi + 1)],
})

# ---------------------------------------------------------------- time series and confounds
ts_rows, conf_rows, min_vox = [], [], np.full(n_roi, 10 ** 9)
CONF = ["trans_x", "trans_y", "trans_z", "rot_x", "rot_y", "rot_z", "framewise_displacement",
        "csf", "white_matter", "global_signal"]
for f, s in zip(bold, subs):
    img = nib.load(f)
    assert img.shape[:3] == lab4.shape and np.allclose(img.affine, ref.affine)
    d = img.get_fdata(dtype=np.float32)
    brain = d.std(axis=-1) > 0
    T = d.shape[-1]
    ts = np.empty((T, n_roi))
    for k in range(1, n_roi + 1):
        m = (lab4 == k) & brain
        min_vox[k - 1] = min(min_vox[k - 1], int(m.sum()))
        ts[:, k - 1] = d[m].mean(axis=0)
    psc = 100.0 * (ts / ts.mean(axis=0) - 1.0)
    df = pd.DataFrame(psc, columns=short)
    df.insert(0, "t", np.arange(T))
    df.insert(0, "participant_id", s)
    ts_rows.append(df)
    c = pd.read_csv(str(f).replace("_space-MNI152NLin2009cAsym_desc-preproc_bold.nii.gz",
                                   "_desc-confounds_regressors.tsv"), sep="\t")[CONF]
    assert len(c) == T
    c.insert(0, "t", np.arange(T))
    c.insert(0, "participant_id", s)
    conf_rows.append(c)
    print(s, T, "volumes")

ts_all = pd.concat(ts_rows, ignore_index=True)
conf = pd.concat(conf_rows, ignore_index=True)
nodes["min_vox_in_mask"] = min_vox
for k in ("trans_x", "trans_y", "trans_z", "framewise_displacement"):
    conf[k] = conf[k].round(4)          # mm
for k in ("rot_x", "rot_y", "rot_z"):
    conf[k] = conf[k].round(6)          # radians
for k in ("csf", "white_matter", "global_signal"):
    conf[k] = conf[k].round(2)          # fMRIPrep units (mean intensity in the mask)

out.mkdir(parents=True, exist_ok=True)
ts_all.to_csv(out / "devfmri_schaefer100_ts.csv", index=False, float_format="%.2f")
conf.to_csv(out / "devfmri_confounds.csv", index=False)
part.to_csv(out / "devfmri_participants.csv", index=False)
nodes.to_csv(out / "devfmri_schaefer100_nodes.csv", index=False)
print("subjects", len(subs), "children", (part.group == "child").sum(), "adults", (part.group == "adult").sum())
print("fewest in-mask voxels in any parcel and subject:", int(min_vox.min()))
for p in sorted(out.glob("devfmri_*.csv")):
    print(p.name, p.stat().st_size, "bytes")
