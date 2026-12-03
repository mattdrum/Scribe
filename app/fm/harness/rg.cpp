// CLI harness around Rattlegram's encoder.hh/decoder.hh.
// Same behaviour as research/fm/rg-harness/rg.cpp. 0BSD-style licence, (C) Ahmet Inan.
#define NDEBUG 1
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <vector>
#include "encoder.hh"
#include "decoder.hh"

int main(int argc, char **argv) {
	if (argc > 1 && !strcmp(argv[1], "tx")) {
		uint8_t payload[171] = {0};
		size_t n = fread(payload, 1, 170, stdin);
		(void)n;
		static Encoder<8000> enc;
		enc.configure(payload, (const int8_t *)argv[2], 1500, atoi(argv[3]), false);
		std::vector<int16_t> buf(1440);
		while (enc.produce(buf.data(), 0)) fwrite(buf.data(), 2, 1440, stdout);
		fwrite(buf.data(), 2, 1440, stdout);
		return 0;
	}
	static Decoder<8000> dec;
	std::vector<int16_t> buf(1440);
	size_t got;
	while ((got = fread(buf.data(), 2, 1440, stdin)) > 0) {
		if (got < 1440) memset(buf.data() + got, 0, (1440 - got) * 2);
		if (!dec.feed(buf.data(), 1440, 0)) continue;
		int st = dec.process();
		static float cfo;
		static int32_t mode;
		static uint8_t call[10];
		if (st == STATUS_SYNC) {
			dec.staged(&cfo, &mode, call);
			call[9] = 0;
		}
		if (st == STATUS_DONE) {
			uint8_t pl[171] = {0};
			int r = dec.fetch(pl);
			printf("%s %d %d ", (char *)call, mode, r);
			for (int i = 0; i < 170; ++i) printf("%02x", pl[i]);
			printf("\n");
		}
	}
	for (int k = 0; k < 20; ++k) {
		memset(buf.data(), 0, 2880);
		if (dec.feed(buf.data(), 1440, 0)) {
			int st = dec.process();
			if (st == STATUS_DONE) {
				uint8_t pl[171] = {0};
				int r = dec.fetch(pl);
				static uint8_t c[10];
				float cf;
				int32_t md;
				dec.staged(&cf, &md, c);
				c[9] = 0;
				printf("%s %d %d ", (char *)c, md, r);
				for (int i = 0; i < 170; ++i) printf("%02x", pl[i]);
				printf("\n");
			}
		}
	}
	return 0;
}
