#!/bin/bash
# Process obslog -> download release -> verify.
# Edit the settings below, then run:  ./run.sh
set -e
cd "$(dirname "$0")"

# ---- settings ----
RUN=june2026                    # obslog run name (obslog/config_$RUN.json)
PROGRAM=S26A-OT02
RELEASE=run29_December2026
OUT_DIR=/lustre/work/jingjing.shi/PFS_SSP
N_COADD=37                       # number of pfsCoadd files (different every run)
COADD_PATTERN='pfsCoadd_PFS_brn_{run_short}_{field}_{i}_{release}.fits'

CSV=../../obslog/processed/date_visit_id_$RUN.csv

# 1. make the visit list
python3 ../../obslog/process_obslog.py --config ../../obslog/config_$RUN.json

# 2. download everything except lam1d (pfsCoadd already done, so skipped)
./dw_release.sh --out-dir $OUT_DIR --program $PROGRAM --release $RELEASE \
    --csv $CSV --products all --object-group-map

# pfsCoadd only - use this instead of the line above
#./dw_release.sh --out-dir $OUT_DIR --program $PROGRAM --release $RELEASE \
#    --products none --no-object-group-map \
#    --coadd-count $N_COADD --coadd-pattern "$COADD_PATTERN"

# 2b. butler registry (re-downloaded every time, so it is always up to date)
for f in butler.yaml gen3.sqlite3; do
    path=hscpfs.mtk.nao.ac.jp/fileaccess/pfs/programs/$PROGRAM/2d/$f
    mkdir -p $OUT_DIR/$(dirname $path)
    wget --config ~/.pfs-scienceplatform.wgetrc -O $OUT_DIR/$path https://$path
done

# 3. verify
python3 verify_dw.py --csv $CSV --run $RELEASE \
    --base-dir $OUT_DIR/hscpfs.mtk.nao.ac.jp/fileaccess/pfs/programs/$PROGRAM/2d \
    > verify_dw_log/verify_dw_$RELEASE.log
tail -n 2 verify_dw_log/verify_dw_$RELEASE.log
