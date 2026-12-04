// A fixture-only WASM ABI compiling the actual shared primitive, not a production export.
#![allow(dead_code)]
#[path = "../../app/core/src/read.rs"]
mod read;

static mut INPUT: [u8; 16] = [0; 16];
static mut VALUE: u64 = 0;

#[no_mangle]
pub extern "C" fn uleb_fixture_input() -> *mut u8 {
    std::ptr::addr_of_mut!(INPUT).cast::<u8>()
}

#[no_mangle]
pub extern "C" fn uleb_fixture_decode(n: usize) -> u32 {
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
    // This is an ordinary scalar conversion check, not an enclosing SCRIBE stream.
    let input = [0x80, 0x80, 0x80, 0x80, 0x10]; // 2^32
    u32::from(read::R::new(&input).size().is_err())
}
