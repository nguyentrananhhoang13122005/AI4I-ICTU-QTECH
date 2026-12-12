import re
import unicodedata

try:
    from pyvi import ViTokenizer
except ImportError:
    ViTokenizer = None

# Preserve technical codes/protocols as single intact tokens for BM25
TECH_TOKEN_RE = re.compile(
    r"\b(?:"
    r"10BASE-[TF]|10BASE[25]|100BASE-(?:TX|T4|FX)|"
    r"RS-?232C?|RS-?422|RS-?485(?:IS)?|"
    r"PROFIBUS-(?:FMS|DP|PA)|DP-V[012]|"
    r"CSMA/CD|CSMA/CA|TCP/IP|ISO/OSI|ISO/IEC|EIA/TIA|"
    r"IEC\s*61131-?5|IEC\s*1158-?2|IEC\s*61158|IEEE\s*802\.\d+[a-z]?|"
    r"AS-i|CANopen|DeviceNet|Modbus\s*Plus|INTERBUS(?:-Loop)?|"
    r"Foundation\s*Fieldbus|High\s*Speed\s*Ethernet|Industrial\s*Ethernet|"
    r"4B5B|NRZ|RZ|AFP|APM|FSK|TDMA|FDL|FMS|PMS|MMS|HDLC|UART|VFD|VMD|VCR|LAS|BEB|MTBF|CRC|LRC|DXB|FDE|FISCO|OPC|DCOM|COM|"
    r"EEx\s*(?:ia/ib|ia|ib|d)|DB-?(?:9|25)|"
    r"\d+(?:[.,]\d+)?\s*(?:kbit/s|Mbit/s|Gbit/s|bit/s|kbps|Mbps|kBd|µs|us|ms|mA|kΩ|Ω|pF|V|m|km)"
    r")\b",
    re.IGNORECASE,
)

def normalize_nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text or "")

def tokenize_for_bm25(text: str) -> list[str]:
    """Vietnamese word segmentation + intact technical code tokens."""
    text = normalize_nfc(text)
    # Extract intact technical tokens first
    tech_tokens = [re.sub(r"\s+", "_", m.group(0).lower()) for m in TECH_TOKEN_RE.finditer(text)]

    # Segment Vietnamese text
    if ViTokenizer is not None:
        seg = ViTokenizer.tokenize(text)
    else:
        seg = text

    # Keep alphanumeric + Vietnamese letters + underscore
    words = re.findall(r"[0-9a-zA-ZÀ-ỹ_]+", seg.lower())
    # Combine and preserve exact technical tokens (weighted by inclusion)
    return words + tech_tokens
