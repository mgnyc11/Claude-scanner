"""
Pivot Point / Base Pattern Detection
======================================

Identifies key chart patterns from O'Neil and Minervini methodologies:

1. Volatility Contraction Pattern (VCP) - Minervini's signature pattern
   - Series of contracting price ranges (tightening volatility)
   - Each contraction is smaller than the previous
   - Volume dries up at the pivot point

2. Cup with Handle - O'Neil's classic pattern
   - U-shaped base (cup) followed by a small pullback (handle)
   - Cup depth typically 12-33%
   - Handle should drift down, not up
   - Handle depth < 50% of cup depth

3. Flat Base - Tight consolidation
   - Price moves sideways in a tight range (< 15% correction)
   - At least 5 weeks in duration
   - Usually forms after a prior advance

4. Double Bottom - W-shaped pattern
   - Two distinct lows at similar price levels
   - Second low should undercut first by a small amount
   - Pivot is at the middle peak of the W

5. High Tight Flag - Rare, powerful pattern
   - Stock advances 100%+ in 4-8 weeks
   - Then consolidates 10-25% over 3-5 weeks
"""

import numpy as np
import logging
from ..models.stock import PivotAnalysis

logger = logging.getLogger(__name__)


def detect_patterns(
    closes: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    volumes: np.ndarray,
) -> PivotAnalysis | None:
    """
    Analyze price data and detect the best chart pattern.

    Args:
        closes: Array of closing prices (most recent last)
        highs: Array of high prices
        lows: Array of low prices
        volumes: Array of volume data

    Returns:
        PivotAnalysis with the strongest detected pattern, or None
    """
    if len(closes) < 60:
        return None

    current_price = float(closes[-1])

    # Try each pattern detector, return the best match
    patterns = []

    vcp = detect_vcp(closes, highs, lows, volumes)
    if vcp:
        patterns.append(vcp)

    cup_handle = detect_cup_with_handle(closes, highs, lows, volumes)
    if cup_handle:
        patterns.append(cup_handle)

    flat = detect_flat_base(closes, highs, lows, volumes)
    if flat:
        patterns.append(flat)

    double_bottom = detect_double_bottom(closes, highs, lows, volumes)
    if double_bottom:
        patterns.append(double_bottom)

    htf = detect_high_tight_flag(closes, highs, lows, volumes)
    if htf:
        patterns.append(htf)

    if not patterns:
        return None

    # Return the pattern with the best (closest to actionable) setup
    best = min(patterns, key=lambda p: abs(p.current_distance_to_pivot_pct))
    return best


