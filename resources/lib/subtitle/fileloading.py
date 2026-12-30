from contextlib import closing
import xbmcvfs
import xbmcgui
import chardet
import xbmcaddon

ADDON = xbmcaddon.Addon()
__addon__     = xbmcaddon.Addon()
_  = __addon__.getLocalizedString


def decode_subtitle(data):
    # Newlines in UTF-16/32 aren't single bytes. Keep those files intact.
    if b"\x00" not in data:
        mixed = decode_mixed_lines(data)
        if mixed:
            return mixed
    encoding = chardet.detect(data)["encoding"]
    return data.decode(encoding).split("\n"), encoding


def decode_mixed_lines(data):
    # Only guess the encoding of lines that couldn't be read as UTF-8.
    lines = data.split(b"\n")
    legacy = {}
    has_utf8 = False
    for index, line in enumerate(lines):
        try:
            lines[index] = line.decode("utf-8")
            if len(lines[index]) < len(line):  # a multibyte character
                has_utf8 = True
        except UnicodeDecodeError:
            legacy[index] = line

    if not has_utf8 or not legacy:
        return None
    encoding = chardet.detect(b"\n".join(legacy.values()))["encoding"]
    if encoding not in ("ISO-8859-1", "ISO-8859-9", "Windows-1252", "Windows-1254"):
        return None
    for index, line in legacy.items():
        lines[index] = line.decode(encoding)
    return lines, "utf-8 + " + encoding


class FileLoader:
    def __init__(self, filename):
        self.filename = filename
        self.encodingfound = None
        self.subtitlefile = None

    def standard_reader(self, filename):
        with closing(xbmcvfs.File(filename)) as file:
            lines = file.read().split("\n")
        return lines, "utf-8"

    def chardet_reader(self, filename):
        with closing(xbmcvfs.File(filename)) as file:
            with closing(xbmcgui.DialogProgress()) as encoding_progress:
                encoding_progress.create(_(35034), _(35035))
                return decode_subtitle(bytes(file.readBytes()))

    def read_with_replaced_errors(self, filename):
        with closing(xbmcvfs.File(filename)) as file:
            byte_string = bytes(file.readBytes())
            text_string = byte_string.decode("utf-8", errors="replace")
            return text_string.split("\n"), None

    def read_file_sequence(self):
        options = [self.standard_reader,
                   self.chardet_reader,
                   self.read_with_replaced_errors]
        for read in options:
            try:
                sub, encodingfound = read(self.filename)
                return sub, encodingfound
            except:
                continue
        return None

    def read_file(self):
        self.subtitlefile, self.encodingfound = self.read_file_sequence()
