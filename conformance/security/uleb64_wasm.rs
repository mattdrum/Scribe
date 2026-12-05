// A fixture-only WASM ABI compiling the actual shared primitive, not a production export.
#![allow(dead_code)]
#[path = "../../app/core/src/read.rs"]
mod read;
#[path = "../../app/core/src/fuel.rs"]
mod fuel;

// This isolated reader fixture has no compressed-text entry point. The
// production Scope's extra STX ledger has no work to track here.
mod stx {
    pub(crate) struct Scope;
    impl Scope {
        pub(crate) fn enter() -> Self { Self }
    }
}

static mut INPUT: [u8; 16] = [0; 16];
static mut VALUE: u64 = 0;

#[no_mangle]
pub extern "C" fn uleb_fixture_input() -> *mut u8 {
    std::ptr::addr_of_mut!(INPUT).cast::<u8>()
}

#[no_mangle]
pub extern "C" fn uleb_fixture_decode(n: usize) -> u32 {
    let _scope = fuel::Scope::enter();
    if n > 16 {
        return 3;
    }
    let input = unsafe { std::slice::from_raw_parts(uleb_fixture_input().cast_const(), n) };
    let mut reader = read::R::new(input);
    match reader.u() {
        Ok(v) if reader.p == n => {
            unsafe { VALUE = v };
            0
        }
        Err(e) if e.0 == "varint overflow" => 1,
        Err(e) if e.0 == "read past end" => 2,
        _ => 3,
    }
}

#[no_mangle]
pub extern "C" fn uleb_fixture_value() -> u64 {
    unsafe { VALUE }
}

#[no_mangle]
pub extern "C" fn uleb_fixture_size32() -> u32 {
    let _scope = fuel::Scope::enter();
    // This is an ordinary scalar conversion check, not an enclosing SCRIBE stream.
    let input = [0x80, 0x80, 0x80, 0x80, 0x10]; // 2^32
    u32::from(read::R::new(&input).size().is_err())
}


// Fixture-only budget probe. The bytes are plain one-byte values; the test
// reduces the remaining ledger rather than constructing an oversized input.
#[no_mangle]
pub extern "C" fn fuel_fixture_small_read() -> u32 {
    let _scope = fuel::Scope::enter();
    let reserve = 2;
    if !fuel::charge(fuel::LIMIT.saturating_sub(reserve)) {
        return 0;
    }
    let mut reader = read::R::new(b"abc");
    if reader.u8().ok() != Some(b'a') || reader.u8().ok() != Some(b'b') {
        return 0;
    }
    let stopped = reader.u8().is_err_and(|e| e.0 == fuel::EXHAUSTED);
    let charged = reserve.saturating_sub(fuel::remaining());
    u32::from(stopped && charged <= reserve && fuel::remaining() == 0 && reader.p == reserve)
}
