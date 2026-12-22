#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLCONFIGDIR="${TMPDIR:-/tmp}/arc-mpl"
mkdir -p logs work images
python -m unittest test_solver
for job in sun0 front0 side0 canopy0 dark0 fin100 fin150 sheet0 sun1 sun3 sun4; do
    echo "Simulating $job"
    python solve.py "${job%?}" "${job#"${job%?}"}" > "logs/$job.log" 2>&1 || { tail "logs/$job.log"; exit 1; }
done
python plots.py
python report.py