def detect_vcp(
    closes: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    volumes: np.ndarray,
) -> PivotAnalysis | None:
    """
    Detect Volatility Contraction Pattern (VCP).

    Look for:
    - A series of price contractions where each is tighter than the last
    - Decreasing volume as the pattern matures
    - The pivot is at the top of the most recent contraction
    """
    current_price = float(closes[-1])

    # Look at last 90 days for VCP formation
    lookback = min(90, len(closes))
    recent_closes = closes[-lookback:]
    recent_highs = highs[-lookback:]
    recent_lows = lows[-lookback:]
    recent_volumes = volumes[-lookback:]

    # Find the highest point in the lookback (start of base)
    peak_idx = int(np.argmax(recent_highs))
    peak_price = float(recent_highs[peak_idx])

    if peak_idx < 10:  # Need some data after the peak
        return None

    # Calculate contractions in windows after the peak
    post_peak_highs = recent_highs[peak_idx:]
    post_peak_lows = recent_lows[peak_idx:]

    if len(post_peak_highs) < 15:
        return None

    # Split post-peak into 3 segments and check for tightening ranges
    seg_len = len(post_peak_highs) // 3
    if seg_len < 5:
        return None

    contractions = []
    for i in range(3):
        start = i * seg_len
        end = start + seg_len
        seg_high = float(np.max(post_peak_highs[start:end]))
        seg_low = float(np.min(post_peak_lows[start:end]))
        if seg_low > 0:
            contraction = ((seg_high - seg_low) / seg_low) * 100
            contractions.append(contraction)

    if len(contractions) < 3:
        return None

    # VCP requires each contraction to be tighter than the previous
    is_contracting = contractions[0] > contractions[1] > contractions[2]
    if not is_contracting:
        return None

    # Check for volume dry-up in the last segment
    vol_first_half = float(np.mean(recent_volumes[: lookback // 2]))
    vol_last_quarter = float(np.mean(recent_volumes[-lookback // 4 :]))
    volume_drying = vol_last_quarter < vol_first_half * 0.7

    # Pivot price is at the top of the most recent contraction
    pivot_price = float(np.max(recent_highs[-seg_len:]))

    # Base depth (from peak to lowest point)
    lowest = float(np.min(recent_lows[peak_idx:]))
    base_depth = ((peak_price - lowest) / peak_price) * 100

    # Distance to pivot
    distance = ((current_price - pivot_price) / pivot_price) * 100

    # Actionable if within buy range (pivot to +5%)
    is_actionable = -2.0 <= distance <= 5.0
    is_extended = distance > 5.0

    base_length = lookback - peak_idx

    return PivotAnalysis(
        ticker="",  # Will be set by caller
        pattern="VCP",
        pivot_price=round(pivot_price, 2),
        current_distance_to_pivot_pct=round(distance, 2),
        base_depth_pct=round(base_depth, 2),
        base_length_days=base_length,
        volatility_contracting=volume_drying and is_contracting,
        is_actionable=is_actionable,
        is_extended=is_extended,
    )


def detect_cup_with_handle(
    closes: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    volumes: np.ndarray,
) -> PivotAnalysis | None:
    """
    Detect Cup with Handle pattern.

    Look for:
    - U-shaped base (cup) with depth 12-33%
    - Right side of cup reaches back near left side high
    - Small pullback (handle) of 5-15% from right side high
    - Handle should be in upper half of the cup
    """
    current_price = float(closes[-1])

    # Look at last 150 days (cups can take 7-65 weeks per O'Neil)
    lookback = min(150, len(closes))
    recent = closes[-lookback:]
    recent_highs = highs[-lookback:]
    recent_lows = lows[-lookback:]

    # Find the left side high (peak in first third)
    first_third = lookback // 3
    left_peak_idx = int(np.argmax(recent_highs[:first_third]))
    left_peak = float(recent_highs[left_peak_idx])

    if left_peak <= 0:
        return None

    # Find the cup bottom (lowest point in the middle)
    mid_start = first_third // 2
    mid_end = lookback - first_third // 2
    cup_section = recent_lows[mid_start:mid_end]
    if len(cup_section) == 0:
        return None

    cup_bottom_rel_idx = int(np.argmin(cup_section))
    cup_bottom_idx = mid_start + cup_bottom_rel_idx
    cup_bottom = float(recent_lows[cup_bottom_idx])

    # Cup depth should be 12-33% (up to 50% in bear markets)
    cup_depth = ((left_peak - cup_bottom) / left_peak) * 100
    if cup_depth < 12 or cup_depth > 50:
        return None

    # Right side should rally back near the left peak
    right_section = recent_highs[cup_bottom_idx:]
    if len(right_section) < 10:
        return None

    right_peak = float(np.max(right_section))
    right_peak_idx = cup_bottom_idx + int(np.argmax(right_section))

    # Right side should reach at least 85% of left peak
    if right_peak < left_peak * 0.85:
        return None

    # Handle detection: pullback after right peak
    if right_peak_idx >= lookback - 3:
        return None  # No room for handle

    handle_section_lows = recent_lows[right_peak_idx:]
    handle_low = float(np.min(handle_section_lows))

    handle_depth = ((right_peak - handle_low) / right_peak) * 100

    # Handle depth should be 5-15% (max ~50% of cup depth)
    if handle_depth < 2 or handle_depth > min(15, cup_depth * 0.5):
        return None

    # Handle should be in upper half of cup
    cup_midpoint = cup_bottom + (left_peak - cup_bottom) / 2
    if handle_low < cup_midpoint:
        return None

    # Pivot is at the high of the handle (or right side peak)
    pivot_price = right_peak
    distance = ((current_price - pivot_price) / pivot_price) * 100

    is_actionable = -2.0 <= distance <= 5.0
    is_extended = distance > 5.0

    return PivotAnalysis(
        ticker="",
        pattern="Cup with Handle",
        pivot_price=round(pivot_price, 2),
        current_distance_to_pivot_pct=round(distance, 2),
        base_depth_pct=round(cup_depth, 2),
        base_length_days=lookback,
        volatility_contracting=handle_depth < 10,
        is_actionable=is_actionable,
        is_extended=is_extended,
    )


def detect_flat_base(
    closes: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    volumes: np.ndarray,
) -> PivotAnalysis | None:
    """
    Detect Flat Base pattern.

    Look for:
    - Sideways consolidation with < 15% correction
    - At least 25 trading days (5 weeks)
    - Prior advance of at least 20%
    """
    current_price = float(closes[-1])
    lookback = min(80, len(closes))
    recent_highs = highs[-lookback:]
    recent_lows = lows[-lookback:]

    # Check if recent range is tight (< 15%)
    range_high = float(np.max(recent_highs[-30:]))  # Last 30 days
    range_low = float(np.min(recent_lows[-30:]))

    if range_low <= 0:
        return None

    range_pct = ((range_high - range_low) / range_high) * 100

    if range_pct > 15 or range_pct < 1:
        return None

    # Check for prior advance (price before base should be lower)
    if len(closes) > lookback + 20:
        pre_base_price = float(closes[-(lookback + 20)])
        prior_advance = ((range_low - pre_base_price) / pre_base_price) * 100
        if prior_advance < 20:
            return None
    else:
        return None  # Not enough data to confirm prior advance

    pivot_price = range_high
    distance = ((current_price - pivot_price) / pivot_price) * 100

    return PivotAnalysis(
        ticker="",
        pattern="Flat Base",
        pivot_price=round(pivot_price, 2),
        current_distance_to_pivot_pct=round(distance, 2),
        base_depth_pct=round(range_pct, 2),
        base_length_days=30,
        volatility_contracting=range_pct < 10,
        is_actionable=-2.0 <= distance <= 5.0,
        is_extended=distance > 5.0,
    )


def detect_double_bottom(
    closes: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    volumes: np.ndarray,
) -> PivotAnalysis | None:
    """
    Detect Double Bottom (W-shape) pattern.

    Look for:
    - Two distinct lows at similar levels
    - Middle peak between the lows
    - Second low can slightly undercut first (shakeout)
    - Pivot at middle peak
    """
    current_price = float(closes[-1])
    lookback = min(120, len(closes))
    recent_lows = lows[-lookback:]
    recent_highs = highs[-lookback:]

    if lookback < 40:
        return None

    # Find two significant lows
    half = lookback // 2

    first_low_idx = int(np.argmin(recent_lows[:half]))
    first_low = float(recent_lows[first_low_idx])

    second_low_idx = half + int(np.argmin(recent_lows[half:]))
    second_low = float(recent_lows[second_low_idx])

    if first_low <= 0 or second_low <= 0:
        return None

    # Lows should be within 5% of each other
    low_diff = abs(first_low - second_low) / first_low * 100
    if low_diff > 5:
        return None

    # Find the middle peak between the two lows
    if second_low_idx <= first_low_idx + 5:
        return None

    middle_section = recent_highs[first_low_idx:second_low_idx]
    middle_peak = float(np.max(middle_section))

    # Base depth from middle peak to average of lows
    avg_low = (first_low + second_low) / 2
    base_depth = ((middle_peak - avg_low) / middle_peak) * 100

    if base_depth < 10 or base_depth > 50:
        return None

    pivot_price = middle_peak
    distance = ((current_price - pivot_price) / pivot_price) * 100

    return PivotAnalysis(
        ticker="",
        pattern="Double Bottom",
        pivot_price=round(pivot_price, 2),
        current_distance_to_pivot_pct=round(distance, 2),
        base_depth_pct=round(base_depth, 2),
        base_length_days=second_low_idx - first_low_idx,
        volatility_contracting=False,
        is_actionable=-2.0 <= distance <= 5.0,
        is_extended=distance > 5.0,
    )


def detect_high_tight_flag(
    closes: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    volumes: np.ndarray,
) -> PivotAnalysis | None:
    """
    Detect High Tight Flag pattern.

    Look for:
    - Stock advanced 100%+ in 4-8 weeks (20-40 trading days)
    - Then consolidates 10-25% over 3-5 weeks (15-25 trading days)
    - Very rare but very powerful pattern
    """
    current_price = float(closes[-1])

    if len(closes) < 65:
        return None

    # Look for the big advance: check 40-day windows in last 65 days
    advance_end = len(closes) - 15  # Leave room for flag
    for offset in range(0, min(25, advance_end - 40)):
        advance_start = advance_end - 40 - offset
        if advance_start < 0:
            break

        start_price = float(closes[advance_start])
        if start_price <= 0:
            continue

        end_price = float(highs[advance_end - offset])
        advance_pct = ((end_price - start_price) / start_price) * 100

        if advance_pct >= 100:
            # Found big advance, now check for tight flag after
            flag_section = closes[advance_end - offset :]
            if len(flag_section) < 10:
                continue

            flag_high = float(np.max(highs[advance_end - offset :]))
            flag_low = float(np.min(lows[advance_end - offset :]))

            flag_depth = ((flag_high - flag_low) / flag_high) * 100

            if 5 <= flag_depth <= 25:
                pivot_price = flag_high
                distance = ((current_price - pivot_price) / pivot_price) * 100

                return PivotAnalysis(
                    ticker="",
                    pattern="High Tight Flag",
                    pivot_price=round(pivot_price, 2),
                    current_distance_to_pivot_pct=round(distance, 2),
                    base_depth_pct=round(flag_depth, 2),
                    base_length_days=len(flag_section),
                    volatility_contracting=flag_depth < 15,
                    is_actionable=-2.0 <= distance <= 5.0,
                    is_extended=distance > 5.0,
                )

    return None
