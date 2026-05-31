# Method Summary

Factorized Diffusion Policy represents the action distribution as a product of
multiple diffusion component distributions. A lightweight observation-conditioned
router predicts continuous weights for all components. At each diffusion step,
every component predicts noise for the same noisy action trajectory, and the
final score is the weighted sum of component predictions.

Training samples a demonstration pair, diffusion timestep, and Gaussian noise.
The action is noised according to a DDPM schedule. The model minimizes MSE
between the true noise and the router-weighted sum of component denoisers.

Inference starts from Gaussian action noise and iteratively denoises with the
same weighted score aggregation. The reproduction also implements the paper's
adaptation strategy: add a new component initialized from an existing component,
freeze old components, and train the new component plus router on new-task data.
