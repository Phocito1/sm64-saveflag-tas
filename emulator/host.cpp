// The N64 part of ares without a window, with a C interface for Python (see play.py).
#include <n64/n64.hpp>
#include <fstream>
#include <iterator>

using namespace nall;
using namespace ares;
namespace N = ares::Nintendo64;

#undef dllexport  // nall defines it as a macro
#define API extern "C" __declspec(dllexport)

static auto slurp(const char* path) -> std::vector<u8> {
  std::ifstream in(path, std::ios::binary);
  return {std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>()};
}

struct Host : ares::Platform {
  std::shared_ptr<vfs::directory> systemPak = std::make_shared<vfs::directory>();
  std::shared_ptr<vfs::directory> gamePak = std::make_shared<vfs::directory>();
  u32 width = 0, height = 0;

  auto pak(ares::Node::Object node) -> std::shared_ptr<vfs::directory> override {
    if(node->name() == "Nintendo 64") return systemPak;
    if(node->name() == "Nintendo 64 Cartridge") return gamePak;
    return {};
  }
  auto audio(ares::Node::Audio::Stream stream) -> void override {
    f64 samples[8];
    while(stream->pending()) { u32 n = stream->read(samples); for(u32 c : {0u, n > 1 ? 1u : 0u}) sound.push_back((s16)std::clamp(samples[c] * 32767.0, -32768.0, 32767.0)); }
  }
  auto video(ares::Node::Video::Screen, const u32* data, u32 pitch, u32 w, u32 h) -> void override {
    std::lock_guard<std::mutex> lock(mutex);
    width = w, height = h;
    image.resize(w * h);
    for(u32 y = 0; y < h; y++) std::copy_n(data + y * (pitch >> 2), w, image.data() + y * w);
  }
  std::mutex mutex;
  std::vector<u32> image;
  std::vector<s16> sound;
};

static Host host;
static ares::Node::System root;

API int n64_init(const char* rom, const char* pifDir, const char* eeprom, int expansion, int recompiler) {
  ares::platform = &host;
  string dir = pifDir;
  auto pif = slurp(string{dir, "/pif.ntsc.rom"});
  auto sm5 = slurp(string{dir, "/pif.sm5.rom"});
  auto romData = slurp(rom);
  if(pif.empty() || romData.empty()) return -1;
  host.systemPak->append("pif.ntsc.rom", pif);
  host.systemPak->append("pif.sm5.rom", sm5);
  host.gamePak->setAttribute("title", "Super Mario 64");
  host.gamePak->setAttribute("region", "NTSC");
  host.gamePak->setAttribute("cic", "CIC-NUS-6102");
  host.gamePak->append("program.rom", romData);
  std::vector<u8> save(512, 0xff);  // blank EEPROM unless a file is given
  if(eeprom && *eeprom) {
    auto data = slurp(eeprom);
    if(data.size() != 512) return -2;
    save = data;
  }
  host.gamePak->append("save.eeprom", save);

  N::headless.cpuBits.resize(0x800000 / 32);
  N::option("Enable GPU acceleration", "true");
  N::option("Homebrew Mode", "false");
  N::option("Recompiler", recompiler ? "true" : "false");
  N::option("Expansion Pak", expansion ? "true" : "false");
  if(const char* s = getenv("N64_UPSCALE")) N::vulkan.internalUpscale = N::vulkan.outputUpscale = atoi(s);
  if(!N::load(root, "[Nintendo] Nintendo 64 (NTSC)")) return -3;
  if(auto port = root->find<ares::Node::Port>("Cartridge Slot")) port->allocate(), port->connect();
  if(auto port = root->find<ares::Node::Port>("Controller Port 1")) port->allocate("Gamepad"), port->connect();
  root->power();
  return 0;
}

API void n64_frame() { root->run(); }
API void n64_power() { N::headless.polls = 0; N::headless.rdpSkip = 0; root->power(); }
API void n64_recompiler(int cpu, int rsp) { N::cpu.recompiler.enabled = cpu; N::rsp.recompiler.enabled = rsp; }

// input
API void n64_pad(u32 value) { N::headless.movie.clear(); N::headless.pad = value; }
API void n64_movie(const u32* data, u32 count) { N::headless.movie.assign(data, data + count); }
API u64 n64_polls() { return N::headless.polls; }

// memory as the CPU sees it (through its data cache)
static auto virt(u32 address) -> u64 { return (u64)(s64)(s32)address; }
API u32 n64_r32(u32 a) { return N::cpu.readDebug<N::Word>(virt(a)); }
API u32 n64_r16(u32 a) { return N::cpu.readDebug<N::Half>(virt(a)); }
API u32 n64_r8(u32 a) { return N::cpu.readDebug<N::Byte>(virt(a)); }
API void n64_w32(u32 a, u32 v) { N::cpu.writeDebug<N::Word>(virt(a), v); }
API void n64_w16(u32 a, u32 v) { N::cpu.writeDebug<N::Half>(virt(a), v); }
API void n64_w8(u32 a, u32 v) { N::cpu.writeDebug<N::Byte>(virt(a), v); }
API void n64_read(u32 a, u8* out, u32 bytes) {
  for(u32 i = 0; i < bytes; i += 4) {
    u32 v = N::cpu.readDebug<N::Word>(virt(a + i));
    out[i] = v >> 24, out[i + 1] = v >> 16, out[i + 2] = v >> 8, out[i + 3] = v;
  }
}
// memory as the RSP sees it (RDRAM only, no CPU cache)
API void n64_read_rdram(u32 a, u8* out, u32 bytes) {
  for(u32 i = 0; i < bytes; i += 4) {
    u32 v = N::rdram.ram.read<N::Word>((a + i) & 0x7fffff, N::RBusDevice::ARES_DEBUGGER);
    out[i] = v >> 24, out[i + 1] = v >> 16, out[i + 2] = v >> 8, out[i + 3] = v;
  }
}

