"""Sample-wise double descent in linear regression: show it, explain it, fix it.

Run `python3 experiment.py`. It needs NumPy only and writes metrics.json next to
this file. The width d stays fixed while the sample count n grows. Every method
sees the same draws, so the curves are paired.
"""
import json
import pathlib

import numpy as np

D, NOISE_VAR, SIGNAL, TRIALS, SEED = 100, 0.25, 1.0, 300, 0
NS = [20, 50, 80, 90, 95, 100, 105, 110, 120, 150, 200, 400]
LAMBDAS = np.logspace(-3, 4, 29)


def fit_svd(X, y):
    """Return the thin SVD pieces that every spectral method shares."""
    U, s, Vt = np.linalg.svd(X, full_matrices=False)
    return U, s, Vt, U.T @ y


def min_norm(s, Vt, c):
    """Least squares for n >= d, and the smallest-norm interpolator for n < d."""
    return Vt.T @ (c / s)


def ridge(s, Vt, c, lam):
    """Minimize ||y - Xb||^2 + lam ||b||^2."""
    return Vt.T @ (c * s / (s**2 + lam))


def loocv_lambda(U, s, c, y):
    """Pick lambda by exact leave-one-out error, with no refitting."""
    errors = []
    for lam in LAMBDAS:
        f = s**2 / (s**2 + lam)
        resid = y - U @ (f * c)
        leverage = (U**2) @ f
        errors.append(np.mean((resid / (1 - leverage)) ** 2))
    return LAMBDAS[int(np.argmin(errors))]


def ols_theory(n, d=D, noise=NOISE_VAR, signal=SIGNAL):
    """Exact mean excess risk for x ~ N(0, I). It is infinite for |n - d| <= 1."""
    if n > d + 1:
        return noise * d / (n - d - 1)
    if n < d - 1:
        return signal * (1 - n / d) + noise * n / (d - n - 1)
    return float("inf")


def ridge_theory(n, d=D, noise=NOISE_VAR, signal=SIGNAL):
    """Large-n, large-d excess risk of ridge at the optimal lambda."""
    g = d / n
    lam = noise * g / signal
    a = 1 - g + lam
    m = (-a + np.sqrt(a * a + 4 * g * lam)) / (2 * g * lam)
    return noise * g * m


def linear_experiment(rng):
    names = ["min_norm", "min_norm_no_noise", "truncated_svd", "ridge_small",
             "ridge_optimal", "ridge_loocv", "smallest_sv", "loocv_lambda"]
    out = {k: {n: [] for n in NS} for k in names}
    lam_star = D * NOISE_VAR / SIGNAL
    for _ in range(TRIALS):
        beta = rng.normal(size=D)
        beta *= np.sqrt(SIGNAL) / np.linalg.norm(beta)
        X_all = rng.normal(size=(max(NS), D))
        eps_all = np.sqrt(NOISE_VAR) * rng.normal(size=max(NS))
        for n in NS:
            X, y = X_all[:n], X_all[:n] @ beta + eps_all[:n]
            U, s, Vt, c = fit_svd(X, y)
            keep = s > 0.3 * np.sqrt(D)
            chosen = loocv_lambda(U, s, c, y)
            fits = {
                "min_norm": min_norm(s, Vt, c),
                "min_norm_no_noise": min_norm(s, Vt, U.T @ (X @ beta)),
                "truncated_svd": min_norm(s[keep], Vt[keep], c[keep]),
                "ridge_small": ridge(s, Vt, c, 1.0),
                "ridge_optimal": ridge(s, Vt, c, lam_star),
                "ridge_loocv": ridge(s, Vt, c, chosen),
            }
            for k, b in fits.items():
                # With x ~ N(0, I) the excess test error is exactly ||b - beta||^2.
                out[k][n].append(float(np.sum((b - beta) ** 2)))
            out["smallest_sv"][n].append(float(s[-1]))
            out["loocv_lambda"][n].append(float(chosen))
    return out


