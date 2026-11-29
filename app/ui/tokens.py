"""Design tokens — the single source of truth for colour, type, spacing and radius.

Every widget and the generated stylesheet read from here; no screen defines its own colours.
"""
from dataclasses import dataclass

# Brand
PRIMARY = "#6366F1"
ACCENT = "#8B5CF6"
SUCCESS = "#10B981"
DARK_SURFACE = "#0F172A"

# Spacing scale (px) and radii
SP = {"xxs": 4, "xs": 8, "sm": 12, "md": 16, "lg": 24, "xl": 32}
RADIUS = {"sm": 8, "md": 10, "lg": 14, "pill": 999}

FONT_LATIN = "Inter"
FONT_ARABIC = "IBM Plex Sans Arabic"
FONT_FALLBACK = "Segoe UI"

# Type scale (pt)
TYPE = {"caption": 8.5, "small": 9, "body": 10, "label": 10, "h3": 11.5, "h2": 14, "h1": 18, "display": 22}


@dataclass(frozen=True)
class Palette:
    name: str
    bg: str            # window background
    surface: str       # cards
    surface_2: str     # raised / hover rows / inputs
    sidebar: str
    sidebar_text: str
    sidebar_muted: str
    sidebar_hover: str
    border: str
    border_strong: str
    text: str
    muted: str
    subtle: str
    primary: str
    primary_hover: str
    primary_soft: str
    primary_text: str  # text on primary
    accent: str
    accent_soft: str
    success: str
    success_soft: str
    warning: str
    warning_soft: str
    danger: str
    danger_hover: str
    danger_soft: str
    track: str
    shadow: str        # rgba for drop shadows
    skeleton: str
    skeleton_hi: str


LIGHT = Palette(
    name="light",
    bg="#F6F7FB", surface="#FFFFFF", surface_2="#F8FAFC",
    sidebar=DARK_SURFACE, sidebar_text="#E2E8F0", sidebar_muted="#94A3B8", sidebar_hover="#1E293B",
    border="#E6E8F0", border_strong="#CBD5E1",
    text="#0F172A", muted="#64748B", subtle="#94A3B8",
    primary=PRIMARY, primary_hover="#4F46E5", primary_soft="#EEF0FF", primary_text="#FFFFFF",
    accent=ACCENT, accent_soft="#F3EEFF",
    success=SUCCESS, success_soft="#E7F8F1",
    warning="#D97706", warning_soft="#FFF6E5",
    danger="#E11D48", danger_hover="#BE123C", danger_soft="#FFEEF2",
    track="#ECEEF5", shadow="rgba(15, 23, 42, 0.08)",
    skeleton="#EEF0F5", skeleton_hi="#F8F9FC",
)

DARK = Palette(
    name="dark",
    bg="#0B1120", surface="#111827", surface_2="#172033",
    sidebar="#0A0F1C", sidebar_text="#E2E8F0", sidebar_muted="#8492A8", sidebar_hover="#172033",
    border="#1F2A3D", border_strong="#334155",
    text="#E5E7EB", muted="#94A3B8", subtle="#64748B",
    primary="#818CF8", primary_hover="#6366F1", primary_soft="#1E1F45", primary_text="#0B1120",
    accent="#A78BFA", accent_soft="#251C45",
    success="#34D399", success_soft="#0F2E26",
    warning="#FBBF24", warning_soft="#2E2410",
    danger="#FB7185", danger_hover="#F43F5E", danger_soft="#3A1520",
    track="#1E293B", shadow="rgba(0, 0, 0, 0.35)",
    skeleton="#1A2333", skeleton_hi="#222D40",
)
