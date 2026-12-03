const COMMANDS: &[&str] = &[
    "airtime",
    "transmit",
    "transmit_text",
    "level_test",
    "start_listen",
    "stop_listen",
    "end_session",
    "poll",
    "devices",
];

fn main() {
    tauri_plugin::Builder::new(COMMANDS)
        .android_path("android")
        .build();
}
