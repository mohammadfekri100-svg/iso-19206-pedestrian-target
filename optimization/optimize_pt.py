#!/usr/bin/env python3
"""
Simplicity-first NSGA-II optimizer for ISO 19206-2 PT + Low-Profile Target Carrier.
- Priority #1: Design Simplicity (J2 weight 0.50), Safety (J1 weight 0.30), Cost (J3 weight 0.20)
- Includes physical guardrails: magnet holding strength & foam durability minimum density
- Logs EVERY generation into data/experiments.db (SQLite) + CSV exports
- Computes exact CAD mass/CoM properties for the selected optimum per mechanism
"""

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

from cad_gen.build_pt_cad import build_parts_dict, compute_mass_properties
from data.db_manager import export_all_csvs, init_db, log_evaluations_bulk, log_run
from pt_core.specs import JOINT_TYPES, OBJ_WEIGHTS, compute_linkage_rmse_deg

ROOT = Path(__file__).resolve().parent.parent
OPT_DIR = ROOT / "optimization"
OPT_DIR.mkdir(parents=True, exist_ok=True)

# Design vector: [foam_rho (kg/m^3), foam_t (mm), tube_d (mm), joint_code (0..2.999), carrier_h (mm), stage_raw (0..1.999)]
LB = np.array([22.0, 25.0, 16.0, 0.0,   55.0, 0.0])
UB = np.array([75.0, 70.0, 38.0, 2.999, 90.0, 1.999])


def evaluate_candidate(x, mech_id: str, cv_feedback: dict | None = None):
    rho_f, t_mm, d_mm, j_raw, carrier_h_mm, stage_raw = x
    j_code = int(min(2, max(0, math.floor(j_raw))))
    j_info = JOINT_TYPES[j_code]
    stages = 1 if (mech_id != "mechA" or stage_raw < 0.8) else 2

    t_f = t_mm / 1000.0
    d_s = d_mm / 1000.0
    v_imp = 40.0 / 3.6
    z_bumper = 0.55
    area_c = 0.12
    n_hits = 25

    # Fast analytical mass estimate aligned with build_pt_cad dimensions
    foam_vol = 0.056 * (0.85 + 0.15 * (t_mm / 45.0)) ** 2
    m_foam = foam_vol * rho_f
    wall = 0.0022
    d_in = max(0.004, d_s - 2 * wall)
    area_tube = math.pi * (d_s**2 - d_in**2) / 4.0
    m_skel = 3.1 * area_tube * 1550.0
    I_tube = math.pi * (d_s**4 - d_in**4) / 64.0
    E_tube = 12e9

    _, knee_rmse = compute_linkage_rmse_deg(mech_id, linkage_stages=stages)

    if mech_id == "mechA":
        n_parts = 44 if stages == 1 else 62
        n_unique = 16 if stages == 1 else 21
        hard_above = 0.25 if stages == 1 else 0.42
        m_upper_mech = 0.65 if stages == 1 else 1.05
        c_act_eur = 410.0 if stages == 1 else 540.0
        p_fail = 0.03
    elif mech_id == "mechB":
        n_parts = 56
        n_unique = 22
        hard_above = 0.48
        m_upper_mech = 1.00
        c_act_eur = 610.0
        p_fail = 0.04
    else:  # mechC
        n_parts = 42
        n_unique = 14
        hard_above = 2.85  # hip + knee servos + upper pack
        m_upper_mech = 2.95
        c_act_eur = 840.0
        p_fail = 0.08

    m_dummy = m_foam + m_skel + m_upper_mech

    # J1: Vehicle Impact Damage Index
    sigma_plateau = 1500.0 * (rho_f ** 1.3)
    k_eff = (8.0 * sigma_plateau * area_c) / t_f
    f_peak = v_imp * math.sqrt(k_eff * m_dummy)
    e_kin = 0.5 * m_dummy * (v_imp ** 2)
    e_absorb = sigma_plateau * area_c * (0.70 * t_f)
    bottoming_pen = max(0.0, (e_kin - e_absorb) / max(e_kin, 1.0))
    e_hard = hard_above * (0.92 - z_bumper) * (v_imp ** 2)
    J1 = 0.42 * (f_peak / 32000.0) + 0.58 * (e_hard / 130.0) + 0.60 * bottoming_pen

    # J2: Boothroyd-Dewhurst DFA Assembly & Simplicity [s]
    t_handle = 3.0
    J2 = n_parts * (t_handle + j_info["t_insert"]) + 28.0 * j_info["n_tools"] + 5.5 * n_unique

    # J3: Lifecycle Testing Cost [EUR] (placeholder constants!)
    c_foam = 110.0 + 1.8 * rho_f * (t_mm / 45.0)
    c_skel = 75.0 + 4.2 * d_mm
    c_joints = 6.0 * j_info["cost_eur"]
    c_repair_hit = p_fail * j_info["breakaway_mult"] * (0.45 * c_act_eur + 0.5 * c_skel + 0.4 * c_foam)
    J3 = c_foam + c_skel + c_joints + c_act_eur + n_hits * c_repair_hit

    # --- Guardrail Constraints ---
    g_kin = max(0.0, knee_rmse - 5.0)
    delta_tip = ((m_dummy * 2.5) * (0.95 ** 3)) / max(3.0 * E_tube * I_tube, 1e-9)
    g_def = max(0.0, (delta_tip - 0.030) * 100.0)
    # Guardrail 1: Foam durability (prevent unrealistic ultra-soft 20 kg/m^3 crushing after repeated hits)
    foam_durability_margin = rho_f / 28.0
    g_foam = max(0.0, (28.0 - rho_f) / 10.0)
    # Guardrail 2: Joint holding torque margin during gait/acceleration (prevent premature magnet drop)
    req_torque_nm = 1.6 * (m_dummy * 0.22 * 9.81) + (8.0 if mech_id == "mechC" else 2.5)
    magnet_margin = j_info["hold_torque_nm"] / max(req_torque_nm, 1.0)
    g_joint = max(0.0, (1.0 - magnet_margin) * 2.0)
    # Guardrail 3: Foam energy absorption safety margin
    g_bot = max(0.0, (0.90 * e_kin - e_absorb) / max(e_kin, 1.0))
    # Outer-loop CV penalty from Colab
    cv_pen = float(cv_feedback.get(mech_id, 0.0)) if cv_feedback else 0.0

    cv_total = g_kin + g_def + g_foam + g_joint + g_bot + cv_pen

    rec = {
        "mechanism": mech_id,
        "foam_rho_kg_m3": round(float(rho_f), 2),
        "foam_t_mm": round(float(t_mm), 1),
        "tube_d_mm": round(float(d_mm), 1),
        "joint_type": j_info["name"],
        "carrier_h_mm": round(float(carrier_h_mm), 1),
        "linkage_stages": int(stages),
        "part_count": int(n_parts),
        "unique_parts": int(n_unique),
        "mass_kg": round(float(m_dummy), 3),
        "hard_mass_above_bumper_kg": round(float(hard_above), 3),
        "rmse_theta_deg": round(float(knee_rmse), 2),
        "tip_deflection_mm": round(float(delta_tip * 1000.0), 2),
        "magnet_margin": round(float(magnet_margin), 3),
        "foam_durability_margin": round(float(foam_durability_margin), 3),
        "J1_impact": round(float(J1), 4),
        "J2_dfa_sec": round(float(J2), 1),
        "J3_cost_eur": round(float(J3), 1),
        "cv_penalty": round(float(cv_pen), 4),
        "constraint_violation": round(float(cv_total), 4),
        "feasible": int(cv_total <= 1e-9),
    }
    return np.array([J1, J2, J3]), cv_total, rec


