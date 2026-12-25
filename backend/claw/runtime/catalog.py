"""Brains Claw can set up by itself.

Each entry names a public Hugging Face repository, not a file URL: the exact
file names, sizes, SHA-256 checksums and licence are read from Hugging Face's
API at download time, so nothing here is guessed. A model is only offered if
the repository's own licence tag is in ALLOWED_LICENSES.

All entries are Qwen3-VL "Instruct" models (text + screenshots in one model),
which llama.cpp supports (PROJECTOR_TYPE_QWEN3VL). Sizes and memory needs are
estimates for Q4_K_M weights plus the F16 vision projector.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from claw.models.hardware import Hardware

ALLOWED_LICENSES = {"apache-2.0", "mit"}


@dataclass(frozen=True)
class CatalogEntry:
    id: str
    name: str
    edition: str
    repo: str
    model_pattern: str  # regex on file names (case-insensitive)
    mmproj_pattern: str | None
    approx_download_gb: float
    min_ram_gb: float  # system memory for CPU use
    min_vram_gb: float  # or GPU memory
    description: str
    #: Whether Claw may put this forward by itself. The Tiny brain exists so a
    #: person can find out that offline thinking runs at all without spending
    #: gigabytes; it is too weak to be anybody's actual brain, so it is offered
    #: only when chosen on purpose, never recommended - least of all to someone
    #: on a small machine, who would otherwise be handed the worst brain in the
    #: catalogue and told it was the best their computer could manage.
    recommendable: bool = True

    def as_dict(self) -> dict:
        return asdict(self)


CATALOG = [
    CatalogEntry(
        id="qwen3-0.6b",
        name="S-CLAW Tiny brain",
        edition="Tiny",
        repo="Qwen/Qwen3-0.6B-GGUF",
        model_pattern=r"q4_k_m\.gguf$",
        # Text only: no vision encoder, which is most of what makes the others
        # large. It cannot read a screenshot, and it is not meant to.
        mmproj_pattern=None,
        approx_download_gb=0.4,
        min_ram_gb=2,
        min_vram_gb=1,
        description=(
            "A 400 MB test brain: checks that thinking works on this computer "
            "before you download a bigger one. Too small for real tasks."
        ),
        recommendable=False,
    ),
    CatalogEntry(
        id="qwen3-vl-2b",
        name="S-CLAW Light brain",
        edition="Light",
        repo="Qwen/Qwen3-VL-2B-Instruct-GGUF",
        model_pattern=r"q4_k_m\.gguf$",
        mmproj_pattern=r"mmproj[^/]*f16\.gguf$",
        approx_download_gb=1.8,
        min_ram_gb=4,
        min_vram_gb=2,
        description="For computers with 4 GB of memory. The fastest and the least capable.",
    ),
    CatalogEntry(
        id="qwen3-vl-4b",
        name="S-CLAW Standard brain",
        edition="Standard",
        repo="Qwen/Qwen3-VL-4B-Instruct-GGUF",
        model_pattern=r"q4_k_m\.gguf$",
        mmproj_pattern=r"mmproj[^/]*f16\.gguf$",
        approx_download_gb=3.3,
        min_ram_gb=8,
        min_vram_gb=4,
        description="For everyday laptops with 8 GB of memory or more. Reads screenshots.",
    ),
    CatalogEntry(
        id="qwen3-vl-8b",
        name="S-CLAW Pro brain",
        edition="Pro",
        repo="Qwen/Qwen3-VL-8B-Instruct-GGUF",
        model_pattern=r"q4_k_m\.gguf$",
        mmproj_pattern=r"mmproj[^/]*f16\.gguf$",
        approx_download_gb=6.2,
        min_ram_gb=14,
        min_vram_gb=8,
        description="Smarter and slower. For computers with 16 GB of memory or a graphics card with 8 GB.",
    ),
]


def get(entry_id: str) -> CatalogEntry | None:
    return next((e for e in CATALOG if e.id == entry_id), None)


def fits(entry: CatalogEntry, hw: Hardware) -> bool:
    if hw.gpu_vram_gb is not None and hw.gpu_vram_gb >= entry.min_vram_gb:
        return True
    # Windows reports an "8 GB" laptop as ~7.7–7.9 GB after reserved memory, so allow half a GB.
    return (hw.total_ram_gb if hw.total_ram_gb is not None else 8.0) + 0.5 >= entry.min_ram_gb


def recommended(hw: Hardware) -> CatalogEntry:
    """The largest brain that fits; the smallest one if nothing clearly fits.

    Without a graphics card big enough for it, Pro (8B) is not recommended even when the
    memory fits: on a laptop processor each reply takes minutes, which feels broken.
    Anyone can still choose it.
    """
    choosable = [e for e in CATALOG if e.recommendable]
    # Two real cores and no graphics card (a budget laptop): measured 25 Dec, the Standard brain
    # took 30-60 s per request there and the Light brain 15-27 s, both finishing every request of
    # the speed trial. Speed is what such a laptop needs first, so Light is offered; anyone can
    # still choose Standard.
    weak_cpu = not hw.gpu_vram_gb and (getattr(hw, "physical_cores", None) or hw.cpu_cores) <= 2
    fitting = [e for e in choosable if fits(e, hw)
               and not (e.min_vram_gb >= 8 and (hw.gpu_vram_gb or 0) < e.min_vram_gb and (hw.total_ram_gb or 0) < 32)
               and not (weak_cpu and e.min_ram_gb > 4)]
    if fitting:
        return max(fitting, key=lambda e: e.min_ram_gb)
    return min(choosable, key=lambda e: e.min_ram_gb)
