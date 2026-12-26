// Smaller copy of a part of an MP4 (every second picture, 960x720).   small.exe <in.mp4> <out.mp4> <from s> <to s> <video kbit/s>
#include <windows.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#include <codecapi.h>
#include <propvarutil.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#define CHECK(x) do { HRESULT r_ = (x); if (FAILED(r_)) { fprintf(stderr, "line %d: %08lx\n", __LINE__, (unsigned long)r_); return 1; } } while (0)

int main(int argc, char** argv) {
  if (argc < 6) return 2;
  std::string a = argv[1], o = argv[2]; std::wstring in(a.begin(), a.end()), out(o.begin(), o.end());
  LONGLONG from = (LONGLONG)(atof(argv[3]) * 1e7), to = (LONGLONG)(atof(argv[4]) * 1e7); const UINT32 W = 960, H = 720;
  CoInitializeEx(nullptr, COINIT_MULTITHREADED); MFStartup(MF_VERSION);
  IMFAttributes* at; MFCreateAttributes(&at, 1); at->SetUINT32(MF_SOURCE_READER_ENABLE_ADVANCED_VIDEO_PROCESSING, TRUE);
  IMFSourceReader* r; CHECK(MFCreateSourceReaderFromURL(in.c_str(), at, &r));
  const DWORD V = MF_SOURCE_READER_FIRST_VIDEO_STREAM, A = MF_SOURCE_READER_FIRST_AUDIO_STREAM;
  IMFMediaType *v, *s, *vo, *ao, *pcm; MFCreateMediaType(&v); MFCreateMediaType(&s); MFCreateMediaType(&vo); MFCreateMediaType(&ao);
  v->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Video); v->SetGUID(MF_MT_SUBTYPE, MFVideoFormat_NV12); MFSetAttributeSize(v, MF_MT_FRAME_SIZE, W, H);
  CHECK(r->SetCurrentMediaType(V, nullptr, v));
  s->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Audio); s->SetGUID(MF_MT_SUBTYPE, MFAudioFormat_PCM); CHECK(r->SetCurrentMediaType(A, nullptr, s));
  IMFMediaType* nv; CHECK(r->GetCurrentMediaType(V, &nv)); CHECK(r->GetCurrentMediaType(A, &pcm));
  IMFSinkWriter* w; DWORD vs, as; CHECK(MFCreateSinkWriterFromURL(out.c_str(), nullptr, nullptr, &w));
  vo->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Video); vo->SetGUID(MF_MT_SUBTYPE, MFVideoFormat_H264); vo->SetUINT32(MF_MT_AVG_BITRATE, atoi(argv[5]) * 1000);
  vo->SetUINT32(MF_MT_INTERLACE_MODE, MFVideoInterlace_Progressive); vo->SetUINT32(MF_MT_MPEG2_PROFILE, eAVEncH264VProfile_High);
  MFSetAttributeSize(vo, MF_MT_FRAME_SIZE, W, H); MFSetAttributeRatio(vo, MF_MT_FRAME_RATE, 30000, 1001); MFSetAttributeRatio(vo, MF_MT_PIXEL_ASPECT_RATIO, 1, 1);
  CHECK(w->AddStream(vo, &vs)); CHECK(w->SetInputMediaType(vs, nv, nullptr));
  ao->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Audio); ao->SetGUID(MF_MT_SUBTYPE, MFAudioFormat_AAC); ao->SetUINT32(MF_MT_AUDIO_BITS_PER_SAMPLE, 16);
  ao->SetUINT32(MF_MT_AUDIO_SAMPLES_PER_SECOND, 48000); ao->SetUINT32(MF_MT_AUDIO_NUM_CHANNELS, 2); ao->SetUINT32(MF_MT_AUDIO_AVG_BYTES_PER_SECOND, 12000);
  CHECK(w->AddStream(ao, &as)); CHECK(w->SetInputMediaType(as, pcm, nullptr));
  CHECK(w->BeginWriting());
  PROPVARIANT p; InitPropVariantFromInt64(from, &p); CHECK(r->SetCurrentPosition(GUID_NULL, p));
  LONGLONG tv = 0, ta = 0; bool ev = false, ea = false; long n = 0, k = 0;
  while (!ev || !ea) {  // keep both streams close together
    bool video = !ev && (ea || tv <= ta); DWORD f = 0; LONGLONG t = 0; IMFSample* m = nullptr;
    CHECK(r->ReadSample(video ? V : A, 0, nullptr, &f, &t, &m));
    if (f & MF_SOURCE_READERF_ENDOFSTREAM || m && t >= to) { (video ? ev : ea) = true; if (m) m->Release(); continue; }
    if (!m) continue;
    (video ? tv : ta) = t;
    if (t >= from && (!video || n++ % 2 == 0)) {
      m->SetSampleTime(t - from); if (video) m->SetSampleDuration(333667), k++;
      CHECK(w->WriteSample(video ? vs : as, m));
    }
    m->Release();
  }
  CHECK(w->Finalize());
  printf("pictures %ld\n", k);
}
