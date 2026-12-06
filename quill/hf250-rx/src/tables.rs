//! Frozen coefficients and interleavers of the existing Python wire profiles.
use crate::C;
use std::sync::LazyLock;

fn doubles(data: &[u8]) -> Vec<f64> {
    data.chunks_exact(8)
        .map(|b| f64::from_le_bytes(b.try_into().unwrap()))
        .collect()
}
fn complex(data: &[u8]) -> Vec<C> {
    doubles(data)
        .chunks_exact(2)
        .map(|v| C::new(v[0], v[1]))
        .collect()
}
fn indexes(data: &[u8]) -> Vec<usize> {
    data.chunks_exact(2)
        .map(|b| usize::from(u16::from_le_bytes([b[0], b[1]])))
        .collect()
}
macro_rules! table {
    ($file:literal) => {
        include_bytes!(concat!("../tables/", $file))
    };
}
pub static PRE: LazyLock<Vec<C>> = LazyLock::new(|| complex(table!("pre")));
pub static POST: LazyLock<Vec<C>> = LazyLock::new(|| complex(table!("post")));
pub static MF: LazyLock<Vec<f64>> = LazyLock::new(|| doubles(table!("mf")));
pub static DEC: LazyLock<Vec<f64>> = LazyLock::new(|| doubles(table!("dec")));
pub static UP: LazyLock<Vec<f64>> = LazyLock::new(|| doubles(table!("up")));
pub static LS: LazyLock<Vec<f64>> = LazyLock::new(|| doubles(table!("ls")));
pub static COV: LazyLock<Vec<f64>> = LazyLock::new(|| doubles(table!("cov")));
pub const TONES: &[u8; 56] = table!("tones");
pub const RMAP: &[u8; 360] = table!("rmap");
pub static PIL: LazyLock<Vec<f64>> = LazyLock::new(|| signs(table!("pil")));
fn signs(b: &[u8]) -> Vec<f64> {
    b.iter().map(|&x| if x == 1 { 1. } else { -1. }).collect()
}
pub struct Code {
    pub wire: usize,
    pub perm: Vec<usize>,
    pub checks: Vec<Vec<usize>>,
    pub header: Vec<f64>,
}
impl Code {
    fn new(wire: usize, perm: &[u8], checks: &[u8], header: &[u8]) -> Self {
        Self {
            wire,
            perm: indexes(perm),
            checks: indexes(checks)
                .chunks_exact(5)
                .map(|r| r.iter().copied().take_while(|&v| v != 65535).collect())
                .collect(),
            header: signs(header),
        }
    }
    pub fn blocks(&self) -> usize {
        self.perm.len().div_ceil(56)
    }
    pub fn symbols(&self) -> usize {
        440 + 64 * self.blocks()
    }
    pub fn post_at(&self) -> usize {
        PRE.len() + 4 * self.symbols()
    }
}
pub static DATA: LazyLock<Code> = LazyLock::new(|| {
    Code::new(
        124,
        table!("perm124"),
        table!("checks124"),
        table!("hdr124"),
    )
});
pub static ACK: LazyLock<Code> =
    LazyLock::new(|| Code::new(15, table!("perm15"), table!("checks15"), table!("hdr15")));
