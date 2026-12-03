// SCRIBE wrapper around Ahmet Inan's Rattlegram encoder and decoder.
// The headers keep their own licence (see vendor/ and NOTICE). This file is Apache-2.0.

#define NDEBUG 1
#include <cassert>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <new>
#include <vector>
#include "encoder.hh"
#include "decoder.hh"

static const int kRate = 8000;
static const int kSymbol = 1440; // (1280 + 160) samples, 180 ms
static const int kPayload = 170;

struct ScribeFmMsg {
	int32_t mode;
	int32_t flips;
	char call[16];
	uint8_t payload[kPayload];
	int32_t length;
};

struct Modem {
	Encoder<kRate> *enc;
	Decoder<kRate> *dec;
	std::vector<int16_t> acc;
	char call[16];
	int32_t mode;
	bool synced;

	Modem() : enc(new (std::nothrow) Encoder<kRate>()), dec(new (std::nothrow) Decoder<kRate>()), mode(0), synced(false) {
		call[0] = 0;
	}
	~Modem() {
		delete enc;
		delete dec;
	}
};

static int mode_length(int mode) {
	if (mode == 14) return 170;
	if (mode == 15) return 128;
	if (mode == 16) return 85;
	return 0;
}

static void remember(Modem *m) {
	float cfo = 0;
	int32_t mode = 0;
	uint8_t call[10] = {0};
	m->dec->staged(&cfo, &mode, call);
	call[9] = 0;
	std::memcpy(m->call, call, 10);
	m->mode = mode;
	m->synced = true;
}

static int take(Modem *m, ScribeFmMsg *msg) {
	int flips = m->dec->fetch(msg->payload);
	if (flips < 0) return 0;
	int n = mode_length(m->mode);
	if (n <= 0) return 0;
	msg->mode = m->mode;
	msg->flips = flips;
	msg->length = n;
	std::memset(msg->call, 0, sizeof msg->call);
	std::memcpy(msg->call, m->call, 15);
	return 1;
}

static int pump(Modem *m, ScribeFmMsg *out, int max_out) {
	int got = 0;
	while ((int)m->acc.size() >= kSymbol && got < max_out) {
		if (!m->dec->feed(m->acc.data(), kSymbol, 0)) {
			m->acc.erase(m->acc.begin(), m->acc.begin() + kSymbol);
			continue;
		}
		int st = m->dec->process();
		m->acc.erase(m->acc.begin(), m->acc.begin() + kSymbol);
		if (st == STATUS_SYNC || st == STATUS_DONE) remember(m);
		if (st == STATUS_DONE && got < max_out) {
			if (take(m, &out[got])) got++;
		}
	}
	return got;
}

extern "C" {

void *scribe_fm_modem_new(void) {
	Modem *m = new (std::nothrow) Modem();
	if (!m || !m->enc || !m->dec) {
		delete m;
		return nullptr;
	}
	return m;
}

void scribe_fm_modem_free(void *p) { delete static_cast<Modem *>(p); }

void scribe_fm_reset_rx(void *p) {
	Modem *m = static_cast<Modem *>(p);
	delete m->dec;
	m->dec = new (std::nothrow) Decoder<kRate>();
	m->acc.clear();
	m->call[0] = 0;
	m->mode = 0;
	m->synced = false;
}

int scribe_fm_symbol_samples(void) { return kSymbol; }

// stock != 0 uses Rattlegram's NUL scan. Otherwise `length` selects the mode.
// `payload` must be readable for the whole coded block (85, 128 or 170 bytes).
int16_t *scribe_fm_tx(void *p, const uint8_t *payload, int length, const char *call, int carrier, int noise, int stock, int *n_out) {
	Modem *m = static_cast<Modem *>(p);
	if (!m || !m->enc || !payload || !call || !n_out) return nullptr;
	uint8_t buf[kPayload + 1];
	std::memset(buf, 0, sizeof buf);
	int copy = length;
	if (copy < 0) copy = 0;
	if (copy > kPayload) copy = kPayload;
	std::memcpy(buf, payload, (size_t)copy);
	int8_t cs[16];
	std::memset(cs, 0, sizeof cs);
	for (int i = 0; i < 15 && call[i]; ++i) cs[i] = (int8_t)call[i];
	if (noise < 0) noise = 0;
	if (noise > 32) noise = 32;
	if (stock)
		m->enc->configure(buf, cs, carrier, noise, false);
	else
		m->enc->configure_with_length(buf, copy, cs, carrier, noise, false);
	std::vector<int16_t> pcm;
	std::vector<int16_t> block((size_t)kSymbol);
	while (m->enc->produce(block.data(), 0))
		pcm.insert(pcm.end(), block.begin(), block.end());
	*n_out = (int)pcm.size();
	if (pcm.empty()) return nullptr;
	int16_t *out = new (std::nothrow) int16_t[pcm.size()];
	if (!out) return nullptr;
	std::memcpy(out, pcm.data(), pcm.size() * sizeof(int16_t));
	return out;
}

void scribe_fm_free_samples(int16_t *p) { delete[] p; }

int scribe_fm_rx(void *p, const int16_t *samples, int n, ScribeFmMsg *out, int max_out) {
	Modem *m = static_cast<Modem *>(p);
	if (!m || !m->dec || !out || max_out <= 0) return 0;
	if (samples && n > 0) m->acc.insert(m->acc.end(), samples, samples + n);
	return pump(m, out, max_out);
}

} // extern "C"