def dominates(fa, cva, fb, cvb):
    if cva == 0 and cvb > 0:
        return True
    if cva > 0 and cvb == 0:
        return False
    if cva > 0 and cvb > 0:
        return cva < cvb
    return bool(np.all(fa <= fb) and np.any(fa < fb))


def nondom_sort(F, CV):
    n = len(F)
    S = [[] for _ in range(n)]
    nd = np.zeros(n, dtype=int)
    fronts = [[]]
    for p in range(n):
        for q in range(n):
            if p == q:
                continue
            if dominates(F[p], CV[p], F[q], CV[q]):
                S[p].append(q)
            elif dominates(F[q], CV[q], F[p], CV[p]):
                nd[p] += 1
        if nd[p] == 0:
            fronts[0].append(p)
    i = 0
    while fronts[i]:
        nxt = []
        for p in fronts[i]:
            for q in S[p]:
                nd[q] -= 1
                if nd[q] == 0:
                    nxt.append(q)
        i += 1
        fronts.append(nxt)
    return fronts[:-1]


def crowding(F, fr):
    m = len(fr)
    d = np.zeros(m)
    if m <= 2:
        d[:] = np.inf
        return d
    for j in range(F.shape[1]):
        order = np.argsort([F[i, j] for i in fr])
        d[order[0]] = d[order[-1]] = np.inf
        span = F[fr[order[-1]], j] - F[fr[order[0]], j]
        if span < 1e-12:
            continue
        for k in range(1, m - 1):
            d[order[k]] += (F[fr[order[k + 1]], j] - F[fr[order[k - 1]], j]) / span
    return d


