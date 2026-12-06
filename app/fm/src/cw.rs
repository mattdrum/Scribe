//! MCW identification. Keyed audio tone, never faster than 20 wpm (Part 97.119).

pub const CW_HZ: f64 = 800.0;
pub const CW_MAX_WPM: f32 = 20.0;

pub fn mcw(text: &str, wpm: f32, sample_rate: u32) -> Vec<i16> {
    let wpm = wpm.clamp(5.0, CW_MAX_WPM);
    let dit = 1.2 / wpm as f64;
    let mut steps: Vec<(bool, f64)> = Vec::new();
    let chars: Vec<char> = text.chars().collect();
    for (i, ch) in chars.iter().enumerate() {
        if *ch == ' ' {
            steps.push((false, 4.0 * dit));
            continue;
        }
        let pat = pattern(*ch);
        if pat.is_empty() {
            steps.push((false, 4.0 * dit));
            continue;
        }
        for (e, elem) in pat.chars().enumerate() {
            let units = if elem == '-' { 3.0 } else { 1.0 };
            steps.push((true, units * dit));
            if e + 1 != pat.len() {
                steps.push((false, dit));
            }
        }
        if i + 1 != chars.len() && chars[i + 1] != ' ' {
            steps.push((false, 3.0 * dit));
        }
    }
    render(&steps, sample_rate)
}

pub fn level_tone(lead_symbols: u32) -> Vec<i16> {
    let sr = 8000u32;
    let lead = lead_symbols.clamp(0, 16) as usize * crate::modem::SYMBOL_SAMPLES;
    let tone_n = sr as usize * 3;
    let mut out = Vec::with_capacity(lead + tone_n);
    // A few tones inside the voice band so VOX and the radio's filter both pass them.
    for i in 0..lead {
        let t = i as f64 / sr as f64;
        let s = 0.18 * (2.0 * std::f64::consts::PI * 700.0 * t).sin()
            + 0.18 * (2.0 * std::f64::consts::PI * 1500.0 * t).sin()
            + 0.12 * (2.0 * std::f64::consts::PI * 2200.0 * t).sin();
        out.push(scale(s));
    }
    for i in 0..tone_n {
        let t = i as f64 / sr as f64;
        let env = ramp(i, tone_n, (0.005 * sr as f64) as usize);
        out.push(scale(env * 0.45 * (2.0 * std::f64::consts::PI * 1500.0 * t).sin()));
    }
    out
}

fn render(steps: &[(bool, f64)], sample_rate: u32) -> Vec<i16> {
    let mut out = Vec::new();
    let ramp_n = (0.004 * sample_rate as f64) as usize;
    for (on, secs) in steps {
        let n = (*secs * sample_rate as f64).round().max(1.0) as usize;
        for i in 0..n {
            if *on {
                let t = i as f64 / sample_rate as f64;
                let env = ramp(i, n, ramp_n);
                out.push(scale(env * 0.55 * (2.0 * std::f64::consts::PI * CW_HZ * t).sin()));
            } else {
                out.push(0);
            }
        }
    }
    out
}

fn ramp(i: usize, n: usize, ramp_n: usize) -> f64 {
    if ramp_n == 0 || n <= ramp_n * 2 {
        return 1.0;
    }
    let x = if i < ramp_n {
        i as f64 / ramp_n as f64
    } else if i + ramp_n >= n {
        (n - 1 - i) as f64 / ramp_n as f64
    } else {
        1.0
    };
    0.5 - 0.5 * (std::f64::consts::PI * x.clamp(0.0, 1.0)).cos()
}

fn scale(x: f64) -> i16 {
    (x * 32767.0).round().clamp(-32767.0, 32767.0) as i16
}

fn pattern(ch: char) -> &'static str {
    match ch.to_ascii_uppercase() {
        'A' => ".-",
        'B' => "-...",
        'C' => "-.-.",
        'D' => "-..",
        'E' => ".",
        'F' => "..-.",
        'G' => "--.",
        'H' => "....",
        'I' => "..",
        'J' => ".---",
        'K' => "-.-",
        'L' => ".-..",
        'M' => "--",
        'N' => "-.",
        'O' => "---",
        'P' => ".--.",
        'Q' => "--.-",
        'R' => ".-.",
        'S' => "...",
        'T' => "-",
        'U' => "..-",
        'V' => "...-",
        'W' => ".--",
        'X' => "-..-",
        'Y' => "-.--",
        'Z' => "--..",
        '0' => "-----",
        '1' => ".----",
        '2' => "..---",
        '3' => "...--",
        '4' => "....-",
        '5' => ".....",
        '6' => "-....",
        '7' => "--...",
        '8' => "---..",
        '9' => "----.",
        '/' => "-..-.",
        '?' => "..--..",
        '.' => ".-.-.-",
        ',' => "--..--",
        '=' => "-...-",
        _ => "",
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn twenty_wpm_is_the_ceiling_and_a_dit_is_60ms() {
        let pcm = mcw("E", 40.0, 8000);
        // Clamped to 20 wpm: one dit, 0.06 s, plus no trailing gap for a single letter.
        let secs = pcm.len() as f64 / 8000.0;
        assert!((secs - 0.06).abs() < 0.005, "{secs}");
        assert!(pcm.iter().any(|s| s.abs() > 1000));
    }

    #[test]
    fn slash_and_suffix_are_keyed() {
        let plain = mcw("N0SIM", 20.0, 8000);
        let full = mcw("N0SIM/P", 20.0, 8000);
        assert!(full.len() > plain.len());
    }
}
