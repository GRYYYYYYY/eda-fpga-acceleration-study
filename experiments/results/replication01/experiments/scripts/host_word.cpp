#include "../../fpga_architecture/hls/kernels.h"
#include <array>
#include <chrono>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>

using Clock = std::chrono::steady_clock;
struct Query { uint64_t word, offset; };
struct Batch {
    std::array<uint64_t, 256> words{};
    std::array<uint8_t, 256> offsets{}, lengths{};
};
double elapsed_ms(Clock::time_point start) {
    return std::chrono::duration<double, std::milli>(Clock::now() - start).count();
}
int main(int argc, char** argv) {
    if (argc != 2) return 1;
    auto start = Clock::now();
    std::ifstream stream(argv[1], std::ios::binary | std::ios::ate);
    if (!stream || stream.tellg() <= 0 || stream.tellg() % sizeof(Query)) return 2;
    std::vector<Query> queries(stream.tellg() / sizeof(Query));
    stream.seekg(0);
    if (!stream.read(reinterpret_cast<char*>(queries.data()), queries.size() * sizeof(Query))) return 3;
    double read = elapsed_ms(start);
    start = Clock::now();
    std::vector<Batch> batches((queries.size() + 255) / 256);
    for (size_t i = 0; i < queries.size(); ++i) {
        batches[i / 256].words[i % 256] = queries[i].word;
        batches[i / 256].offsets[i % 256] = queries[i].offset;
    }
    double pack = elapsed_ms(start);
    start = Clock::now();
    for (auto& batch : batches)
        word_run(batch.words.data(), batch.offsets.data(), batch.lengths.data());
    double native_top = elapsed_ms(start);
    start = Clock::now();
    std::vector<uint8_t> output(queries.size());
    for (size_t i = 0; i < output.size(); ++i) output[i] = batches[i / 256].lengths[i % 256];
    double unpack = elapsed_ms(start);
    for (size_t i = 0; i < output.size(); ++i) {
        const auto query = queries[i];
        unsigned p = query.offset;
        unsigned n = 0;
        auto bit = [&](unsigned j) { return (query.word >> (63 - j)) & 1; };
        while (p + n < 64 && bit(p + n) == bit(p)) ++n;
        if (n != output[i]) return 4;
    }
    std::cout << queries.size() << ' ' << batches.size() << ' ' << read << ' ' << pack << ' '
              << native_top << ' ' << unpack << '\n';
}
