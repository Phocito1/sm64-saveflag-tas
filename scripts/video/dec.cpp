// Reads an MP4 back with the Windows decoder. Prints length and sound level, saves single pictures as raw RGB32.
//   dec.exe <in.mp4> <prefix> <second> [second ...]
#include <windows.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#include <propvarutil.h>
#include <cstdio>
#include <cmath>
#include <cstdlib>
#include <string>
#define CHECK(x) do { HRESULT r_ = (x); if (FAILED(r_)) { fprintf(stderr, "line %d: %08lx\n", __LINE__, (unsigned long)r_); return 1; } } while (0)

int main(int argc, char** argv) {
  std::string a = argv[1]; std::wstring in(a.begin(), a.end());
  CoInitializeEx(nullptr, COINIT_MULTITHREADED); MFStartup(MF_VERSION);
  IMFAttributes* at; MFCreateAttributes(&at, 1); at->SetUINT32(MF_SOURCE_READER_ENABLE_VIDEO_PROCESSING, TRUE);
  IMFSourceReader* r; CHECK(MFCreateSourceReaderFromURL(in.c_str(), at, &r));
  const DWORD V = MF_SOURCE_READER_FIRST_VIDEO_STREAM, A = MF_SOURCE_READER_FIRST_AUDIO_STREAM;
  IMFMediaType *v, *s; MFCreateMediaType(&v); MFCreateMediaType(&s);
  v->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Video); v->SetGUID(MF_MT_SUBTYPE, MFVideoFormat_RGB32); CHECK(r->SetCurrentMediaType(V, nullptr, v));
  s->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Audio); s->SetGUID(MF_MT_SUBTYPE, MFAudioFormat_PCM); CHECK(r->SetCurrentMediaType(A, nullptr, s));
  PROPVARIANT d; CHECK(r->GetPresentationAttribute(MF_SOURCE_READER_MEDIASOURCE, MF_PD_DURATION, &d));
  printf("length %.3f s\n", d.uhVal.QuadPart / 1e7);
  for (int i = 3; i < argc; i++) {
    double want = atof(argv[i]); PROPVARIANT p; InitPropVariantFromInt64((LONGLONG)(want * 1e7), &p); CHECK(r->SetCurrentPosition(GUID_NULL, p));
    DWORD f = 0; LONGLONG t = 0; IMFSample* m = nullptr;
    while (true) {
      if (m) m->Release(), m = nullptr;
      CHECK(r->ReadSample(V, 0, nullptr, &f, &t, &m));
      if (f & MF_SOURCE_READERF_ENDOFSTREAM || m && t >= (LONGLONG)(want * 1e7)) break;
    }
    if (m) {
      IMFMediaBuffer* b; BYTE* q; DWORD n; m->ConvertToContiguousBuffer(&b); b->Lock(&q, nullptr, &n);
      std::string name = std::string(argv[2]) + "_" + argv[i] + ".raw"; FILE* o = fopen(name.c_str(), "wb"); fwrite(q, 1, n, o); fclose(o);
      printf("picture at %.3f s, %lu bytes\n", t / 1e7, n); b->Unlock(); b->Release(); m->Release();
    }
    double sum = 0; long cnt = 0; f = 0;  // sound level over the next second
    while (cnt < 96000) {
      IMFSample* k = nullptr; CHECK(r->ReadSample(A, 0, nullptr, &f, &t, &k));
      if (f & MF_SOURCE_READERF_ENDOFSTREAM) break;
      if (!k) continue;
      IMFMediaBuffer* b; BYTE* q; DWORD n; k->ConvertToContiguousBuffer(&b); b->Lock(&q, nullptr, &n);
      for (DWORD j = 0; j + 1 < n; j += 2) { double x = *(INT16*)(q + j); sum += x * x; cnt++; }
      b->Unlock(); b->Release(); k->Release();
    }
    printf("sound level near %.1f s: %.0f\n", want, cnt ? sqrt(sum / cnt) : 0.0);
  }
}
