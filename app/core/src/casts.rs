//! Explicit quantization at renderer and authored numeric boundaries.
//! Wire integers use checked TryFrom and never use these float helpers.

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
