# Multi-Objective Design Optimization Framework (ISO 19206-2 PT)

Before physical fabrication, the Pedestrian Target (PT) dummy is formulated as a **Multi-Objective Optimization (MOO)** problem balancing three competing goals:

1. **Minimize Vehicle Impact Damage ($J_1$):**
   $$F_{\text{peak}}(\mathbf{x}) \approx v_{\text{imp}} \sqrt{k_{\text{eff}}(\mathbf{x}) \cdot m_{\text{eff}}(\mathbf{x})}$$
   $$J_1(\mathbf{x}) = \alpha_1 \frac{F_{\text{peak}}(\mathbf{x})}{F_{\text{ref}}} + \alpha_2 \frac{\sum_i m_{h,i}\max(0, z_i - z_{\text{bumper}})v_{\text{imp}}^2}{E_{\text{ref}}}$$
   *Key design insight:* Moving actuators, drivers, and battery onto the low-profile **Target Carrier** ($z_i \approx 0$) eliminates hard-mass windshield impact risk.

2. **Minimize Assembly & Repair Time ($J_2$ — DFA Boothroyd-Dewhurst):**
   $$J_2(\mathbf{x}) = \sum_{i=1}^{N_p}(t_{\text{handle},i} + t_{\text{insert},i}) + \gamma_1 N_{\text{tools}}(\mathbf{x}) + \gamma_2 N_{\text{unique}}(\mathbf{x})$$
   *Target:* Tool-less breakaway joints (magnets / Velcro) and symmetric modular limbs.

3. **Minimize Lifecycle Testing Cost ($J_3$):**
   $$J_3(\mathbf{x}) = C_{\text{mat}}(\mathbf{x}) + C_{\text{act}}(\mathbf{x}) + C_{\text{mfg}}(\mathbf{x}) + N_{\text{hits}} \sum_k p_{\text{fail},k}(\mathbf{x}) C_{\text{part},k}$$

## Mandatory Constraints
- **ISO 19206-2 Clause 5:** $1.75\,\text{m} \le H(\mathbf{x}) \le 1.85\,\text{m}$
- **ISO 19206-2 Annex D:** Joint angle tracking error $\text{RMSE}_\theta(\mathbf{x}) \le 5^\circ$
- **Structural & Actuation:** Tip deflection $\delta_{\text{tip}} \le \delta_{\max}$ and $T_{\text{motor}} \ge 1.5\,T_{\text{req}}$
- **Computer Vision Detectability (Colab):** $\overline{\text{Conf}}_{\text{YOLO}} \ge 0.70$

## Two-Stage Solution Strategy
- **Stage 1 (Concept Selection):** Discrete comparison of mechanisms (4-bar, belt/cable with carrier motor, joint servos) via **TOPSIS / AHP**.
- **Stage 2 (Parametric Sizing):** Continuous/discrete sizing (foam density/thickness, tubing diameter, link lengths) via **NSGA-II** to extract the **Pareto Front** and select the **Knee Point**.
