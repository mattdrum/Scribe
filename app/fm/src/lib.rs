//! VHF/UHF FM bulletin modem for SCRIBE.
//!
//! The waveform is Ahmet Inan's Rattlegram (see `NOTICE`). The bytes inside each
//! frame are the published framing in SPEC §33. Nothing here is a private code.

mod airtime;
mod channel;
mod cw;
mod framing;
mod modem;
mod listen;
mod resample;
mod session;

pub use airtime::{estimate, Airtime, CARRIER_HZ, LEAD_DEFAULT_S, SYMBOL_S};
pub use channel::{fm_channel, ChannelCfg};
pub use cw::{mcw, CW_HZ, CW_MAX_WPM};
pub use listen::{FrameOutcome, ListenEvent, ListenLog, ListenProgress};
pub use framing::{
    application_len, build_bulletin, on_air_document, split_callsign, Assembler, Assembled, Bulletin,
    FrameHeader, DATA_HEADER, MODE_170, MODE_85, MODE_FAST,
};
pub use modem::{decode_all, encode_frames, Modem, RxFrame, SYMBOL_SAMPLES};
pub use resample::upsample;
pub use session::{Event, Radio, BULLETIN_NAME};

pub fn level_tone(lead_symbols: u32) -> Vec<i16> {
    cw::level_tone(lead_symbols)
}
