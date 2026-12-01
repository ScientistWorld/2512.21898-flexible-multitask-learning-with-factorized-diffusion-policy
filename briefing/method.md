# Method Summary

Factorized Diffusion Policy represents the action distribution as a product of
multiple diffusion component distributions. A lightweight observation-conditioned
router predicts continuous weights for all components. At each diffusion step,
every component predicts noise for the same noisy action trajectory, and the
final score is the weighted sum of component predictions.

Training samples a demonstration pair, diffusion timestep, and Gaussian noise.
The action is noised according to a DDPM schedule (100 steps, cosine schedule).
The model minimizes MSE between the true noise and the router-weighted sum of
component denoisers (Algorithm 1). Inference starts from Gaussian action noise
and iteratively denoises with the same weighted score aggregation (Algorithm 2).

Reproduction scale: four 1-D temporal U-Net components (down dims 16/32, about
103k parameters each) with a shared MLP observation encoder and an MLP router;
40k AdamW steps with EMA. The monolithic Diffusion Policy baseline is one U-Net
of the same design.

Adaptation ("+ New Module", Section III-C): a new component is added, upcycled
(weights copied) from the component the router uses most on the new tasks.
Every previously trained part (components, router, observation encoder) stays
frozen; only the new component and its new router are trained (30k AdamW steps
on the new-task demonstrations plus the 5-per-task replay buffer). The new
component carries its own copy of the observation encoder, and its new router
g(o) gives it weight g and scales the existing weights by 1 - g, so the result
is still a convex score composition over all components. g starts at
sigmoid(+4) = 0.98 everywhere. After adaptation the pretrained router is cached
for the pretraining tasks (the paper's "caching the minimal router checkpoints",
Section V-F): their inputs keep the original composition (g = 0), so only
adaptation-task inputs use the new component. The initial gate value and the
number of adaptation steps were chosen on the public validation split (mean
new-task success over three seeds, among logit -4 / 10k, +4 / 10k and +4 / 30k
steps); the DP baseline's full fine-tune was chosen the same way (10k vs 30k).
