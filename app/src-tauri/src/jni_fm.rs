//! JNI entry points. They live in this cdylib so the dynamic linker exports them.
//! The Kotlin class is org.scribe.fm.ScribeModem.

use jni::objects::{JClass, JShortArray};
use jni::sys::jint;
use jni::JNIEnv;

#[no_mangle]
pub extern "system" fn Java_org_scribe_fm_ScribeModem_nativeFeed<'local>(
    mut env: JNIEnv<'local>,
    _class: JClass<'local>,
    samples: JShortArray<'local>,
    n: jint,
    rate: jint,
) -> jint {
    let n = n.max(0) as usize;
    let mut buf = vec![0i16; n];
    if env.get_short_array_region(&samples, 0, &mut buf).is_err() {
        return -1;
    }
    tauri_plugin_scribefm::jni_feed(&buf, n as i32, rate);
    0
}

#[no_mangle]
pub extern "system" fn Java_org_scribe_fm_ScribeModem_nativePlayRead<'local>(
    mut env: JNIEnv<'local>,
    _class: JClass<'local>,
    dst: JShortArray<'local>,
) -> jint {
    let len = match env.get_array_length(&dst) {
        Ok(n) => n.max(0) as usize,
        Err(_) => return -1,
    };
    let mut buf = vec![0i16; len];
    let n = tauri_plugin_scribefm::play_read(&mut buf);
    if n > 0 && env.set_short_array_region(&dst, 0, &buf[..n]).is_err() {
        return -1;
    }
    n as jint
}

#[no_mangle]
pub extern "system" fn Java_org_scribe_fm_ScribeModem_nativeListenStatus<'local>(
    env: JNIEnv<'local>,
    _class: JClass<'local>,
) -> jni::sys::jstring {
    let text = tauri_plugin_scribefm::listen_status();
    match env.new_string(text) {
        Ok(s) => s.into_raw(),
        Err(_) => std::ptr::null_mut(),
    }
}
