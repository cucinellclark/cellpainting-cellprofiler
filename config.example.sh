# Copy to config.sh (git-ignored) and edit for your cluster account.
#   cp config.example.sh config.sh

# Script that makes `conda activate` work in a batch job.
CONDA_SH="$HOME/miniforge3/etc/profile.d/conda.sh"
# Env created from environment.yml.
CONDA_ENV="cellprofiler"
# Extra sbatch options for every job, e.g. "--account=myproj --partition=compute". Leave empty if not needed.
SBATCH_EXTRA=""