// CPU registers: 0-31 GPR, 32 PC
API u64 n64_reg(u32 i) { return i == 32 ? N::cpu.ipu.pc : (u64)N::cpu.ipu.r[i].u64; }
API void n64_set_reg(u32 i, u64 v) { if(i) N::cpu.ipu.r[i].u64 = v; }
API f32 n64_freg(u32 i) { return N::cpu.fpu.r[i].f32; }
API void n64_set_freg(u32 i, f32 v) { N::cpu.fpu.r[i].f32 = v; }

// RSP
API void n64_rsp_mem(u8* out) {  // 4 KiB DMEM then 4 KiB IMEM
  for(u32 i = 0; i < 0x1000; i++) out[i] = N::rsp.dmem.read<N::Byte>(i);
  for(u32 i = 0; i < 0x1000; i++) out[0x1000 + i] = N::rsp.imem.read<N::Byte>(i);
}
API u32 n64_rsp_reg(u32 i) { return i == 32 ? (u32)N::rsp.ipu.pc : i == 33 ? (u32)N::rsp.status.halted : (u32)N::rsp.ipu.r[i].u32; }
API u32 n64_rsp_tasks() { return N::headless.rspTasks; }

// hooks
API void n64_on_cpu(void (*fn)(u32)) { N::headless.onCpu = fn; N::headless.cpuHook = fn != nullptr; }
API void n64_break(u32 a, int on) {
  u32 w = (a & 0x7fffff) >> 2;
  if(on) N::headless.cpuBits[w >> 3] |= 1 << (w & 7);
  else N::headless.cpuBits[w >> 3] &= ~(1 << (w & 7));
}
API void n64_on_rsp(void (*fn)(u32, u32)) { N::headless.onRsp = fn; }
API void n64_dma_log(int on) { N::headless.dmaLog = on; N::headless.dma.clear(); }
API u32 n64_dma_count() { return N::headless.dma.size(); }
API void n64_dma_get(u32* out) { memcpy(out, N::headless.dma.data(), N::headless.dma.size() * sizeof(N::Headless::Dma)); }

// states (research only)
static std::vector<u8> stateBuffer;
API u32 n64_save_state() {
  auto s = N::system.serialize(true);
  stateBuffer.resize(s.size() + 16);
  memcpy(stateBuffer.data(), &N::headless.polls, 8);
  u64 tasks = N::headless.rspTasks | (u64)N::headless.rdpSkip << 32;
  memcpy(stateBuffer.data() + 8, &tasks, 8);
  memcpy(stateBuffer.data() + 16, s.data(), s.size());
  return stateBuffer.size();
}
API void n64_state_copy(u8* out) { memcpy(out, stateBuffer.data(), stateBuffer.size()); }
API int n64_load_state(const u8* data, u32 size) {
  u64 tasks;
  serializer s{data + 16, size - 16};
  if(!N::system.unserialize(s)) return -1;
  memcpy(&N::headless.polls, data, 8);
  memcpy(&tasks, data + 8, 8);
  N::headless.rspTasks = (u32)tasks;
  N::headless.rdpSkip = tasks >> 32;
  return 0;
}

API u32 n64_image(u32* out, u32 max) {  // returns width << 16 | height
  std::lock_guard<std::mutex> lock(host.mutex);
  if(host.image.size() <= max) std::copy(host.image.begin(), host.image.end(), out);
  return host.width << 16 | host.height;
}

// event log and timing knobs. play.py uses knob 3 = 32 (sound model), 4 = sound clock start, 5 = 5 (measured undefined RSP words)
API void n64_rob_log(int on) { N::headless.evLog = on; N::headless.ev.clear(); }
API u32 n64_rob_count() { return N::headless.ev.size(); }
API void n64_rob_get(u32* out) { memcpy(out, N::headless.ev.data(), N::headless.ev.size() * sizeof(N::Headless::Ev)); }
API void n64_rob_knob(int k, long long v) {
  if(k == 0) N::headless.interleave = v;
  if(k == 1) N::headless.piExtra = v;
  if(k == 2) N::headless.spExtra = v;
  if(k == 3) N::headless.aiSync = v;
  if(k == 4) N::headless.aiPhase = v;
  if(k == 5) N::headless.rspx = v;
  if(k == 6) { N::headless.wordLog = v; N::headless.words.clear(); }
  if(k == 7) N::headless.dpIdle = v;
}
API u64 n64_rob_time() { return N::headless.total + N::cpu.clock; }
API void n64_rob_reset() { N::vulkan.robReset(); }

// Accu64: ISViewer text. Copies up to n bytes from offset at, returns the total length.
API u32 n64_isv(char* out, u32 at, u32 n) {
  auto& s = N::headless.isv;
  if(at < s.size()) memcpy(out, s.data() + at, std::min<size_t>(n, s.size() - at));
  return s.size();
}

// cm: undefined RSP words that were executed: {task, pc, word, rt value}
API u32 n64_cm_words(u32* out, u32 at, u32 n) {
  auto& w = N::headless.words;
  if(out && at < w.size()) memcpy(out, w.data() + at, std::min<size_t>(n, w.size() - at) * sizeof(w[0]));
  return w.size();
}

API u32 n64_sound(s16* out, u32 max) { u32 n = std::min<u32>(host.sound.size(), max); std::copy_n(host.sound.begin(), n, out); host.sound.clear(); return n / 2; }
