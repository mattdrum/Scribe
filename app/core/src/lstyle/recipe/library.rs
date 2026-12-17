//! Preserve JSON member order for scoped bindings. Compile every branch before admitting an entry.
use super::*;
use serde::de::{Deserialize, Deserializer, MapAccess, SeqAccess, Visitor};
use std::{
    fmt,
    io::Read,
    sync::{Arc, OnceLock},
};

pub(super) struct Source {
    pub text: String,
    pub expression: OnceLock<Option<Expr>>,
}

pub(super) enum Node {
    Null,
    Bool(bool),
    Int(i128),
    Num(f64),
    Text(Arc<Source>),
    Array(Vec<Node>),
    Object(Vec<(String, Node)>),
}
struct Ordered;
impl<'de> Visitor<'de> for Ordered {
    type Value = Node;
    fn expecting(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str("recipe JSON")
    }
    fn visit_unit<E>(self) -> std::result::Result<Node, E> {
        Ok(Node::Null)
    }
    fn visit_bool<E>(self, b: bool) -> std::result::Result<Node, E> {
        Ok(Node::Bool(b))
    }
    fn visit_i64<E>(self, n: i64) -> std::result::Result<Node, E> {
        Ok(Node::Int(i128::from(n)))
    }
    fn visit_u64<E>(self, n: u64) -> std::result::Result<Node, E> {
        Ok(Node::Int(i128::from(n)))
    }
    fn visit_f64<E>(self, n: f64) -> std::result::Result<Node, E> {
        Ok(Node::Num(n))
    }
    fn visit_str<E>(self, s: &str) -> std::result::Result<Node, E> {
        Ok(Node::Text(Arc::new(Source {
            text: s.into(),
            expression: OnceLock::new(),
        })))
    }
    fn visit_seq<A: SeqAccess<'de>>(self, mut seq: A) -> std::result::Result<Node, A::Error> {
        let mut v = vec![];
        while let Some(n) = seq.next_element()? {
            v.push(n)
        }
        Ok(Node::Array(v))
    }
    fn visit_map<A: MapAccess<'de>>(self, mut map: A) -> std::result::Result<Node, A::Error> {
        let mut v = vec![];
        while let Some(pair) = map.next_entry()? {
            v.push(pair)
        }
        Ok(Node::Object(v))
    }
}
impl<'de> Deserialize<'de> for Node {
    fn deserialize<D: Deserializer<'de>>(d: D) -> std::result::Result<Self, D::Error> {
        d.deserialize_any(Ordered)
    }
}
impl Node {
    // Repeated coordinates and paint expressions across kinds share one parsed tree.
    fn intern(&mut self, sources: &mut HashMap<String, Arc<Source>>) {
        match self {
            Self::Text(s) => {
                if let Some(existing) = sources.get(&s.text) {
                    *s = Arc::clone(existing);
                } else {
                    sources.insert(s.text.clone(), Arc::clone(s));
                }
            }
            Self::Array(items) => {
                for item in items {
                    item.intern(sources);
                }
            }
            Self::Object(fields) => {
                for (_, item) in fields {
                    item.intern(sources);
                }
            }
            _ => (),
        }
    }
    pub fn text(&self) -> Result<&str> {
        if let Self::Text(s) = self {
            Ok(&s.text)
        } else {
            Err(Invalid)
        }
    }
    pub fn obj(&self) -> Result<&[(String, Node)]> {
        if let Self::Object(v) = self {
            Ok(v)
        } else {
            Err(Invalid)
        }
    }
    pub fn arr(&self) -> Result<&[Node]> {
        if let Self::Array(v) = self {
            Ok(v)
        } else {
            Err(Invalid)
        }
    }
    pub fn get(&self, k: &str) -> Option<&Node> {
        self.obj()
            .ok()?
            .iter()
            .find(|(s, _)| s == k)
            .map(|(_, v)| v)
    }
    pub fn key(&self, k: &str) -> Result<&Node> {
        self.get(k).ok_or(Invalid)
    }
    pub fn word(&self, k: &str) -> Result<&str> {
        self.key(k)?.text()
    }
    pub fn items(&self, k: &str) -> Result<&[Node]> {
        self.get(k).map_or(Ok(&[]), Node::arr)
    }
    pub fn members(&self, k: &str) -> Result<&[(String, Node)]> {
        self.get(k).map_or(Ok(&[]), Node::obj)
    }
    pub fn flag(&self, k: &str) -> bool {
        matches!(self.get(k), Some(Self::Bool(true)))
    }
    pub fn eval(&self, e: &Env) -> Result<Val> {
        match self {
            Self::Int(n) => Ok(Val::Num(*n as f64)),
            Self::Num(n) => Ok(Val::Num(*n)),
            Self::Text(s) => s
                .expression
                .get()
                .and_then(Option::as_ref)
                .ok_or(Invalid)?
                .eval(e),
            _ => Err(Invalid),
        }
    }
    pub fn n(&self, e: &Env) -> Result<f64> {
        self.eval(e)?.num()
    }
    pub fn val(&self, k: &str, e: &Env) -> Result<f64> {
        self.key(k)?.n(e)
    }
    pub fn default(&self, k: &str, e: &Env, d: f64) -> Result<f64> {
        self.get(k).map_or(Ok(d), |x| x.n(e))
    }
    pub fn col(&self, k: &str, e: &Env) -> Result<Rgba> {
        self.key(k)?.eval(e)?.colour()
    }
    pub fn pair(&self, e: &Env) -> Result<Pt> {
        let [x, y] = self.arr()? else {
            return Err(Invalid);
        };
        Ok(Pt(x.n(e)?, y.n(e)?))
    }
    pub fn number(&self) -> Result<Val> {
        match self {
            Self::Int(i) => Ok(Val::Integer(*i)),
            Self::Num(x) => Ok(Val::Num(*x)),
            _ => Err(Invalid),
        }
    }
    pub fn literal_int(&self) -> Result<i64> {
        if let Self::Int(i) = self {
            i64::try_from(*i).map_err(|_| Invalid)
        } else {
            Err(Invalid)
        }
    }
}
pub(super) fn bindings<'a>(node: &'a Node, key: &str, env: &mut Env<'a>) -> Result<()> {
    for (name, v) in node.members(key)? {
        env.insert(name, v.eval(env)?);
    }
    Ok(())
}

