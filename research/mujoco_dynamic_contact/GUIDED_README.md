# Guided slider: prospective numerical research only

This is a new model, not a repaired result or relaxation of the failed surface-contact gate. A guided one-axis block has load-independent native joint friction loss with a stipulated force capacity. All inherited input values and missingness/uncertainty/threshold panels are unchanged. The two frictionless controls, four joint-friction cases and three time steps are frozen before execution. The independently integrated soft-friction scalar law is derived from the official MuJoCo 3.3.7 constraint formulation: scalar inverse inertia 1/m, R=(1-d)/(dm), reference acceleration -b*v, and a box on friction force. It verifies the documented numerical model, not real dry-friction calibration. No normal-force measurement, physical contact, full apparatus, or ideal Coulomb law claim. Native work balance is a finite-step numerical check; positive instantaneous friction power is recorded, not suppressed. Signed actuator work is not dissipated energy. Model gate failures remain in the output and block admission, not silently rerun with tuned thresholds.

Sources:
https://mujoco.readthedocs.io/en/3.3.7/computation/index.html
https://mujoco.readthedocs.io/en/3.3.7/modeling.html
https://mujoco.readthedocs.io/en/3.3.7/XMLreference.html

Run `python run_guided.py outputs/run1` from this directory after installing the pinned dependencies in the workflow. The previous model is unchanged; no private files or empirical measurements are included.