def run_opt(iteration: int, pop_size: int = 48, n_gen: int = 40):
    fb_path = OPT_DIR / "cv_feedback.json"
    cv_feedback = json.loads(fb_path.read_text()) if fb_path.exists() else {}

    conn = init_db()
    mechs = ["mechA", "mechB", "mechC"]
    total_steps = len(mechs) * n_gen
    step = 0
    t0 = time.monotonic()
    all_eval_rows = []
    run_id = f"OPT_iter{iteration:02d}"
    log_run(conn, run_id, iteration, "OPT", "all", "Simplicity-first NSGA-II with magnet/foam guardrails")

    for m_idx, mech in enumerate(mechs):
        rng = np.random.default_rng(1000 * iteration + 42 + m_idx)
        pop = rng.uniform(LB, UB, size=(pop_size, len(LB)))

        def eval_p(P):
            F = np.zeros((len(P), 3))
            CV = np.zeros(len(P))
            recs = []
            for i, ind in enumerate(P):
                f, cv, r = evaluate_candidate(ind, mech, cv_feedback)
                F[i], CV[i] = f, cv
                recs.append(r)
            return F, CV, recs

        F, CV, recs = eval_p(pop)

        for gen in range(1, n_gen + 1):
            fronts = nondom_sort(F, CV)
            rank = np.zeros(pop_size, dtype=int)
            cd_all = np.zeros(pop_size)
            for rk, fr in enumerate(fronts):
                cd = crowding(F, fr)
                for ii, idx_p in enumerate(fr):
                    rank[idx_p] = rk
                    cd_all[idx_p] = cd[ii]

            def pick():
                a, b = rng.integers(0, pop_size, size=2)
                if rank[a] != rank[b]:
                    return a if rank[a] < rank[b] else b
                return a if cd_all[a] > cd_all[b] else b

            off = []
            while len(off) < pop_size:
                p1, p2 = pop[pick()], pop[pick()]
                a = rng.uniform(-0.1, 1.1, size=len(LB))
                for c in (np.clip(a * p1 + (1 - a) * p2, LB, UB), np.clip((1 - a) * p1 + a * p2, LB, UB)):
                    mask = rng.random(len(LB)) < 0.25
                    c[mask] += rng.normal(0, 0.08, size=mask.sum()) * (UB[mask] - LB[mask])
                    off.append(np.clip(c, LB, UB))
            off = np.array(off[:pop_size])
            F_o, CV_o, _ = eval_p(off)

            cP = np.vstack([pop, off])
            cF = np.vstack([F, F_o])
            cCV = np.concatenate([CV, CV_o])
            c_fronts = nondom_sort(cF, cCV)
            new_idx = []
            for fr in c_fronts:
                if len(new_idx) + len(fr) <= pop_size:
                    new_idx.extend(fr)
                else:
                    cd = crowding(cF, fr)
                    new_idx.extend([fr[i] for i in np.argsort(-cd)[: pop_size - len(new_idx)]])
                    break
            pop, F, CV = cP[new_idx], cF[new_idx], cCV[new_idx]
            F, CV, recs = eval_p(pop)
            final_fronts = nondom_sort(F, CV)
            rk_map = {}
            for rk, fr in enumerate(final_fronts):
                for idx_p in fr:
                    rk_map[idx_p] = rk

            # Log every evaluation of every 5th generation + final generation to keep DB snappy yet rich
            if gen == 1 or gen % 5 == 0 or gen == n_gen:
                for i, r in enumerate(recs):
                    row = dict(r)
                    row["run_id"] = run_id
                    row["iteration"] = iteration
                    row["generation"] = gen
                    row["pareto_rank"] = int(rk_map.get(i, 99))
                    row["is_selected"] = 0
                    all_eval_rows.append(row)

            step += 1
            pct = 100.0 * step / total_steps
            filled = int(28 * step // total_steps)
            bar = "#" * filled + "-" * (28 - filled)
            elapsed = time.monotonic() - t0
            eta = (elapsed / step) * (total_steps - step)
            sys.stdout.write(f"\r[OPT] [{bar}] {pct:5.1f}% ({step}/{total_steps}) | {mech} g{gen:02d} | {elapsed:4.1f}s | ETA {eta:4.1f}s")
            sys.stdout.flush()

    sys.stdout.write("\n")

    # Normalize J1, J2, J3 across final generation of all 3 mechanisms & rank simplicity-first
    final_rows = [r for r in all_eval_rows if r["generation"] == n_gen]
    j1s = np.array([r["J1_impact"] for r in final_rows])
    j2s = np.array([r["J2_dfa_sec"] for r in final_rows])
    j3s = np.array([r["J3_cost_eur"] for r in final_rows])

    def norm_arr(arr):
        lo, hi = float(arr.min()), float(arr.max())
        return (arr - lo) / max(hi - lo, 1e-9)

    n1, n2, n3 = norm_arr(j1s), norm_arr(j2s), norm_arr(j3s)
    j1_lo, j1_hi = float(j1s.min()), float(j1s.max())
    j2_lo, j2_hi = float(j2s.min()), float(j2s.max())
    j3_lo, j3_hi = float(j3s.min()), float(j3s.max())

    for r in all_eval_rows:
        r["J1_norm"] = round(float((r["J1_impact"] - j1_lo) / max(j1_hi - j1_lo, 1e-9)), 4)
        r["J2_norm"] = round(float((r["J2_dfa_sec"] - j2_lo) / max(j2_hi - j2_lo, 1e-9)), 4)
        r["J3_norm"] = round(float((r["J3_cost_eur"] - j3_lo) / max(j3_hi - j3_lo, 1e-9)), 4)
        r["weighted_score"] = round(
            OBJ_WEIGHTS["J1_impact"] * r["J1_norm"]
            + OBJ_WEIGHTS["J2_simplicity"] * r["J2_norm"]
            + OBJ_WEIGHTS["J3_cost"] * r["J3_norm"],
            4,
        )

    selected = {}
    for mech in mechs:
        cand = [r for r in final_rows if r["mechanism"] == mech and r["feasible"] == 1]
        if not cand:
            cand = [r for r in final_rows if r["mechanism"] == mech]
            cand.sort(key=lambda r: (r["constraint_violation"], r["weighted_score"]))
        else:
            cand.sort(key=lambda r: r["weighted_score"])
        best = dict(cand[0])
        # Ground selected mass/CoM directly with build123d solid model!
        parts, _ = build_parts_dict(best)
        cad_mp = compute_mass_properties(parts)
        best["cad_total_mass_kg"] = cad_mp["total_mass_kg"]
        best["cad_hard_above_bumper_kg"] = cad_mp["hard_mass_above_bumper_kg"]
        best["cad_com_m"] = cad_mp["center_of_mass_m"]
        best["height_datum"] = "road"
        selected[mech] = best
        # Mark matching final row selected
        for r in all_eval_rows:
            if r["generation"] == n_gen and r["mechanism"] == mech and r["foam_rho_kg_m3"] == best["foam_rho_kg_m3"] and r["foam_t_mm"] == best["foam_t_mm"]:
                r["is_selected"] = 1
                break

    log_evaluations_bulk(conn, all_eval_rows)
    counts = export_all_csvs(conn)
    conn.close()

    out_json = OPT_DIR / f"iteration_{iteration:02d}_selected.json"
    tmp_j = OPT_DIR / f".tmp_iter_{iteration:02d}.json"
    tmp_j.write_text(json.dumps({"iteration": iteration, "weights": OBJ_WEIGHTS, "selected": selected}, indent=2) + "\n")
    os.replace(tmp_j, out_json)

    print(f"\n=== Iteration {iteration} Results (Simplicity-First: J2=0.50, J1=0.30, J3=0.20 | Lower = Better) ===")
    print(f"{'Mechanism':<10} {'J1 imp':>7} {'J2(s)':>7} {'J3(EUR)':>8} {'Score':>7} {'Parts':>6} {'Joint':<16} {'Foam':<14} {'CAD kg':>7} {'Hard>0.55':>9}")
    for m in mechs:
        s = selected[m]
        print(
            f"{m:<10} {s['J1_impact']:>7.3f} {s['J2_dfa_sec']:>7.1f} {s['J3_cost_eur']:>8.0f} "
            f"{s['weighted_score']:>7.3f} {s['part_count']:>6d} {s['joint_type']:<16} "
            f"{s['foam_t_mm']:.0f}mm@{s['foam_rho_kg_m3']:.0f}   {s['cad_total_mass_kg']:>7.2f} {s['cad_hard_above_bumper_kg']:>9.2f}"
        )
    print(f"\nDB updated: {len(all_eval_rows)} logged | Total CSV exports: {counts}")
    print(f"Saved: {out_json}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--iteration", type=int, default=1)
    p.add_argument("--pop", type=int, default=48)
    p.add_argument("--gen", type=int, default=40)
    args = p.parse_args()
    run_opt(args.iteration, pop_size=args.pop, n_gen=args.gen)


if __name__ == "__main__":
    main()
