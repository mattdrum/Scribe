#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! Explicit quantization at renderer and authored numeric boundaries.
//! Raw wire integers use checked conversions. Renderer floats derived from
//! decoded values stay in a bounded domain before any quantization.

macro_rules! signed_quantizer {
    ($name:ident, $dst:ty) => {
        // Intentional truncate-toward-zero after explicit finite integer range
        // clipping. The upper bound is exclusive (a power of two, represented
        // exactly even for i64). Tests pin NaN, signed bounds and fractions.
        #[allow(clippy::cast_possible_truncation)]
        pub(crate) fn $name(v: f64) -> $dst {
            if v.is_nan() { return 0; }
            let lo = <$dst>::MIN as f64;
            if v <= lo { return <$dst>::MIN; }
            if v >= -lo { return <$dst>::MAX; }
            v as $dst
        }
    };
}

macro_rules! unsigned_quantizer {
    ($name:ident, $dst:ty) => {
        // Unsigned renderer dimensions/samples clip negatives and NaN to zero.
        // Values below the exclusive power-of-two upper bound fit after
        // truncation toward zero; tests exercise both clamps and fractions.
        #[allow(clippy::cast_possible_truncation, clippy::cast_sign_loss)]
        pub(crate) fn $name(v: f64) -> $dst {
            if v.is_nan() || v <= 0.0 { return 0; }
            let hi = 2.0_f64.powi(i32::try_from(<$dst>::BITS).expect("integer type width fits i32"));
            if v >= hi { return <$dst>::MAX; }
            v as $dst
        }
    };
}

signed_quantizer!(f64_i64, i64);
signed_quantizer!(f64_i32, i32);
unsigned_quantizer!(f64_u64, u64);
unsigned_quantizer!(f64_u8, u8);
unsigned_quantizer!(f64_usize, usize);

/// SVG viewport metadata is a positive signed 32-bit pixel count. Clip to
/// that range before rounding, including replacing an invalid/NaN size with 1.
pub(crate) fn viewport_pixels(v: f64) -> i32 {
    f64_i32(v.max(1.0).min(f64::from(i32::MAX)).round())
}

/// Schematic render-grid coordinates are signed 64-bit; +2^63 is outside
/// the domain and −2^63 is in it. Reject out-of-domain geometry rather than
/// clipping it to a different position. Test the domain before rounding.
#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn render_grid(v: f64) -> Option<i64> {
    const EXCLUSIVE_HIGH: f64 = 9_223_372_036_854_775_808.0;
    (-EXCLUSIVE_HIGH..EXCLUSIVE_HIGH).contains(&v).then(|| f64_i64(v.round()))
}

#[cfg(test)]
mod tests {
    use super::*;

    macro_rules! signed_cases {
        ($f:ident, $dst:ty) => {{
            assert_eq!($f(f64::NEG_INFINITY), <$dst>::MIN);
            assert_eq!($f(f64::INFINITY), <$dst>::MAX);
            assert_eq!($f(f64::NAN), 0);
            assert_eq!($f(-1.9), -1);
            assert_eq!($f(1.9), 1);
            let hi = -(<$dst>::MIN as f64);
            assert_eq!($f(hi), <$dst>::MAX);
            assert_eq!($f(-hi), <$dst>::MIN);
            // Before the exclusive upper bound, f64 steps are wider only
            // for 64-bit targets; the nearest lower value remains in range.
            let expected = if <$dst>::BITS == 64 {
                <$dst>::MAX - <$dst>::try_from(1023_u16).unwrap_or_default()
            } else { <$dst>::MAX };
            assert_eq!($f(hi.next_down()), expected);
        }};
    }

    macro_rules! unsigned_cases {
        ($f:ident, $dst:ty) => {{
            assert_eq!($f(f64::NEG_INFINITY), 0);
            assert_eq!($f(f64::INFINITY), <$dst>::MAX);
            assert_eq!($f(f64::NAN), 0);
            assert_eq!($f(-1.9), 0);
            assert_eq!($f(1.9), 1);
            let hi = 2.0_f64.powi(i32::try_from(<$dst>::BITS).unwrap());
            assert_eq!($f(hi), <$dst>::MAX);
            let expected = if <$dst>::BITS == 64 {
                <$dst>::MAX - <$dst>::try_from(2047_u16).unwrap_or_default()
            } else { <$dst>::MAX };
            assert_eq!($f(hi.next_down()), expected);
        }};
    }

    #[test]
    fn viewport_and_grid_round_only_in_their_output_domain() {
        assert_eq!(viewport_pixels(f64::NAN), 1);
        assert_eq!(viewport_pixels(f64::INFINITY), i32::MAX);
        assert_eq!(viewport_pixels(100.6), 101);
        assert_eq!(render_grid(-1.5), Some(-2));
        assert_eq!(render_grid(-9_223_372_036_854_775_808.0), Some(i64::MIN));
        assert_eq!(render_grid(9_223_372_036_854_775_808.0), None);
        assert_eq!(render_grid(f64::INFINITY), None);
    }

    #[test]
    fn signed_render_quantization_and_boundaries() {
        signed_cases!(f64_i64, i64);
        signed_cases!(f64_i32, i32);
        }
    #[test]
    fn unsigned_render_quantization_and_boundaries() {
        unsigned_cases!(f64_u64, u64);
                unsigned_cases!(f64_u8, u8);
        unsigned_cases!(f64_usize, usize);
    }
}
