"""Hàm thống kê dùng chung giữa các notebook phân tích."""

from __future__ import annotations

import numpy as np
from scipy.stats import norm


def bootstrap_binary_prop(
    values,
    *,
    n_boot: int = 1000,
    alpha: float = 0.05,
    seed: int = 42,
    method: str = "binomial",
    random_generator=None,
) -> tuple[float, float, float, int]:
    """
    Bootstrap CI 95% cho tỷ lệ của biến nhị phân.

    Trả về ``(tỷ_lệ_%, ci_low_%, ci_high_%, n)``. ``seed`` được tạo cục bộ để
    chạy lại cùng một cell luôn cho cùng kết quả. ``method="resample"`` giữ
    cách lấy mẫu có hoàn lại trực tiếp; ``method="binomial"`` dùng xấp xỉ
    Binomial(n, p_hat)/n, nhanh hơn nhưng vẫn tương đương khi n lớn. Truyền
    ``random_generator`` để dùng chung một Generator (giữ đúng thứ tự quét của notebook).

    Các ô ``NaN`` được bỏ qua trước khi ước lượng; đầu vào còn lại bắt buộc là
    nhị phân ``{0, 1}``, nếu không hàm raise ``ValueError`` (tránh CI > 100% do
    truyền nhầm tỷ lệ/số đếm liên tục).
    """
    if method not in {"binomial", "resample"}:
        raise ValueError(f"method không hợp lệ: {method!r}")

    vals = np.asarray(values, dtype=float)
    vals = vals[~np.isnan(vals)]  # bỏ ô khuyết trước khi tính tỷ lệ
    n = len(vals)
    if n == 0:
        return np.nan, np.nan, np.nan, 0
    if not np.isin(vals, (0.0, 1.0)).all():
        raise ValueError("bootstrap_binary_prop: values phải là biến nhị phân {0, 1} sau khi lọc NaN")

    p = float(vals.mean())
    point_pct = p * 100.0
    if n == 1 or p <= 0.0 or p >= 1.0:
        draws = np.full(n_boot, p)
    else:
        rng = random_generator if random_generator is not None else np.random.default_rng(seed)
        if method == "resample":
            draws = np.fromiter(
                (vals[rng.integers(0, n, size=n)].mean() for _ in range(n_boot)),
                dtype=float,
                count=n_boot,
            )
        else:  # method == "binomial" (đã kiểm tra ở đầu hàm)
            draws = rng.binomial(n, p, size=n_boot) / n

    lo, hi = np.percentile(draws, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return point_pct, float(lo * 100.0), float(hi * 100.0), n


def haldane_2x2(a, b, c, d) -> tuple[float, float, float, float]:
    """Cộng 0.5 vào mọi ô khi có ít nhất một ô bằng 0 (Haldane–Anscombe)."""
    if min(a, b, c, d) == 0:
        return float(a) + 0.5, float(b) + 0.5, float(c) + 0.5, float(d) + 0.5
    return float(a), float(b), float(c), float(d)


def ror_2x2(a: int, b: int, c: int, d: int, *, alpha: float = 0.05):
    """
    Tính Odds Ratio từ bảng 2x2 kèm Haldane–Anscombe và Woolf log-OR CI.

    Trả về ``(ror, ci_low, ci_high, se_log_ror)``.
    """
    ac, bc, cc, dc = haldane_2x2(a, b, c, d)
    ror = (ac * dc) / (bc * cc)
    se_log_ror = np.sqrt(1.0 / ac + 1.0 / bc + 1.0 / cc + 1.0 / dc)
    z = 1.96 if alpha == 0.05 else float(norm.ppf(1.0 - alpha / 2.0))
    ci_low = np.exp(np.log(ror) - z * se_log_ror)
    ci_high = np.exp(np.log(ror) + z * se_log_ror)
    return float(ror), float(ci_low), float(ci_high), float(se_log_ror)