def relu_feature_experiment(rng, d_in=20, width=100, trials=100, n_test=1000):
    """A frozen random ReLU layer with a trained linear readout."""
    out = {k: {n: [] for n in NS} for k in ["min_norm", "ridge_loocv"]}
    for _ in range(trials):
        W = rng.normal(size=(d_in, width)) / np.sqrt(d_in)
        w = rng.normal(size=d_in)
        w /= np.linalg.norm(w)
        Z = rng.normal(size=(max(NS), d_in))
        eps = np.sqrt(NOISE_VAR) * rng.normal(size=max(NS))
        Zt = rng.normal(size=(n_test, d_in))
        F, Ft = np.maximum(Z @ W, 0), np.maximum(Zt @ W, 0)
        for n in NS:
            y = Z[:n] @ w + eps[:n]
            U, s, Vt, c = fit_svd(F[:n], y)
            for k, b in {"min_norm": min_norm(s, Vt, c),
                         "ridge_loocv": ridge(s, Vt, c, loocv_lambda(U, s, c, y))}.items():
                out[k][n].append(float(np.mean((Ft @ b - Zt @ w) ** 2)))
    return out


def spectrum_experiment(rng, d=400, trials=20):
    """Compare the nonzero eigenvalues of X'X/n with the random matrix limit for g = d/n."""
    out = {}
    for n in (800, 500, 320, 200):
        g = d / n
        eig = []
        for _ in range(trials):
            s = np.linalg.svd(rng.normal(size=(n, d)), compute_uv=False)
            eig.append(s**2 / n)
        eig = np.array(eig)
        out[str(n)] = {
            "ratio": g,
            "smallest": float(eig.min(axis=1).mean()),
            "largest": float(eig.max(axis=1).mean()),
            "edge_low": float((1 - np.sqrt(g)) ** 2),
            "edge_high": float((1 + np.sqrt(g)) ** 2),
            # Least squares has mean variance noise * (sum of 1/eig) / n.
            "sum_inverse_over_n": float((1 / eig).sum(axis=1).mean() / n),
            "limit_sum_inverse_over_n": g / (1 - g) if g < 1 else 1 / (g - 1),
        }
    return out


def small_lambda_check(res, limit=1.0):
    """How often leave-one-out picks lambda <= limit, and the mean risk of the other trials."""
    out = {}
    for n in NS:
        small = np.array(res["loocv_lambda"][n]) <= limit
        risk = np.array(res["ridge_loocv"][n])
        out[n] = {"share_small": float(small.mean()), "mean_risk_all": float(risk.mean()),
                  "mean_risk_others": float(risk[~small].mean())}
    return out


def summarize(res):
    return {k: {n: {"median": float(np.median(v)), "mean": float(np.mean(v))}
                for n, v in per_n.items()} for k, per_n in res.items()}


def main():
    rng = np.random.default_rng(SEED)
    raw = linear_experiment(rng)
    linear, small = summarize(raw), small_lambda_check(raw)
    relu = summarize(relu_feature_experiment(rng))
    spectrum = spectrum_experiment(rng)
    theory = {n: {"min_norm": ols_theory(n), "ridge": float(ridge_theory(n))} for n in NS}
    for title, res in [("linear", linear), ("relu features", relu)]:
        for stat in ("median", "mean"):
            print(f"\n{title}, {stat} excess risk\n" + "n".rjust(18), *(f"{n:>7}" for n in NS))
            for k, v in res.items():
                print(k.rjust(18), *(f"{v[n][stat]:7.3f}" for n in NS))
    print("\ntheory")
    for k in ("min_norm", "ridge"):
        print(k.rjust(18), *(f"{theory[n][k]:7.3f}" for n in NS))
    print("\ntrials where leave-one-out picks lambda <= 1")
    for key in ("share_small", "mean_risk_all", "mean_risk_others"):
        print(key.rjust(18), *(f"{small[n][key]:7.3f}" for n in NS))
    print("\nspectrum of X'X/n with d = 400")
    for n, row in spectrum.items():
        print(f"n={n:>4}", *(f"{k}={v:.3f}" for k, v in row.items()))
    config = dict(d=D, noise_var=NOISE_VAR, signal=SIGNAL, trials=TRIALS, seed=SEED)
    text = json.dumps(dict(config=config, linear=linear, relu=relu, theory=theory,
                           spectrum=spectrum, loocv_small_lambda=small), indent=1)
    pathlib.Path(__file__).with_name("metrics.json").write_text(text.replace("Infinity", '"inf"'))


if __name__ == "__main__":
    main()
