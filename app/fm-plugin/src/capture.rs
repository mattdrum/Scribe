// Convert mono device input to the HF worker's 8 kHz sample clock. Each input
// sample covers 8,000 ticks and each output spans input_rate ticks. Keeping
// the unfinished interval prevents drift at 44.1 kHz or irregular buffer sizes.
#[derive(Default)]
pub(crate) struct MonoInput {
    rate: u32,
    remaining: u32,
    weighted_sum: i64,
}

impl MonoInput {
    pub(crate) fn append(&mut self, samples: &[i16], rate: u32, output: &mut Vec<i16>) {
        if rate == 0 { return; }
        if self.rate != rate {
            self.rate = rate;
            self.remaining = rate;
            self.weighted_sum = 0;
        }
        for &sample in samples {
            let mut ticks = 8000;
            while ticks > 0 {
                let overlap = ticks.min(self.remaining);
                self.weighted_sum += i64::from(sample) * i64::from(overlap);
                ticks -= overlap;
                self.remaining -= overlap;
                if self.remaining == 0 {
                    output.push((self.weighted_sum / i64::from(rate)) as i16);
                    self.remaining = rate;
                    self.weighted_sum = 0;
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn one_second_keeps_the_same_clock_across_device_callbacks() {
        for rate in [8000, 44100, 48000, 96000] {
            let input: Vec<i16> = (0..rate).map(|i| (i % 32768) as i16).collect();
            let mut whole = Vec::new();
            MonoInput::default().append(&input, rate, &mut whole);
            let mut streamed = Vec::new();
            let mut converter = MonoInput::default();
            for part in input.chunks(127) {
                converter.append(part, rate, &mut streamed);
            }
            assert_eq!(streamed, whole);
            assert_eq!(whole.len(), 8000);
        }
    }
}
