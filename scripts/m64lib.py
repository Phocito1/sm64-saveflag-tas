"""Load Mupen .m64 files as lists of u32 controller polls, and splice them."""
import pathlib
import struct

US1KEY = pathlib.Path(__file__).resolve().parents[1] / "external/movies/us-1key-2016/userfile.bin"


def load(path=US1KEY):
    raw = pathlib.Path(path).read_bytes()
    assert raw[:4] == b"M64\x1a"
    samples, start = struct.unpack_from("<IH", raw, 0x18)
    assert start == 2, "not a power-on movie"
    # The header count (samples) is 35 too small in the US 1 Key file, so use everything in the file.
    return list(struct.unpack_from(f">{(len(raw) - 0x400) // 4}I", raw, 0x400))


def headset(path=US1KEY, menu=None, menu_load=220, movie_load=161):
    """The movie with our headset menu route in front. Castle Grounds loads at poll 230 in our route and 171 in the
    movie. The join is 10 polls earlier because C-down and C-left held during the load set the camera mode."""
    from tas import Tas
    menu = menu or pathlib.Path(__file__).resolve().parents[1] / "runs/castle_headset.json"
    return Tas.load_movie(menu)[:menu_load] + load(path)[movie_load:]