pub fn catalogue(kind: u64) -> Option<(bool, bool)> {
    include!(concat!(env!("OUT_DIR"), "/recipe_kinds.rs"))
}
pub const HASH: &str = env!("LINEART_HASH");

pub struct Library {
    pub(super) entries: HashMap<u64, Node>,
    pub(crate) hash: String,
}
impl Library {
    /// Load a receiver's local copy. Unreadable entries are individually unavailable.
    pub fn from_bytes(bytes: &[u8]) -> Self {
        use sha2::{Digest, Sha256};
        let hash = format!("{:.8}", format!("{:x}", Sha256::digest(bytes)));
        Self::load(bytes, hash)
    }
    fn load(bytes: &[u8], hash: String) -> Self {
        let mut entries = HashMap::new();
        if let Ok(Node::Array(rows)) = serde_json::from_slice(bytes) {
            let mut sources = HashMap::new();
            for mut row in rows {
                row.intern(&mut sources);
                if let Ok(kind) = super::validate::entry(&row) {
                    entries.insert(kind, row);
                }
            }
        }
        Self { entries, hash }
    }
    pub(crate) fn bundled() -> &'static Self {
        static LIB: OnceLock<Library> = OnceLock::new();
        LIB.get_or_init(|| {
            let mut bytes = Vec::new();
            let compressed = include_bytes!(concat!(env!("OUT_DIR"), "/lineart.deflate"));
            let mut decoder = flate2::read::DeflateDecoder::new(&compressed[..]);
            if decoder.read_to_end(&mut bytes).is_err() {
                bytes.clear();
            }
            Self::load(&bytes, HASH.into())
        })
    }
}
