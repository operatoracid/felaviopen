#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
================================================================================
FELA OPEN 1.0 (v1.1.8) - AI Kinetic Subtitles & Behind-Subject Studio
for DaVinci Resolve Studio
================================================================================

Features:
  - Whole Timeline / Cut Timeline Mode ("Caly Timeline"): transcribe and
    generate animated subtitles simultaneously across ALL cut clips on the
    entire timeline at once (Auto A1/V1, V1 clips, All Audio tracks, or
    Single Clip under playhead)
  - Cached multi-clip PyAV audio decoder (each source file is decoded once even
    across dozens of jump-cuts!) for fast whole-timeline Whisper transcription
  - Visual Preset Gallery (24 curated styles across 4 categories including
    dedicated Karaoke Box presets with jumping colored highlight rectangles!)
  - Live Visual Style Preview banner that renders your actual editor line in
    real time as you change presets, fonts, colors, layouts, or sliders
  - Subtitle Readability Timing: Hold Time (+0.00s..+2.00s gap extension),
    Minimum Duration (0.20s..2.50s), and live Max Words auto-regrouping
  - 100% Offline AI Word-Level Transcription (faster-whisper + PyAV, no ffmpeg.exe)
  - True Mixed-Size Kinetic Typography in native Fusion Text+ (HERO / normal / small)
  - Full Spacing Control: Line Spacing (55%-180%) & Word Spacing (0%-200%) sliders
  - 7 Word Layout Modes: Auto Wrap, Side-by-Side (1 Line), Stacked (Vertical),
    Random Words Scatter, Random Phrase Jump, Staircase Cascade, and Hero Giant Line
  - Safe-Frame Layout Engine (16:9 Horizontal, 9:16 Reels/TikTok, 9:16 Pillarbox, 4:5)
  - Trendy Creator Fonts + Weight Selector (Regular, SemiBold, Bold, ExtraBold, Black)
  - Zero-Offline RGBA PNG-in-MOV Carrier + Native MediaOut ImportFusionComp()
  - 13 Smooth Animations (Pop-In, Slide Up, Karaoke, Karaoke Box, Typewriter, Slam...)
  - Behind-Subject Text (V3): Studio Magic Mask Layer OR Full Auto AI Cutout
    for both single clips and multi-clip cut timelines
    (supports both MediaPipe Tasks API 0.10.30+/1.x and legacy mp.solutions)

INSTALLATION:
  Copy ONLY this file into DaVinci Resolve's Utility Scripts folder:
  - Windows: %APPDATA%/Blackmagic Design/DaVinci Resolve/Support/Fusion/Scripts/Utility/
  - macOS:   ~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility/
  - Linux:   ~/.local/share/DaVinciResolve/Fusion/Scripts/Utility/

  Launch in DaVinci Resolve Studio:
  Workspace -> Scripts -> Utility -> FelaOpen
================================================================================
"""

from fractions import Fraction
import json
import math
import os
import platform
import random
import re
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
import zlib


# ==============================================================================
# 1. CONSTANTS, VISUAL PRESET GALLERY (24 STYLES), COLORS, FONTS & STATE
# ==============================================================================

APP_NAME = "Fela Open 1.0 (AI Kinetic Subtitles)"
APP_VERSION = "1.1.11"
WIN_ID = "FelaOpenStudioWin"

HERO_SLOTS = [
    ("HERO 1 (*slowo*)", 1),
    ("HERO 2 (**slowo**)", 2),
    ("HERO 3 (***slowo***)", 3),
]

AUTO_HERO_MODES = [
    ("Tylko HERO 1 (Klasyczny)", "hero1_only"),
    ("Auto Mix: H1 / H2 / H3 (Inteligentnie)", "smart_123"),
    ("Auto Cykl: H1 -> H2 -> H3", "cycle_123"),
    ("Auto Losowo: H1 / H2 / H3", "random_123"),
    ("Auto Mix H1-3 + Losowa ~Ramka~", "smart_123_hollow"),
]

HOLLOW_MODES = [
    ("Wypelnione (Normalne)", "off"),
    ("Sama ramka - WSZYSTKO", "all"),
    ("Sama ramka - TYLKO HERO (1/2/3)", "hero_only"),
    ("Sama ramka - TYLKO ZWYKLE", "base_only"),
    ("Sama ramka - TYLKO HERO 2 i 3", "hero23"),
]

TIMELINE_SCOPES = [
    ("Caly Timeline (Auto: A1 / V1 - wszystkie ciecia)", "timeline_auto"),
    ("Caly Timeline (wszystkie klipy V1)", "timeline_v1"),
    ("Caly Timeline (wszystkie sciezki Audio)", "timeline_all_audio"),
    ("Tylko Aktywny Klip (pod glowica)", "single_clip"),
]

CASE_MODES = [
    "Tylko HERO z DUZEJ",
    "WSZYSTKIE Z DUZEJ (ALL CAPS)",
    "Jak w tekscie (Original)",
    "wszystkie z malej (lowercase)",
]

LANGUAGES = [
    ("Polski (pl)", "pl"),
    ("English (en)", "en"),
    ("Auto Detect", None),
    ("Deutsch (de)", "de"),
    ("Espanol (es)", "es"),
    ("Francais (fr)", "fr"),
    ("Ukrainski (uk)", "uk"),
]

WHISPER_MODELS = [
    ("small (Fast Polish - Recommended)", "small"),
    ("medium (High Accuracy Polish)", "medium"),
    ("large-v3-turbo (Ultra Polish - GPU)", "large-v3-turbo"),
    ("base (Very Fast Draft)", "base"),
    ("tiny (Instant Test)", "tiny"),
]

DEVICES = [
    ("Auto (CUDA if available, else CPU)", "auto"),
    ("CPU Only (int8 - Safe)", "cpu"),
    ("NVIDIA GPU (cuda float16)", "cuda"),
]

ANIMATION_STYLES = [
    "Pop-In Bounce (Fela Classic)",
    "Smooth Slide Up + Fade",
    "Karaoke Active Highlight",
    "Kinetic Tilt + Pop",
    "Minimal Fade In",
    "Static Clean (No Anim)",
    "Typewriter (Maszyna do pisania)",
    "Typewriter Fast + Hero Pop",
    "Word Slam (Mocne Uderzenie)",
    "Blur Reveal (Kinowe Rozmycie)",
    "Glitch Flicker (Cyber Migotanie)",
    "Word-by-Word Cut (Ostre Wejscie)",
    "Karaoke Box (Przeskakujacy Prostokat)",
    "Naplyw z Prawej (z krawedzi ekranu)",
    "Naplyw z Lewej (z krawedzi ekranu)",
    "Naplyw Naprzemiennie (Prawo / Lewo)",
    "Krotki Wjazd z Prawej + Fade",
    "Wjazd z Gory + Fade",
]

LAYOUT_MODES = [
    ("Auto (Obok siebie + zawijanie)", "inline_wrap"),
    ("Jedne obok drugich (1 linia)", "single_line"),
    ("Jedne pod drugimi (Pionowo)", "stacked"),
    ("Randomowo na ekranie (Kazde slowo)", "random_words"),
    ("Randomowo na ekranie (Cala fraza)", "random_phrase"),
    ("Schodkowo (Kaskada Fela)", "staircase"),
    ("Hero osobna linia (Reels Giant)", "hero_break"),
]

POSITION_PRESETS = [
    ("Bottom Third (16:9 YouTube)", 50, 18, False),
    ("Center Cinema (Behind Subject)", 50, 50, False),
    ("Upper Third (Behind Head)", 50, 74, False),
    ("Reels / TikTok Safe Lower", 50, 28, False),
    ("Reels / TikTok Center", 50, 48, False),
    ("Dynamic Left / Right Alternate", 50, 32, True),
]

FRAME_MODES = [
    ("Auto (wg osi czasu)", "auto"),
    ("Poziomy 16:9 (YouTube Safe)", "horiz_16_9"),
    ("Pionowy 9:16 (Reels / TikTok Safe)", "vert_9_16"),
    ("Pionowy 9:16 w osi 16:9 (Pillarbox)", "vert_in_16_9"),
    ("Pionowy 4:5 (Instagram Feed)", "feed_4_5"),
    ("Waski Srodek 60% (Talking Head)", "narrow_center"),
]

FONT_FAMILIES = [
    "Montserrat",
    "Poppins",
    "Inter",
    "Bebas Neue",
    "Oswald",
    "Anton",
    "Rubik",
    "Plus Jakarta Sans",
    "Outfit",
    "Space Grotesk",
    "Bricolage Grotesque",
    "Syne",
    "DM Sans",
    "Sora",
    "Archivo Black",
    "Playfair Display",
    "Cinzel",
    "Bangers",
    "The Bold Font",
    "Komika Axis",
    "Lato",
    "Roboto",
    "Segoe UI",
    "Arial",
    "Arial Black",
    "Impact",
    "Trebuchet MS",
    "Verdana",
    "Georgia",
    "Times New Roman",
    "Tahoma",
    "Calibri",
    "Consolas",
]

FONT_STYLES = [
    "Regular",
    "Light",
    "Medium",
    "SemiBold",
    "Bold",
    "ExtraBold",
    "Black",
    "Italic",
    "Bold Italic",
    "ExtraBold Italic",
]

STYLE_FALLBACKS = {
    "Regular": ["Regular", "Book", "Normal", "Medium"],
    "Light": ["Light", "ExtraLight", "Thin", "Regular"],
    "Medium": ["Medium", "Regular", "SemiBold"],
    "SemiBold": ["SemiBold", "Semi Bold", "Semibold", "DemiBold", "Demi Bold", "Medium", "Bold", "Regular"],
    "Bold": ["Bold", "SemiBold", "Heavy", "Black", "Regular"],
    "ExtraBold": ["ExtraBold", "Extra Bold", "UltraBold", "Ultra Bold", "Heavy", "Black", "Bold", "Regular"],
    "Black": ["Black", "Heavy", "Ultra", "ExtraBold", "Extra Bold", "Bold", "Regular"],
    "Italic": ["Italic", "Oblique", "Regular"],
    "Bold Italic": ["Bold Italic", "BoldItalic", "SemiBold Italic", "Bold", "Italic", "Regular"],
    "ExtraBold Italic": [
        "ExtraBold Italic", "Extra Bold Italic", "Black Italic", "Heavy Italic",
        "Bold Italic", "ExtraBold", "Black", "Bold", "Italic", "Regular",
    ],
}

COLOR_SWATCHES = [
    ("Amber Gold", [1.00, 0.78, 0.16]),
    ("Pure White", [1.00, 1.00, 1.00]),
    ("Warm Cream", [0.97, 0.92, 0.78]),
    ("Electric Green", [0.22, 0.95, 0.45]),
    ("Neon Cyan", [0.08, 0.88, 1.00]),
    ("Cinema Red/Orange", [1.00, 0.34, 0.20]),
    ("Hot Magenta", [1.00, 0.22, 0.65]),
    ("Soft Sky Blue", [0.45, 0.78, 1.00]),
    ("Bright Yellow", [1.00, 0.95, 0.15]),
    ("Royal Purple", [0.68, 0.38, 1.00]),
    ("Dark Charcoal", [0.10, 0.10, 0.12]),
    ("Reels Rose Pink", [0.95, 0.36, 0.56]),
    ("CapCut Red", [0.92, 0.13, 0.15]),
    ("Royal Blue", [0.10, 0.42, 0.96]),
    ("Deep Emerald", [0.09, 0.66, 0.32]),
    ("Warm Orange", [0.94, 0.44, 0.08]),
]

BEHIND_MODES = [
    "Off (Standard V2 Overlay)",
    "Studio Magic Mask Layer (V3 - 1 Click)",
    "Full Auto AI Cutout (V3 MediaPipe Matte)",
]

GALLERY_CATEGORIES = [
    ("Rolek & IG", "reels"),
    ("Energetyczne", "energy"),
    ("Kinowe", "cinema"),
    ("Karaoke Box", "kbox"),
]

# 24 Visual Presets (6 per category)
PRESET_NAMES = [
    # --- Category 0: Rolek & IG ---
    "Typewriter Story (Domyslny)",
    "Reels Giant Behind Head (Pink)",
    "Naglowek Reklamowy (IG)",
    "Kursywa + Czerwien (Rolki)",
    "Swobodny Uklad (Fela Mixed)",
    "Blok Wersalikow (Viral Yellow)",
    # --- Category 1: Energetyczne ---
    "Dynamiczne Wejscie (Blue)",
    "Viral Punch (Word Slam)",
    "Hype Hit (Tlo Hero)",
    "Karaoke Active Pop (Green)",
    "Glitch Storm (Cyber)",
    "Bouncy Schodki (Kaskada)",
    # --- Category 2: Kinowe & Tekst ---
    "Cinematic Glide (Clean)",
    "Editorial Calm (Serif + Sans)",
    "Depth Focus (Blur Reveal)",
    "Behind Subject GIANT",
    "Dokument Clean (YouTube)",
    "Tech Neon (Inter Fast)",
    # --- Category 3: Karaoke Box (Jumping Rectangle) ---
    "Ring Box Red (CapCut)",
    "Karaoke Box Blue (Sport)",
    "Karaoke Box Green (Viral)",
    "Karaoke Box Orange (Podcast)",
    "Karaoke Box Purple (Reels)",
    "Karaoke Box Magenta (Hype)",
]

BUILTIN_PRESETS = {
    # ==================== CATEGORY: ROLEK & IG ====================
    "Typewriter Story (Domyslny)": {
        "category": "reels",
        "subtitle": "Maszyna do pisania (Twoj domyslny)",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Montserrat','Arial'; font-size:8pt; font-weight:800; color:#e4e4e7;\">TO JEST TWOJA</span><br/>"
            "<span style=\"font-family:'Montserrat','Arial'; font-size:15pt; font-weight:900; color:#ffffff;\">HISTORIA_</span>"
            "</div>"
        ),
        "anim_idx": 6, "layout_mode_idx": 0, "pos_preset_idx": 0, "pos_x": 50, "pos_y": 18,
        "base_font": "Montserrat", "base_style": "ExtraBold",
        "hero_font": "Montserrat", "hero_style": "ExtraBold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 1.00, 1.00],
        "mixed_sizing": True, "uppercase_hero": False, "uppercase_all": True, "box_hero": False,
        "global_scale": 96, "hero_boost": 130, "small_scale": 82, "max_words": 4,
        "outline": 25, "shadow": 65, "line_spacing": 100, "word_spacing": 100,
    },
    "Reels Giant Behind Head (Pink)": {
        "category": "reels",
        "subtitle": "Hero osobna linia + za glowa",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Montserrat','Arial'; font-size:8pt; font-weight:800; color:#ffffff;\">KTORE TERAZ</span><br/>"
            "<span style=\"font-family:'Montserrat','Arial Black','Arial'; font-size:18pt; font-weight:900; color:#f25c8f;\">WIDZISZ</span>"
            "</div>"
        ),
        "anim_idx": 0, "layout_mode_idx": 6, "pos_preset_idx": 2, "pos_x": 50, "pos_y": 76,
        "base_font": "Montserrat", "base_style": "ExtraBold",
        "hero_font": "Montserrat", "hero_style": "Black",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [0.95, 0.36, 0.56],
        "mixed_sizing": True, "uppercase_hero": False, "uppercase_all": True, "box_hero": False,
        "global_scale": 112, "hero_boost": 255, "small_scale": 92, "max_words": 3,
        "outline": 0, "shadow": 40, "line_spacing": 80, "word_spacing": 88,
    },
    "Naglowek Reklamowy (IG)": {
        "category": "reels",
        "subtitle": "Ciasny naglowek reklamowy",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Montserrat','Arial'; font-size:7pt; font-weight:700; color:#d4d4d8;\">TO NAJSZYBSZY</span><br/>"
            "<span style=\"font-family:'Montserrat','Arial Black','Arial'; font-size:16pt; font-weight:900; color:#ffffff;\">SPOSOB</span>"
            "</div>"
        ),
        "anim_idx": 0, "layout_mode_idx": 6, "pos_preset_idx": 3, "pos_x": 50, "pos_y": 28,
        "base_font": "Montserrat", "base_style": "SemiBold",
        "hero_font": "Montserrat", "hero_style": "Black",
        "base_color": [0.97, 0.92, 0.78], "hero_color": [1.00, 1.00, 1.00],
        "mixed_sizing": True, "uppercase_hero": False, "uppercase_all": True, "box_hero": False,
        "global_scale": 102, "hero_boost": 195, "small_scale": 78, "max_words": 3,
        "outline": 35, "shadow": 70, "line_spacing": 84, "word_spacing": 92,
    },
    "Kursywa + Czerwien (Rolki)": {
        "category": "reels",
        "subtitle": "Bialy + czerwona kursywa",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Georgia','Times New Roman'; font-size:11pt; font-style:italic; color:#e4e4e7;\">z </span>"
            "<span style=\"font-family:'Georgia','Times New Roman'; font-size:15pt; font-weight:700; font-style:italic; color:#ff5733;\">lepszych</span>"
            "</div>"
        ),
        "anim_idx": 1, "layout_mode_idx": 0, "pos_preset_idx": 4, "pos_x": 50, "pos_y": 46,
        "base_font": "Georgia", "base_style": "Italic",
        "hero_font": "Georgia", "hero_style": "Bold Italic",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 0.34, 0.20],
        "mixed_sizing": True, "uppercase_hero": False, "uppercase_all": False, "box_hero": False,
        "global_scale": 108, "hero_boost": 145, "small_scale": 82, "max_words": 3,
        "outline": 25, "shadow": 70, "line_spacing": 94, "word_spacing": 96,
    },
    "Swobodny Uklad (Fela Mixed)": {
        "category": "reels",
        "subtitle": "Duze zlote HERO + male slowa",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Segoe UI','Arial'; font-size:8pt; color:#d4d4d8;\">mozliwie</span><br/>"
            "<span style=\"font-family:'Arial Black','Arial'; font-size:16pt; font-weight:900; color:#ffc729;\">DUZO</span>"
            "</div>"
        ),
        "anim_idx": 0, "layout_mode_idx": 0, "pos_preset_idx": 0, "pos_x": 50, "pos_y": 20,
        "base_font": "Segoe UI", "base_style": "Regular",
        "hero_font": "Arial", "hero_style": "Bold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 0.78, 0.16],
        "mixed_sizing": True, "uppercase_hero": True, "uppercase_all": False, "box_hero": False,
        "global_scale": 102, "hero_boost": 165, "small_scale": 72, "max_words": 4,
        "outline": 45, "shadow": 65, "line_spacing": 94, "word_spacing": 96,
    },
    "Blok Wersalikow (Viral Yellow)": {
        "category": "reels",
        "subtitle": "Viralowy blok wersalikow",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Montserrat','Arial'; font-size:9pt; font-weight:800; color:#ffffff;\">TWOJE</span><br/>"
            "<span style=\"font-family:'Montserrat','Arial Black','Arial'; font-size:16pt; font-weight:900; color:#fff226;\">ROLKI</span>"
            "</div>"
        ),
        "anim_idx": 0, "layout_mode_idx": 6, "pos_preset_idx": 3, "pos_x": 50, "pos_y": 28,
        "base_font": "Montserrat", "base_style": "Bold",
        "hero_font": "Montserrat", "hero_style": "ExtraBold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 0.95, 0.15],
        "mixed_sizing": True, "uppercase_hero": True, "uppercase_all": True, "box_hero": False,
        "global_scale": 112, "hero_boost": 160, "small_scale": 78, "max_words": 3,
        "outline": 60, "shadow": 75, "line_spacing": 86, "word_spacing": 92,
    },

    # ==================== CATEGORY: ENERGETYCZNE ====================
    "Dynamiczne Wejscie (Blue)": {
        "category": "energy",
        "subtitle": "Slide Up + elektryczny blekit",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Montserrat','Arial'; font-size:10pt; font-weight:800; color:#ffffff;\">DYNAMICZNE</span><br/>"
            "<span style=\"font-family:'Montserrat','Arial Black','Arial'; font-size:13pt; font-weight:900; color:#38bdf8;\">WEJSCIE</span>"
            "</div>"
        ),
        "anim_idx": 1, "layout_mode_idx": 6, "pos_preset_idx": 4, "pos_x": 50, "pos_y": 46,
        "base_font": "Montserrat", "base_style": "Bold",
        "hero_font": "Montserrat", "hero_style": "ExtraBold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [0.45, 0.78, 1.00],
        "mixed_sizing": True, "uppercase_hero": True, "uppercase_all": True, "box_hero": False,
        "global_scale": 110, "hero_boost": 150, "small_scale": 80, "max_words": 3,
        "outline": 45, "shadow": 70, "line_spacing": 90, "word_spacing": 95,
    },
    "Viral Punch (Word Slam)": {
        "category": "energy",
        "subtitle": "Mocne uderzenie z gory",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Impact','Arial Black','Arial'; font-size:18pt; font-weight:900; color:#ffffff;\">PUNCH!</span>"
            "</div>"
        ),
        "anim_idx": 8, "layout_mode_idx": 2, "pos_preset_idx": 4, "pos_x": 50, "pos_y": 48,
        "base_font": "Impact", "base_style": "Regular",
        "hero_font": "Impact", "hero_style": "Regular",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 0.95, 0.15],
        "mixed_sizing": True, "uppercase_hero": True, "uppercase_all": True, "box_hero": False,
        "global_scale": 124, "hero_boost": 160, "small_scale": 82, "max_words": 2,
        "outline": 65, "shadow": 80, "line_spacing": 86, "word_spacing": 90,
    },
    "Hype Hit (Tlo Hero)": {
        "category": "energy",
        "subtitle": "Ciemne tlo pod HERO + Cyan",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Montserrat','Arial'; font-size:13pt; font-weight:900; color:#14e0ff; background-color:#0b1929;\">&nbsp;HYPE HIT&nbsp;</span>"
            "</div>"
        ),
        "anim_idx": 0, "layout_mode_idx": 0, "pos_preset_idx": 3, "pos_x": 50, "pos_y": 30,
        "base_font": "Poppins", "base_style": "SemiBold",
        "hero_font": "Montserrat", "hero_style": "ExtraBold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [0.08, 0.88, 1.00],
        "mixed_sizing": True, "uppercase_hero": True, "uppercase_all": True, "box_hero": True,
        "global_scale": 108, "hero_boost": 150, "small_scale": 78, "max_words": 3,
        "outline": 30, "shadow": 75, "line_spacing": 98, "word_spacing": 105,
    },
    "Karaoke Active Pop (Green)": {
        "category": "energy",
        "subtitle": "Aktywne podswietlenie slow",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Arial'; font-size:9pt; font-weight:700; color:#a1a1aa;\">MOWISZ </span>"
            "<span style=\"font-family:'Arial Black','Arial'; font-size:14pt; font-weight:900; color:#38f273; background-color:#0f1712;\">&nbsp;TERAZ&nbsp;</span>"
            "</div>"
        ),
        "anim_idx": 2, "layout_mode_idx": 0, "pos_preset_idx": 3, "pos_x": 50, "pos_y": 28,
        "base_font": "Arial", "base_style": "Bold",
        "hero_font": "Impact", "hero_style": "Regular",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [0.22, 0.95, 0.45],
        "mixed_sizing": True, "uppercase_hero": True, "uppercase_all": True, "box_hero": True,
        "global_scale": 115, "hero_boost": 145, "small_scale": 78, "max_words": 3,
        "outline": 65, "shadow": 75, "line_spacing": 98, "word_spacing": 100,
    },
    "Glitch Storm (Cyber)": {
        "category": "energy",
        "subtitle": "Cyber migotanie + Magenta",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Consolas','Courier New'; font-size:15pt; font-weight:900; color:#ff38a6;\">GLITCH</span><br/>"
            "<span style=\"font-family:'Consolas','Courier New'; font-size:8pt; font-weight:700; color:#14e0ff;\">CYBER STORM</span>"
            "</div>"
        ),
        "anim_idx": 10, "layout_mode_idx": 0, "pos_preset_idx": 4, "pos_x": 50, "pos_y": 46,
        "base_font": "Trebuchet MS", "base_style": "Bold",
        "hero_font": "Impact", "hero_style": "Regular",
        "base_color": [0.08, 0.88, 1.00], "hero_color": [1.00, 0.22, 0.65],
        "mixed_sizing": True, "uppercase_hero": True, "uppercase_all": True, "box_hero": False,
        "global_scale": 114, "hero_boost": 165, "small_scale": 74, "max_words": 3,
        "outline": 55, "shadow": 80, "line_spacing": 92, "word_spacing": 95,
    },
    "Bouncy Schodki (Kaskada)": {
        "category": "energy",
        "subtitle": "Przechyl + schodkowa kaskada",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Montserrat','Arial'; font-size:9pt; font-weight:700; color:#ffffff;\">KROK&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</span><br/>"
            "<span style=\"font-family:'Montserrat','Arial Black','Arial'; font-size:14pt; font-weight:900; color:#ff5733;\">&nbsp;&nbsp;&nbsp;&nbsp;PO KROKU!</span>"
            "</div>"
        ),
        "anim_idx": 3, "layout_mode_idx": 5, "pos_preset_idx": 4, "pos_x": 50, "pos_y": 46,
        "base_font": "Montserrat", "base_style": "Bold",
        "hero_font": "Montserrat", "hero_style": "ExtraBold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 0.34, 0.20],
        "mixed_sizing": True, "uppercase_hero": True, "uppercase_all": True, "box_hero": False,
        "global_scale": 108, "hero_boost": 155, "small_scale": 76, "max_words": 3,
        "outline": 45, "shadow": 70, "line_spacing": 92, "word_spacing": 95,
    },

    # ==================== CATEGORY: KINOWE & TEKST ====================
    "Cinematic Glide (Clean)": {
        "category": "cinema",
        "subtitle": "Plywajace wejscie kinowe",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Segoe UI','Arial'; font-size:13pt; font-weight:400; color:#f7ebd0;\">Cinematic</span>"
            "</div>"
        ),
        "anim_idx": 1, "layout_mode_idx": 0, "pos_preset_idx": 0, "pos_x": 50, "pos_y": 18,
        "base_font": "Segoe UI", "base_style": "Light",
        "hero_font": "Segoe UI", "hero_style": "SemiBold",
        "base_color": [0.97, 0.92, 0.78], "hero_color": [1.00, 1.00, 1.00],
        "mixed_sizing": True, "uppercase_hero": False, "uppercase_all": False, "box_hero": False,
        "global_scale": 96, "hero_boost": 122, "small_scale": 88, "max_words": 5,
        "outline": 15, "shadow": 65, "line_spacing": 104, "word_spacing": 100,
    },
    "Editorial Calm (Serif + Sans)": {
        "category": "cinema",
        "subtitle": "Kursywa szeryfowa + Bold",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Playfair Display','Georgia'; font-size:14pt; font-style:italic; color:#f7ebd0;\">Editorial </span>"
            "<span style=\"font-family:'Montserrat','Arial'; font-size:11pt; font-weight:800; color:#ffffff;\">CALM</span>"
            "</div>"
        ),
        "anim_idx": 4, "layout_mode_idx": 0, "pos_preset_idx": 1, "pos_x": 50, "pos_y": 46,
        "base_font": "Playfair Display", "base_style": "Italic",
        "hero_font": "Montserrat", "hero_style": "ExtraBold",
        "base_color": [0.97, 0.92, 0.78], "hero_color": [1.00, 1.00, 1.00],
        "mixed_sizing": True, "uppercase_hero": True, "uppercase_all": False, "box_hero": False,
        "global_scale": 105, "hero_boost": 140, "small_scale": 80, "max_words": 4,
        "outline": 15, "shadow": 60, "line_spacing": 100, "word_spacing": 100,
    },
    "Depth Focus (Blur Reveal)": {
        "category": "cinema",
        "subtitle": "Kinowe wyostrzenie z rozmycia",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Inter','Segoe UI','Arial'; font-size:13pt; font-weight:600; color:#e4e4e7;\">Depth </span>"
            "<span style=\"font-family:'Inter','Segoe UI','Arial'; font-size:13pt; font-weight:800; color:#ffffff;\">Focus</span>"
            "</div>"
        ),
        "anim_idx": 9, "layout_mode_idx": 0, "pos_preset_idx": 1, "pos_x": 50, "pos_y": 48,
        "base_font": "Inter", "base_style": "Medium",
        "hero_font": "Inter", "hero_style": "ExtraBold",
        "base_color": [0.97, 0.92, 0.78], "hero_color": [1.00, 1.00, 1.00],
        "mixed_sizing": True, "uppercase_hero": False, "uppercase_all": False, "box_hero": False,
        "global_scale": 106, "hero_boost": 138, "small_scale": 82, "max_words": 4,
        "outline": 15, "shadow": 65, "line_spacing": 100, "word_spacing": 100,
    },
    "Behind Subject GIANT": {
        "category": "cinema",
        "subtitle": "Ogromny tytul za plecami",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Impact','Arial Black'; font-size:19pt; font-weight:900; color:#f7ebd0;\">GIANT</span>"
            "</div>"
        ),
        "anim_idx": 1, "layout_mode_idx": 6, "pos_preset_idx": 1, "pos_x": 50, "pos_y": 54,
        "base_font": "Impact", "base_style": "Regular",
        "hero_font": "Impact", "hero_style": "Regular",
        "base_color": [0.97, 0.92, 0.78], "hero_color": [1.00, 1.00, 1.00],
        "mixed_sizing": True, "uppercase_hero": True, "uppercase_all": True, "box_hero": False,
        "global_scale": 165, "hero_boost": 180, "small_scale": 78, "max_words": 2,
        "outline": 0, "shadow": 55, "line_spacing": 84, "word_spacing": 88,
    },
    "Dokument Clean (YouTube)": {
        "category": "cinema",
        "subtitle": "Subtelne napisy dokumentalne",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Segoe UI','Arial'; font-size:10pt; font-weight:600; color:#ffffff;\">Czysty napis dokumentalny</span>"
            "</div>"
        ),
        "anim_idx": 4, "layout_mode_idx": 0, "pos_preset_idx": 0, "pos_x": 50, "pos_y": 14,
        "base_font": "Segoe UI", "base_style": "Regular",
        "hero_font": "Segoe UI", "hero_style": "Bold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [0.97, 0.92, 0.78],
        "mixed_sizing": False, "uppercase_hero": False, "uppercase_all": False, "box_hero": False,
        "global_scale": 82, "hero_boost": 110, "small_scale": 92, "max_words": 6,
        "outline": 25, "shadow": 70, "line_spacing": 106, "word_spacing": 100,
    },
    "Tech Neon (Inter Fast)": {
        "category": "cinema",
        "subtitle": "Szybki Typewriter + Cyan",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Inter','Segoe UI','Arial'; font-size:10pt; font-weight:600; color:#ffffff;\">TECH </span>"
            "<span style=\"font-family:'Inter','Arial Black','Arial'; font-size:14pt; font-weight:900; color:#14e0ff;\">CLEAN_</span>"
            "</div>"
        ),
        "anim_idx": 7, "layout_mode_idx": 0, "pos_preset_idx": 0, "pos_x": 50, "pos_y": 18,
        "base_font": "Inter", "base_style": "Medium",
        "hero_font": "Inter", "hero_style": "ExtraBold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [0.08, 0.88, 1.00],
        "mixed_sizing": True, "uppercase_hero": True, "uppercase_all": False, "box_hero": False,
        "global_scale": 100, "hero_boost": 140, "small_scale": 80, "max_words": 4,
        "outline": 30, "shadow": 65, "line_spacing": 100, "word_spacing": 100,
    },

    # ==================== CATEGORY: KARAOKE BOX (JUMPING RECT) ====================
    "Ring Box Red (CapCut)": {
        "category": "kbox",
        "subtitle": "Przeskakujacy czerwony prostokat (jak CapCut)",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Anton','Impact','Arial Black'; font-size:10pt; font-weight:900; color:#ffffff;\">OD PIERWSZEJ</span><br/>"
            "<span style=\"font-family:'Anton','Impact','Arial Black'; font-size:11pt; font-weight:900; color:#ffffff;\">SEKUNDY </span>"
            "<span style=\"font-family:'Anton','Impact','Arial Black'; font-size:11pt; font-weight:900; color:#ffffff; background-color:#eb2126;\">&nbsp;ATAK&nbsp;</span>"
            "</div>"
        ),
        "anim_idx": 12, "layout_mode_idx": 0, "pos_preset_idx": 3, "pos_x": 50, "pos_y": 24,
        "base_font": "Impact", "base_style": "Regular",
        "hero_font": "Impact", "hero_style": "Regular",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 1.00, 1.00],
        "box_color": [0.92, 0.13, 0.15],
        "mixed_sizing": False, "uppercase_hero": False, "uppercase_all": True, "box_hero": False,
        "global_scale": 112, "hero_boost": 100, "small_scale": 100, "max_words": 4,
        "outline": 55, "shadow": 65, "line_spacing": 88, "word_spacing": 100,
    },
    "Karaoke Box Blue (Sport)": {
        "category": "kbox",
        "subtitle": "Przeskakujacy niebieski prostokat",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Montserrat','Arial Black'; font-size:10pt; font-weight:900; color:#ffffff;\">JEDEN </span>"
            "<span style=\"font-family:'Montserrat','Arial Black'; font-size:11pt; font-weight:900; color:#ffffff; background-color:#1a6bf5;\">&nbsp;CEL!&nbsp;</span>"
            "</div>"
        ),
        "anim_idx": 12, "layout_mode_idx": 0, "pos_preset_idx": 3, "pos_x": 50, "pos_y": 24,
        "base_font": "Montserrat", "base_style": "ExtraBold",
        "hero_font": "Montserrat", "hero_style": "ExtraBold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 1.00, 1.00],
        "box_color": [0.10, 0.42, 0.96],
        "mixed_sizing": False, "uppercase_hero": False, "uppercase_all": True, "box_hero": False,
        "global_scale": 104, "hero_boost": 100, "small_scale": 100, "max_words": 4,
        "outline": 45, "shadow": 65, "line_spacing": 92, "word_spacing": 100,
    },
    "Karaoke Box Green (Viral)": {
        "category": "kbox",
        "subtitle": "Przeskakujacy zielony prostokat",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Montserrat','Arial Black'; font-size:10pt; font-weight:900; color:#ffffff;\">TO </span>"
            "<span style=\"font-family:'Montserrat','Arial Black'; font-size:11pt; font-weight:900; color:#ffffff; background-color:#17a852;\">&nbsp;DZIALA&nbsp;</span>"
            "</div>"
        ),
        "anim_idx": 12, "layout_mode_idx": 0, "pos_preset_idx": 3, "pos_x": 50, "pos_y": 24,
        "base_font": "Montserrat", "base_style": "ExtraBold",
        "hero_font": "Montserrat", "hero_style": "ExtraBold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 1.00, 1.00],
        "box_color": [0.09, 0.66, 0.32],
        "mixed_sizing": False, "uppercase_hero": False, "uppercase_all": True, "box_hero": False,
        "global_scale": 104, "hero_boost": 100, "small_scale": 100, "max_words": 4,
        "outline": 45, "shadow": 65, "line_spacing": 92, "word_spacing": 100,
    },
    "Karaoke Box Orange (Podcast)": {
        "category": "kbox",
        "subtitle": "Przeskakujacy pomaranczowy prostokat",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Poppins','Arial Black'; font-size:10pt; font-weight:800; color:#ffffff;\">SLUCHAJ </span>"
            "<span style=\"font-family:'Poppins','Arial Black'; font-size:11pt; font-weight:900; color:#ffffff; background-color:#f07014;\">&nbsp;UWAZNIE&nbsp;</span>"
            "</div>"
        ),
        "anim_idx": 12, "layout_mode_idx": 0, "pos_preset_idx": 0, "pos_x": 50, "pos_y": 20,
        "base_font": "Poppins", "base_style": "ExtraBold",
        "hero_font": "Poppins", "hero_style": "ExtraBold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 1.00, 1.00],
        "box_color": [0.94, 0.44, 0.08],
        "mixed_sizing": False, "uppercase_hero": False, "uppercase_all": True, "box_hero": False,
        "global_scale": 102, "hero_boost": 100, "small_scale": 100, "max_words": 5,
        "outline": 45, "shadow": 65, "line_spacing": 94, "word_spacing": 100,
    },
    "Karaoke Box Purple (Reels)": {
        "category": "kbox",
        "subtitle": "Przeskakujacy fioletowy prostokat",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Montserrat','Arial Black'; font-size:10pt; font-weight:900; color:#ffffff;\">NOWY </span>"
            "<span style=\"font-family:'Montserrat','Arial Black'; font-size:11pt; font-weight:900; color:#ffffff; background-color:#ad61ff;\">&nbsp;POZIOM&nbsp;</span>"
            "</div>"
        ),
        "anim_idx": 12, "layout_mode_idx": 0, "pos_preset_idx": 3, "pos_x": 50, "pos_y": 26,
        "base_font": "Montserrat", "base_style": "ExtraBold",
        "hero_font": "Montserrat", "hero_style": "ExtraBold",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 1.00, 1.00],
        "box_color": [0.68, 0.38, 1.00],
        "mixed_sizing": False, "uppercase_hero": False, "uppercase_all": True, "box_hero": False,
        "global_scale": 104, "hero_boost": 100, "small_scale": 100, "max_words": 4,
        "outline": 45, "shadow": 65, "line_spacing": 92, "word_spacing": 100,
    },
    "Karaoke Box Magenta (Hype)": {
        "category": "kbox",
        "subtitle": "Przeskakujacy rozowy prostokat",
        "preview_html": (
            "<div align='center'>"
            "<span style=\"font-family:'Impact','Arial Black'; font-size:10pt; font-weight:900; color:#ffffff;\">CZY JEST TU </span>"
            "<span style=\"font-family:'Impact','Arial Black'; font-size:11pt; font-weight:900; color:#ffffff; background-color:#ff38a6;\">&nbsp;OCHRONA&nbsp;</span>"
            "</div>"
        ),
        "anim_idx": 12, "layout_mode_idx": 0, "pos_preset_idx": 3, "pos_x": 50, "pos_y": 24,
        "base_font": "Impact", "base_style": "Regular",
        "hero_font": "Impact", "hero_style": "Regular",
        "base_color": [1.00, 1.00, 1.00], "hero_color": [1.00, 1.00, 1.00],
        "box_color": [1.00, 0.22, 0.65],
        "mixed_sizing": False, "uppercase_hero": False, "uppercase_all": True, "box_hero": False,
        "global_scale": 110, "hero_boost": 100, "small_scale": 100, "max_words": 4,
        "outline": 55, "shadow": 65, "line_spacing": 88, "word_spacing": 96,
    },
}

STOP_WORDS = set(
    [
        "i", "w", "z", "na", "do", "od", "po", "za", "o", "u", "a", "ze", "że",
        "to", "ta", "te", "ten", "tym", "tego", "tej", "tych", "sie", "się",
        "jest", "sa", "są", "nie", "ale", "jak", "juz", "już", "bo", "czy",
        "dla", "przez", "przy", "nad", "pod", "lub", "albo", "tez", "też",
        "tylko", "bardzo", "wlasnie", "właśnie", "wiec", "więc", "tak", "tu",
        "tam", "co", "kto", "gdy", "gdzie", "by", "aby", "zeby", "żeby",
        "ma", "mam", "masz", "mnie", "mi", "ci", "go", "ja", "ty", "my", "wy",
        "on", "ona", "ono", "oni", "one", "ich", "jego", "jej", "nas", "was",
        "the", "a", "an", "in", "on", "at", "to", "for", "of", "and", "or",
        "but", "is", "are", "was", "were", "be", "been", "it", "this", "that",
        "with", "from", "by", "as", "so", "if", "not", "my", "your", "our",
    ]
)

FELA_CARRIER_PREFIXES = (
    "fela_cleancarrier",
    "fela_alphacarrier",
    "fela_carrier",
    "fela_transparent",
    "felamatte_",
    "kapi_cleancarrier",
    "kapi_alphacarrier",
    "kapi_carrier",
    "kapi_transparent",
    "kapimatte_",
)

SELFIE_MODEL_URLS = [
    "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite",
    "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/1/selfie_segmenter.tflite",
    "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter_landscape/float16/latest/selfie_segmenter_landscape.tflite",
]


def default_state():
    """Create initial plugin state dictionary (default: Whole Timeline + Typewriter)."""
    p_def = BUILTIN_PRESETS[PRESET_NAMES[0]]
    st = {
        "scope_idx": 0,        # 0 = Caly Timeline (Auto: A1 / V1 - wszystkie ciecia)
        "hero_slot_idx": 0,    # 0 = HERO 1, 1 = HERO 2, 2 = HERO 3
        "auto_hero_mode_idx": 1,  # 1 = Auto Mix: H1 / H2 / H3 (Inteligentnie)
        "hollow_mode_idx": 0,  # 0 = Wypelnione (Normalne)
        "lang_idx": 0,
        "model_idx": 0,
        "device_idx": 0,
        "preset_idx": 0,
        "layout_mode_idx": 0,
        "frame_mode_idx": 0,
        "behind_mode_idx": 0,
        "v2_track": 2,
        "v3_track": 3,
        "base_color_idx": 1,   # Pure White
        "hero_color_idx": 1,   # Pure White (HERO 1)
        "hero2_font": "Montserrat",
        "hero2_style": "Black",
        "hero2_color_idx": 4,  # Neon Cyan (HERO 2)
        "hero2_color": [0.08, 0.88, 1.00],
        "hero2_boost": 160,
        "hero3_font": "Impact",
        "hero3_style": "Regular",
        "hero3_color_idx": 6,  # Hot Magenta (HERO 3)
        "hero3_color": [1.00, 0.22, 0.65],
        "hero3_boost": 195,
        "box_color_idx": 12,   # CapCut Red
        "box_color": [0.92, 0.13, 0.15],
        "case_mode_idx": 1,    # WSZYSTKIE Z DUZEJ (ALL CAPS)
        "dynamic_alt": False,
        "line_spacing": 100,
        "word_spacing": 100,
        "hold_ms": 650,        # +0.65s extension into pauses so subtitles stay readable
        "min_dur_ms": 900,     # 0.90s minimum readability duration per phrase
    }
    for k, v in p_def.items():
        if k not in ("category", "subtitle", "preview_html"):
            st[k] = list(v) if isinstance(v, list) else v
    return st


# ==============================================================================
# 2. STORAGE FOLDERS & LOCAL AI ENVIRONMENT HELPERS
# ==============================================================================

def _base_doc_dir():
    d = os.path.join(os.path.expanduser("~"), "Documents", "FelaOpen_Data")
    os.makedirs(d, exist_ok=True)
    return d


def assets_folder():
    d = os.path.join(_base_doc_dir(), "Assets")
    os.makedirs(d, exist_ok=True)
    return d


def presets_folder():
    d = os.path.join(_base_doc_dir(), "Presets")
    os.makedirs(d, exist_ok=True)
    return d


def mattes_folder():
    d = os.path.join(_base_doc_dir(), "AI_Mattes")
    os.makedirs(d, exist_ok=True)
    return d


def check_ai_packages():
    """Check if faster-whisper, PyAV, MediaPipe (Tasks or Solutions) and OpenCV are importable."""
    status = {
        "whisper": False,
        "av": False,
        "mediapipe": False,
        "mediapipe_mode": "",
        "cv2": False,
    }
    for key, mod_name in (
        ("whisper", "faster_whisper"),
        ("av", "av"),
        ("cv2", "cv2"),
    ):
        try:
            __import__(mod_name)
            status[key] = True
        except Exception:
            status[key] = False

    try:
        import mediapipe as mp
        status["mediapipe"] = True
        if hasattr(mp, "tasks") and hasattr(mp.tasks, "vision"):
            status["mediapipe_mode"] = "Tasks"
        elif hasattr(mp, "solutions"):
            status["mediapipe_mode"] = "Legacy"
        else:
            status["mediapipe_mode"] = "OK"
    except Exception:
        status["mediapipe"] = False
    return status


def _find_python_exe():
    """Find the real python.exe matching Resolve's embedded Python interpreter."""
    exe = sys.executable or ""
    if exe and os.path.isfile(exe) and "resolve" not in os.path.basename(exe).lower():
        return exe

    for base in (getattr(sys, "base_prefix", ""), getattr(sys, "prefix", "")):
        if not base:
            continue
        for cand in (
            os.path.join(base, "python.exe"),
            os.path.join(base, "Scripts", "python.exe"),
            os.path.join(base, "bin", "python3"),
        ):
            if os.path.isfile(cand):
                return cand

    return "python" if platform.system() == "Windows" else "python3"


def launch_ai_installer_terminal():
    """Open a visible OS terminal running pip install for local AI engines."""
    py_exe = _find_python_exe()
    pkgs = "faster-whisper av mediapipe opencv-python-headless numpy"
    sys_name = platform.system()

    try:
        if sys_name == "Windows":
            cmd = (
                'start "Fela Open - Instalacja Lokalnego AI" cmd /k '
                '"echo === FELA OPEN: Instalacja lokalnych silnikow AI === && '
                'echo Python: %s && '
                '"%s" -m pip install --upgrade pip && '
                '"%s" -m pip install %s && '
                'echo. && echo === GOTOWE! Zamknij to okno i kliknij Check w Fela Open === "'
            ) % (py_exe, py_exe, py_exe, pkgs)
            subprocess.Popen(cmd, shell=True)
            return True, "Otwarto okno terminala z instalacja AI. Po napisie GOTOWE kliknij 'Check'."

        if sys_name == "Darwin":
            sh_cmd = '%s -m pip install %s; echo "GOTOWE! Mozesz zamknac okno."' % (py_exe, pkgs)
            osa = 'tell application "Terminal" to do script "%s"' % sh_cmd.replace('"', '\\"')
            subprocess.Popen(["osascript", "-e", osa])
            return True, "Otwarto Terminal macOS z instalacja AI. Po zakonczeniu kliknij 'Check'."

        subprocess.Popen(["x-terminal-emulator", "-e", "bash -c '%s -m pip install %s; read'" % (py_exe, pkgs)])
        return True, "Uruchomiono instalator AI w terminalu."
    except Exception as exc:
        return False, "Nie udalo sie uruchomic terminala (%s). Zainstaluj recznie: pip install %s" % (str(exc), pkgs)


# ==============================================================================
# 3. VIDEO CARRIERS, BASE .COMP TEMPLATES & AI TRANSCRIPTION (SINGLE + TIMELINE)
# ==============================================================================

def _fps_to_fraction(fps):
    """Map float timeline FPS to an exact Fraction and safe filename tag."""
    common = [
        (23.976, Fraction(24000, 1001), "23976"),
        (24.0, Fraction(24, 1), "24"),
        (25.0, Fraction(25, 1), "25"),
        (29.97, Fraction(30000, 1001), "2997"),
        (30.0, Fraction(30, 1), "30"),
        (50.0, Fraction(50, 1), "50"),
        (59.94, Fraction(60000, 1001), "5994"),
        (60.0, Fraction(60, 1), "60"),
    ]
    for f_val, frac, tag in common:
        if abs(float(fps) - f_val) < 0.08:
            return frac, tag
    r_int = max(1, int(round(float(fps))))
    return Fraction(r_int, 1), str(r_int)


def ensure_base_fusion_comp_file(width, height, fps):
    """Create a clean DaVinci Resolve .comp template file for ImportFusionComp()."""
    _, fps_tag = _fps_to_fraction(fps)
    out_comp = os.path.join(
        assets_folder(),
        "Fela_BaseCompV2_%dx%d_%sfps.comp" % (int(width), int(height), fps_tag),
    )

    comp_lua = """Composition {
\tCurrentTime = 0,
\tRenderRange = { 0, 10000 },
\tGlobalRange = { 0, 10000 },
\tCurrentID = 10,
\tHiQ = true,
\tPlaybackUpdateMode = 0,
\tVersion = "DaVinci Resolve Studio 20.0.0.0001",
\tTools = ordered() {
\t\tBackground1 = Background {
\t\t\tInputs = {
\t\t\t\tGlobalOut = Input { Value = 10000, },
\t\t\t\tWidth = Input { Value = %d, },
\t\t\t\tHeight = Input { Value = %d, },
\t\t\t\tUseFrameFormatSettings = Input { Value = 0, },
\t\t\t\tTopLeftRed = Input { Value = 0, },
\t\t\t\tTopLeftGreen = Input { Value = 0, },
\t\t\t\tTopLeftBlue = Input { Value = 0, },
\t\t\t\tTopLeftAlpha = Input { Value = 0, },
\t\t\t},
\t\t\tViewInfo = OperatorInfo { Pos = { 220, 49.5 } },
\t\t},
\t\tMediaOut1 = MediaOut {
\t\t\tInputs = {
\t\t\t\tIndex = Input { Value = "0", },
\t\t\t\tInput = Input {
\t\t\t\t\tSourceOp = "Background1",
\t\t\t\t\tSource = "Output",
\t\t\t\t},
\t\t\t},
\t\t\tViewInfo = OperatorInfo { Pos = { 550, 49.5 } },
\t\t}
\t},
\tPrefs = {
\t\tComp = {
\t\t\tFrameFormat = {
\t\t\t\tWidth = %d,
\t\t\t\tHeight = %d,
\t\t\t\tRate = %.6f,
\t\t\t},
\t\t},
\t},
}
""" % (int(width), int(height), int(width), int(height), float(fps))

    with open(out_comp, "w", encoding="utf-8") as f:
        f.write(comp_lua)
    return out_comp


def ensure_transparent_png(width=1920, height=1080):
    """Fallback pure-Python 100% transparent RGBA PNG generator."""
    out_png = os.path.join(assets_folder(), "Fela_Transparent_%dx%d.png" % (width, height))
    if os.path.isfile(out_png) and os.path.getsize(out_png) > 64:
        return out_png

    w, h = 160, 90
    raw_row = b"\x00" + (b"\x00\x00\x00\x00" * w)
    raw = raw_row * h
    idat = zlib.compress(raw, 9)

    def _chunk(ctype, payload):
        crc = zlib.crc32(ctype + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + ctype + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )
    with open(out_png, "wb") as f:
        f.write(png_bytes)
    return out_png


def ensure_video_carrier_mp4(fps=25.0, duration_sec=30):
    """Generate a clean 100% transparent RGBA PNG-in-MOV carrier clip."""
    fps_frac, fps_tag = _fps_to_fraction(fps)
    dur_i = max(30, int(math.ceil(float(duration_sec))))
    out_mov = os.path.join(assets_folder(), "Fela_CleanCarrier_%sfps_%ds.mov" % (fps_tag, dur_i))
    if os.path.isfile(out_mov) and os.path.getsize(out_mov) > 1024:
        return out_mov

    import av
    import numpy as np

    total_frames = max(90, int(math.ceil(float(fps_frac) * dur_i)))
    w, h = 160, 90

    for codec_name, pix_fmt in (("png", "rgba"), ("qtrle", "rgba")):
        container = None
        try:
            container = av.open(out_mov, mode="w")
            stream = container.add_stream(codec_name, rate=fps_frac)
            stream.width = w
            stream.height = h
            stream.pix_fmt = pix_fmt

            clear_rgba = np.zeros((h, w, 4), dtype=np.uint8)
            for _ in range(total_frames):
                vf = av.VideoFrame.from_ndarray(clear_rgba, format="rgba")
                for pkt in stream.encode(vf):
                    container.mux(pkt)
            for pkt in stream.encode():
                container.mux(pkt)
            container.close()
            if os.path.isfile(out_mov) and os.path.getsize(out_mov) > 1024:
                return out_mov
        except Exception:
            if container is not None:
                try:
                    container.close()
                except Exception:
                    pass
            if os.path.isfile(out_mov):
                try:
                    os.remove(out_mov)
                except Exception:
                    pass

    out_mjpg = os.path.join(assets_folder(), "Fela_CleanCarrier_%sfps_%ds_mjpg.mov" % (fps_tag, dur_i))
    if os.path.isfile(out_mjpg) and os.path.getsize(out_mjpg) > 1024:
        return out_mjpg

    container = av.open(out_mjpg, mode="w")
    stream = container.add_stream("mjpeg", rate=fps_frac)
    stream.width = w
    stream.height = h
    stream.pix_fmt = "yuvj420p"

    black_rgb = np.zeros((h, w, 3), dtype=np.uint8)
    for _ in range(total_frames):
        vf = av.VideoFrame.from_ndarray(black_rgb, format="rgb24")
        for pkt in stream.encode(vf):
            container.mux(pkt)
    for pkt in stream.encode():
        container.mux(pkt)
    container.close()
    return out_mjpg


def decode_full_audio_16k_mono(media_path):
    """Decode full audio stream of media_path via PyAV into a 16kHz float32 mono numpy array."""
    import av
    import numpy as np

    container = av.open(media_path)
    try:
        audio_streams = [s for s in container.streams if s.type == "audio"]
        if not audio_streams:
            return None

        stream = audio_streams[0]
        resampler = av.audio.resampler.AudioResampler(format="fltp", layout="mono", rate=16000)

        chunks = []
        for frame in container.decode(stream):
            out_frames = resampler.resample(frame)
            if not isinstance(out_frames, list):
                out_frames = [out_frames]
            for of in out_frames:
                arr = of.to_ndarray()
                if arr.ndim > 1:
                    arr = arr[0]
                chunks.append(arr.astype(np.float32, copy=False))
    finally:
        container.close()

    if not chunks:
        return None
    return np.concatenate(chunks)


def extract_clip_audio_16k_mono(media_path, start_sec=0.0, duration_sec=None):
    """Decode a single clip slice directly via PyAV into a 16kHz float32 mono numpy array."""
    full_audio = decode_full_audio_16k_mono(media_path)
    if full_audio is None or len(full_audio) == 0:
        raise RuntimeError("Wybrany klip nie posiada sciezki dzwiekowej.")

    sr = 16000
    s_idx = max(0, int(round(start_sec * sr)))
    if duration_sec is not None and duration_sec > 0.1:
        e_idx = min(len(full_audio), s_idx + int(round(duration_sec * sr)))
    else:
        e_idx = len(full_audio)
    if s_idx >= len(full_audio):
        return full_audio
    return full_audio[s_idx:e_idx]


def extract_timeline_audio_16k_mono(clip_metas, origin_frame, end_frame, fps):
    """
    Assemble a single timeline-synchronized 16kHz float32 mono audio buffer
    from all cut clips across the entire timeline. Each unique source file is
    decoded only ONCE and cached in memory for maximum speed across jump-cuts.
    """
    import numpy as np

    sr = 16000
    total_sec = max(0.2, float(end_frame - origin_frame) / max(1.0, float(fps)))
    total_samples = max(1, int(math.ceil(total_sec * sr)))
    mix_buf = np.zeros(total_samples, dtype=np.float32)

    audio_cache = {}
    used_clips = 0
    skipped_clips = 0

    try:
        for m in clip_metas:
            mpath = m.get("media_path", "")
            if not mpath or not os.path.isfile(mpath):
                skipped_clips += 1
                continue

            if mpath not in audio_cache:
                try:
                    audio_cache[mpath] = decode_full_audio_16k_mono(mpath)
                except Exception:
                    audio_cache[mpath] = None

            full_arr = audio_cache[mpath]
            if full_arr is None or len(full_arr) == 0:
                skipped_clips += 1
                continue

            src_start_sec = max(0.0, float(m.get("start_sec", 0.0)))
            dur_sec = max(0.0, float(m.get("duration_sec", 0.0)))
            dst_start_sec = max(0.0, float(m["tl_start"] - origin_frame) / max(1.0, float(fps)))

            s_idx = int(round(src_start_sec * sr))
            n_samp = int(round(dur_sec * sr))
            d_idx = int(round(dst_start_sec * sr))

            avail_src = max(0, len(full_arr) - s_idx)
            avail_dst = max(0, total_samples - d_idx)
            copy_len = min(n_samp, avail_src, avail_dst)

            if copy_len > 0:
                mix_buf[d_idx : d_idx + copy_len] += full_arr[s_idx : s_idx + copy_len]
                used_clips += 1
            else:
                skipped_clips += 1
    finally:
        audio_cache.clear()

    if used_clips == 0:
        raise RuntimeError("Zaden z klipow na osi czasu nie zawieral dekodowalnej sciezki dzwiekowej.")

    peak = float(np.max(np.abs(mix_buf))) if len(mix_buf) > 0 else 0.0
    if peak > 1.0:
        mix_buf /= peak

    return mix_buf, used_clips, skipped_clips


def run_whisper_on_audio_array(audio_arr, lang_code, model_name, device_choice):
    """Run local faster-whisper word-level transcription on a 16kHz float32 mono array."""
    from faster_whisper import WhisperModel

    device = device_choice
    compute_type = "int8"
    if device == "auto":
        try:
            import ctranslate2
            if ctranslate2.get_cuda_device_count() > 0:
                device = "cuda"
                compute_type = "float16"
            else:
                device = "cpu"
                compute_type = "int8"
        except Exception:
            device = "cpu"
            compute_type = "int8"
    elif device == "cuda":
        compute_type = "float16"

    try:
        model = WhisperModel(model_name, device=device, compute_type=compute_type)
    except Exception:
        device = "cpu"
        compute_type = "int8"
        model = WhisperModel(model_name, device="cpu", compute_type="int8")

    segments, info = model.transcribe(
        audio_arr,
        language=lang_code,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 300},
    )

    words = []
    for seg in segments:
        if getattr(seg, "words", None):
            for w in seg.words:
                txt = str(w.word or "").strip()
                if txt:
                    words.append(
                        {
                            "text": txt,
                            "start": max(0.0, float(w.start)),
                            "end": max(float(w.start) + 0.08, float(w.end)),
                        }
                    )
        else:
            txt = str(seg.text or "").strip()
            if txt:
                parts = txt.split()
                span = max(0.2, float(seg.end) - float(seg.start))
                step = span / max(1, len(parts))
                for idx, p in enumerate(parts):
                    words.append(
                        {
                            "text": p,
                            "start": float(seg.start) + idx * step,
                            "end": float(seg.start) + (idx + 1) * step,
                        }
                    )

    detected_lang = getattr(info, "language", lang_code or "auto")
    return words, detected_lang, device


def run_whisper_transcription(media_path, start_sec, duration_sec, lang_code, model_name, device_choice):
    """Run local faster-whisper word-level transcription on a single clip slice."""
    audio_arr = extract_clip_audio_16k_mono(media_path, start_sec=start_sec, duration_sec=duration_sec)
    return run_whisper_on_audio_array(audio_arr, lang_code, model_name, device_choice)


def run_whisper_timeline_transcription(
    clip_metas, origin_frame, end_frame, fps, lang_code, model_name, device_choice
):
    """Assemble timeline-synchronized audio across all cut clips and run Whisper once."""
    audio_arr, used_clips, skipped_clips = extract_timeline_audio_16k_mono(
        clip_metas, origin_frame, end_frame, fps
    )
    words, detected_lang, used_dev = run_whisper_on_audio_array(
        audio_arr, lang_code, model_name, device_choice
    )
    return words, detected_lang, used_dev, used_clips, skipped_clips


# ==============================================================================
# 4. SMART PHRASE GROUPING, *HERO* / _small_ MARKUP & SRT PARSER
# ==============================================================================

def _clean_word_alpha(w):
    return re.sub(r"[^a-zA-Z0-9ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]", "", w).lower()


def classify_phrase_roles(words_in_phrase, mixed_sizing=True, auto_hero_mode="hero1_only", phrase_idx=0, rng=None):
    """Assign 'hero1'/'hero2'/'hero3', 'small', or 'normal' role to each word in a phrase."""
    if not words_in_phrase:
        return []
    if not mixed_sizing:
        return [
            {"text": w["text"], "role": "normal", "hollow": False, "start": w["start"], "end": w["end"]}
            for w in words_in_phrase
        ]

    best_idx = -1
    best_score = -1.0
    for i, w in enumerate(words_in_phrase):
        clean = _clean_word_alpha(w["text"])
        if not clean:
            continue
        score = float(len(clean))
        if clean in STOP_WORDS:
            score *= 0.25
        if any(ch.isdigit() for ch in clean):
            score += 4.0
        if w["text"].endswith(("!", "?")):
            score += 3.0
        if score > best_score:
            best_score = score
            best_idx = i

    # Pick which HERO tier (hero1 / hero2 / hero3) and optional hollow flag to assign
    hero_role = "hero1"
    hero_hollow = False
    if best_idx >= 0:
        best_txt = words_in_phrase[best_idx]["text"]
        best_clean = _clean_word_alpha(best_txt)
        has_punch = (
            any(ch.isdigit() for ch in best_clean)
            or best_txt.endswith(("!", "?"))
            or len(best_clean) >= 9
        )
        if auto_hero_mode == "cycle_123":
            hero_role = ("hero1", "hero2", "hero3")[int(phrase_idx) % 3]
        elif auto_hero_mode == "random_123":
            r_gen = rng if rng is not None else random.Random()
            hero_role = r_gen.choice(("hero1", "hero2", "hero3"))
        elif auto_hero_mode in ("smart_123", "smart_123_hollow"):
            if has_punch or (int(phrase_idx) % 4 == 3):
                hero_role = "hero3"
            elif int(phrase_idx) % 2 == 1:
                hero_role = "hero2"
            else:
                hero_role = "hero1"
            if auto_hero_mode == "smart_123_hollow":
                hero_hollow = (int(phrase_idx) % 3 == 2)

    out = []
    for i, w in enumerate(words_in_phrase):
        clean = _clean_word_alpha(w["text"])
        is_hol = False
        if i == best_idx:
            role = hero_role
            is_hol = hero_hollow
        elif clean in STOP_WORDS or len(clean) <= 2:
            role = "small"
        else:
            role = "normal"
        out.append({"text": w["text"], "role": role, "hollow": is_hol, "start": w["start"], "end": w["end"]})
    return out


def group_words_into_phrases(
    words,
    max_words=4,
    max_gap=0.55,
    mixed_sizing=True,
    min_dur_sec=0.90,
    auto_hero_mode="hero1_only",
):
    """
    Group word-level timestamps into kinetic phrases with auto HERO 1/2/3 & small roles.
    When max_words >= 5, relaxes pause/punctuation splits for short clauses so
    increasing Max Words genuinely produces longer, calmer subtitle blocks.
    """
    phrases = []
    cur = []
    rng = random.Random()
    max_words = max(1, int(max_words))
    eff_gap = float(max_gap)
    if max_words >= 6:
        eff_gap = max(eff_gap, 1.05)
    elif max_words >= 5:
        eff_gap = max(eff_gap, 0.80)

    def _flush():
        if not cur:
            return
        roles = classify_phrase_roles(
            cur,
            mixed_sizing=mixed_sizing,
            auto_hero_mode=auto_hero_mode,
            phrase_idx=len(phrases),
            rng=rng,
        )
        phrases.append(
            {
                "start": cur[0]["start"],
                "end": max(cur[-1]["end"], cur[0]["start"] + 0.25),
                "words": roles,
            }
        )

    for w in words:
        if cur:
            gap = w["start"] - cur[-1]["end"]
            cur_dur = cur[-1]["end"] - cur[0]["start"]
            prev_end_punct = cur[-1]["text"][-1:] in (".", "!", "?", ";")
            allow_punct_break = prev_end_punct and not (
                max_words >= 5 and (len(cur) <= 2 or cur_dur < float(min_dur_sec)) and gap <= eff_gap
            )
            if len(cur) >= max_words or gap > eff_gap or allow_punct_break:
                _flush()
                cur = []
        cur.append(w)
    _flush()
    return phrases


def phrases_to_editor_text(phrases):
    """Format phrases into editable text with *H1*, **H2**, ***H3***, _small_ and ~ramka~ markers."""
    lines = []
    for p in phrases:
        tokens = []
        for w in p["words"]:
            t = w["text"]
            r = w["role"]
            if r == "hero3":
                tok = "***%s***" % t
            elif r == "hero2":
                tok = "**%s**" % t
            elif r in ("hero", "hero1"):
                tok = "*%s*" % t
            elif r == "small":
                tok = "_%s_" % t
            else:
                tok = t
            if w.get("hollow", False):
                tok = "~%s~" % tok
            tokens.append(tok)
        lines.append("[%06.2f - %06.2f] %s" % (p["start"], p["end"], " ".join(tokens)))
    return "\n".join(lines)


def editor_text_to_phrases(text, orig_words=None):
    """
    Parse user-edited lines `[start - end] _small_ *H1* **H2** ***H3*** ~ramka~`
    back into phrases. Supports combining `~...~` (outline-only) with any HERO/small marker.
    """
    phrases = []
    line_re = re.compile(r"^\s*\[\s*([0-9]+(?:\.[0-9]+)?)\s*-\s*([0-9]+(?:\.[0-9]+)?)\s*\]\s*(.+?)\s*$")
    for raw_line in text.splitlines():
        m = line_re.match(raw_line)
        if not m:
            continue
        p_start = float(m.group(1))
        p_end = max(p_start + 0.15, float(m.group(2)))
        body = m.group(3).strip()
        if not body:
            continue

        raw_tokens = body.split()
        window_orig = []
        if orig_words:
            for ow in orig_words:
                mid = 0.5 * (ow["start"] + ow["end"])
                if (p_start - 0.15) <= mid <= (p_end + 0.15):
                    window_orig.append(ow)

        n_tok = len(raw_tokens)
        span = max(0.15, p_end - p_start)
        step = span / float(n_tok)
        parsed_words = []

        for idx, tok in enumerate(raw_tokens):
            role = "normal"
            hollow = False
            clean_tok = tok

            # Outer ~...~ for outline-only (sama ramka)
            if len(clean_tok) >= 3 and clean_tok.startswith("~") and clean_tok.endswith("~"):
                hollow = True
                clean_tok = clean_tok[1:-1]

            if len(clean_tok) >= 7 and clean_tok.startswith("***") and clean_tok.endswith("***"):
                role = "hero3"
                clean_tok = clean_tok[3:-3]
            elif len(clean_tok) >= 5 and clean_tok.startswith("**") and clean_tok.endswith("**"):
                role = "hero2"
                clean_tok = clean_tok[2:-2]
            elif len(clean_tok) >= 3 and clean_tok.startswith("*") and clean_tok.endswith("*"):
                role = "hero1"
                clean_tok = clean_tok[1:-1]
            elif len(clean_tok) >= 3 and clean_tok.startswith("_") and clean_tok.endswith("_"):
                role = "small"
                clean_tok = clean_tok[1:-1]

            # Inner ~...~ (e.g. *~HERO~* or **~HERO2~**)
            if len(clean_tok) >= 3 and clean_tok.startswith("~") and clean_tok.endswith("~"):
                hollow = True
                clean_tok = clean_tok[1:-1]

            if len(window_orig) == n_tok:
                ws = float(window_orig[idx]["start"])
                we = float(window_orig[idx]["end"])
            else:
                ws = p_start + idx * step
                we = p_start + (idx + 1) * step

            parsed_words.append(
                {
                    "text": clean_tok,
                    "role": role,
                    "hollow": hollow,
                    "start": max(p_start, ws),
                    "end": min(p_end, max(ws + 0.06, we)),
                }
            )

        phrases.append({"start": p_start, "end": p_end, "words": parsed_words})
    return phrases


def _srt_time_to_sec(t_str):
    t_str = t_str.strip().replace(",", ".")
    parts = t_str.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600.0 + int(parts[1]) * 60.0 + float(parts[2])
    return 0.0


def _sec_to_srt_time(sec):
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000.0))
    if ms >= 1000:
        ms = 999
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def parse_srt_file(filepath, mixed_sizing=True, auto_hero_mode="hero1_only"):
    """Load an existing .srt file into word-timed kinetic phrases."""
    with open(filepath, "r", encoding="utf-8-sig", errors="replace") as f:
        content = f.read()

    blocks = re.split(r"\r?\n\s*\r?\n", content.strip())
    phrases = []
    rng = random.Random()
    for blk in blocks:
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue
        t_idx = 0
        for i, ln in enumerate(lines):
            if "-->" in ln:
                t_idx = i
                break
        if "-->" not in lines[t_idx]:
            continue
        t_parts = lines[t_idx].split("-->")
        st = _srt_time_to_sec(t_parts[0])
        en = max(st + 0.2, _srt_time_to_sec(t_parts[1]))
        txt = " ".join(lines[t_idx + 1:])
        txt = re.sub(r"<[^>]+>", "", txt).strip()
        if not txt:
            continue
        toks = txt.split()
        span = en - st
        step = span / max(1, len(toks))
        w_list = [
            {"text": tk, "start": st + i * step, "end": st + (i + 1) * step}
            for i, tk in enumerate(toks)
        ]
        roles = classify_phrase_roles(
            w_list,
            mixed_sizing=mixed_sizing,
            auto_hero_mode=auto_hero_mode,
            phrase_idx=len(phrases),
            rng=rng,
        )
        phrases.append({"start": st, "end": en, "words": roles})
    return phrases


def export_phrases_to_srt(phrases, filepath):
    """Save current phrases as a clean standard .srt subtitle file."""
    out = []
    for idx, p in enumerate(phrases, 1):
        txt = " ".join(w["text"] for w in p["words"])
        out.append("%d\n%s --> %s\n%s\n" % (idx, _sec_to_srt_time(p["start"]), _sec_to_srt_time(p["end"]), txt))
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    return filepath


# ==============================================================================
# 5. AUTOMATIC AI SUBJECT CUTOUT (MEDIAPIPE TASKS + LEGACY + PYAV 10-BIT SAFE)
# ==============================================================================

def ensure_selfie_segmenter_model():
    """Download the official 250 KB Google MediaPipe selfie_segmenter.tflite once."""
    model_path = os.path.join(assets_folder(), "selfie_segmenter.tflite")
    if os.path.isfile(model_path) and os.path.getsize(model_path) > 50000:
        return model_path

    last_err = None
    for url in SELFIE_MODEL_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "FelaOpen/1.0"})
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = resp.read()
            if data and len(data) > 50000:
                with open(model_path, "wb") as f:
                    f.write(data)
                return model_path
        except Exception as exc:
            last_err = exc
    raise RuntimeError(
        "Nie udalo sie pobrac modelu selfie_segmenter.tflite (%s). Sprawdz internet lub wrzuc model recznie do %s."
        % (str(last_err), assets_folder())
    )


def _iter_rgb_video_frames(media_path, start_sec, duration_sec, target_fps, max_w=768):
    """Yield resized RGB uint8 frames sampled at exact timeline FPS."""
    import cv2
    import numpy as np

    total_out = max(1, int(round(float(duration_sec) * float(target_fps))))
    end_sec = float(start_sec) + float(duration_sec)

    try:
        import av

        container = av.open(media_path)
        v_streams = [s for s in container.streams if s.type == "video"]
        if v_streams:
            stream = v_streams[0]
            stream.thread_type = "AUTO"
            src_w = int(stream.width or 1920)
            src_h = int(stream.height or 1080)
            scale = min(1.0, float(max_w) / float(max(src_w, 1)))
            mw = max(64, (int(src_w * scale) // 2) * 2)
            mh = max(64, (int(src_h * scale) // 2) * 2)

            if start_sec > 0.25:
                try:
                    container.seek(int(max(0.0, start_sec - 0.5) * 1000000), any_frame=False, backward=True)
                except Exception:
                    pass

            tb = float(stream.time_base) if stream.time_base else (1.0 / max(1.0, float(stream.average_rate or target_fps)))
            out_idx = 0
            last_rgb = None
            frame_idx = 0
            avg_fps = float(stream.average_rate or target_fps)

            for frame in container.decode(stream):
                t_sec = float(frame.pts) * tb if frame.pts is not None else (frame_idx / avg_fps)
                frame_idx += 1
                if t_sec + 0.001 < start_sec:
                    continue
                rgb = frame.to_ndarray(format="rgb24")
                if rgb.shape[1] != mw or rgb.shape[0] != mh:
                    rgb = cv2.resize(rgb, (mw, mh), interpolation=cv2.INTER_AREA)
                last_rgb = rgb

                while out_idx < total_out and (start_sec + out_idx / float(target_fps)) <= t_sec + (0.5 / float(target_fps)):
                    yield mw, mh, rgb
                    out_idx += 1
                if out_idx >= total_out or t_sec > end_sec + 0.25:
                    break

            container.close()
            if last_rgb is not None:
                while out_idx < total_out:
                    yield mw, mh, last_rgb
                    out_idx += 1
            if out_idx > 0:
                return
        else:
            container.close()
    except Exception:
        pass

    cap = cv2.VideoCapture(media_path)
    if not cap.isOpened():
        raise RuntimeError("Nie udalo sie otworzyc pliku wideo do maski AI.")

    src_fps = cap.get(cv2.CAP_PROP_FPS) or target_fps or 25.0
    src_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1920)
    src_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1080)
    scale = min(1.0, float(max_w) / float(max(src_w, 1)))
    mw = max(64, (int(src_w * scale) // 2) * 2)
    mh = max(64, (int(src_h * scale) // 2) * 2)

    last_rgb = np.zeros((mh, mw, 3), dtype=np.uint8)
    for out_idx in range(total_out):
        t_sec = float(start_sec) + out_idx / float(target_fps)
        f_no = max(0, int(round(t_sec * src_fps)))
        cap.set(cv2.CAP_PROP_POS_FRAMES, f_no)
        ok, frame = cap.read()
        if ok and frame is not None:
            small = cv2.resize(frame, (mw, mh), interpolation=cv2.INTER_AREA)
            last_rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        yield mw, mh, last_rgb
    cap.release()


def generate_ai_subject_matte_video(media_path, start_sec, duration_sec, fps, out_path):
    """Generate a Fusion-native grayscale foreground person matte (.mov MJPEG)."""
    import av
    import cv2
    import mediapipe as mp
    import numpy as np

    fps_frac, _ = _fps_to_fraction(fps)
    use_tasks = hasattr(mp, "tasks") and hasattr(mp.tasks, "vision") and hasattr(mp.tasks.vision, "ImageSegmenter")
    use_legacy = (not use_tasks) and hasattr(mp, "solutions") and hasattr(mp.solutions, "selfie_segmentation")
    if not use_tasks and not use_legacy:
        raise RuntimeError("Zainstalowana wersja mediapipe nie obsluguje segmentacji (zaktualizuj: pip install -U mediapipe).")

    segmenter = None
    legacy_seg = None
    if use_tasks:
        model_path = ensure_selfie_segmenter_model()
        base_opts = mp.tasks.BaseOptions(model_asset_path=model_path)
        seg_opts = mp.tasks.vision.ImageSegmenterOptions(
            base_options=base_opts,
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            output_confidence_masks=True,
            output_category_mask=False,
        )
        segmenter = mp.tasks.vision.ImageSegmenter.create_from_options(seg_opts)
    else:
        legacy_seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)

    container = None
    stream = None
    written = 0

    try:
        for mw, mh, rgb in _iter_rgb_video_frames(media_path, start_sec, duration_sec, fps, max_w=768):
            if container is None:
                container = av.open(out_path, mode="w")
                stream = container.add_stream("mjpeg", rate=fps_frac)
                stream.width = mw
                stream.height = mh
                stream.pix_fmt = "yuvj420p"

            rgb_c = np.ascontiguousarray(rgb, dtype=np.uint8)
            mask = None

            if segmenter is not None:
                ts_ms = int(round((written * 1000.0) / max(1.0, float(fps))))
                mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_c)
                res = segmenter.segment_for_video(mp_img, ts_ms)
                c_masks = getattr(res, "confidence_masks", None)
                if c_masks and len(c_masks) >= 2:
                    mask = np.squeeze(c_masks[1].numpy_view()).astype(np.float32)
                elif c_masks and len(c_masks) == 1:
                    mask = np.squeeze(c_masks[0].numpy_view()).astype(np.float32)
                else:
                    cat = getattr(res, "category_mask", None)
                    if cat is not None:
                        mask = (np.squeeze(cat.numpy_view()) > 0).astype(np.float32)
            else:
                res = legacy_seg.process(rgb_c)
                if res.segmentation_mask is not None:
                    mask = res.segmentation_mask.astype(np.float32)

            if mask is None:
                gray = np.zeros((mh, mw), dtype=np.uint8)
            else:
                if mask.shape[0] != mh or mask.shape[1] != mw:
                    mask = cv2.resize(mask, (mw, mh), interpolation=cv2.INTER_LINEAR)
                soft = np.clip((mask - 0.35) / 0.42, 0.0, 1.0)
                soft = cv2.GaussianBlur(soft, (5, 5), 0)
                gray = (soft * 255.0).astype(np.uint8)

            rgb_mask = np.stack([gray, gray, gray], axis=-1)
            vf = av.VideoFrame.from_ndarray(rgb_mask, format="rgb24")
            for pkt in stream.encode(vf):
                container.mux(pkt)
            written += 1

        if container is not None and stream is not None:
            for pkt in stream.encode():
                container.mux(pkt)
            container.close()
            container = None
    finally:
        if container is not None:
            try:
                container.close()
            except Exception:
                pass
        if segmenter is not None:
            try:
                segmenter.close()
            except Exception:
                pass
        if legacy_seg is not None:
            try:
                legacy_seg.close()
            except Exception:
                pass

    if written < 1 or not os.path.isfile(out_path):
        raise RuntimeError("Nie wygenerowano klatek maski AI.")
    return out_path, written


# ==============================================================================
# 6. NON-OVERLAPPING WORD LAYOUT (7 MODES + SPACING) & FUSION COMP BUILDER
# ==============================================================================

def _clamp(val, lo=0.0, hi=1.0):
    return lo if val < lo else (hi if val > hi else val)


def _is_hero_role(role):
    return role in ("hero", "hero1", "hero2", "hero3")


def _get_hero_props(state, role):
    """Return (font, style, color_rgb, boost_pct) for hero1/hero2/hero3."""
    if role == "hero2":
        return (
            state.get("hero2_font", state.get("hero_font", "Montserrat")),
            state.get("hero2_style", "Black"),
            state.get("hero2_color", [0.08, 0.88, 1.00]),
            float(state.get("hero2_boost", 160)),
        )
    if role == "hero3":
        return (
            state.get("hero3_font", "Impact"),
            state.get("hero3_style", "Regular"),
            state.get("hero3_color", [1.00, 0.22, 0.65]),
            float(state.get("hero3_boost", 195)),
        )
    return (
        state.get("hero_font", "Montserrat"),
        state.get("hero_style", "ExtraBold"),
        state.get("hero_color", [1.0, 1.0, 1.0]),
        float(state.get("hero_boost", 130)),
    )


def _is_word_hollow(role, word_hollow_flag, state):
    """Determine if a word should be rendered as outline-only (sama ramka bez wypelnienia)."""
    if word_hollow_flag:
        return True
    h_idx = max(0, min(len(HOLLOW_MODES) - 1, int(state.get("hollow_mode_idx", 0))))
    h_key = HOLLOW_MODES[h_idx][1]
    if h_key == "all":
        return True
    if h_key == "hero_only":
        return _is_hero_role(role)
    if h_key == "base_only":
        return not _is_hero_role(role)
    if h_key == "hero23":
        return role in ("hero2", "hero3")
    return False


def _style_width_multiplier(style_name):
    """Return horizontal width factor for a given font weight/style."""
    st = str(style_name or "Regular").strip().lower()
    if "black" in st or "heavy" in st:
        return 1.16
    if "extrabold" in st or "extra bold" in st or "ultrabold" in st:
        return 1.12
    if "semibold" in st or "semi bold" in st:
        return 1.04
    if "bold" in st:
        return 1.07
    if "medium" in st:
        return 1.02
    if "light" in st:
        return 0.96
    return 1.0


FONT_WIDTH_FACTORS = {
    "bebas neue": 0.50,
    "oswald": 0.55,
    "impact": 0.58,
    "anton": 0.60,
    "bangers": 0.62,
    "komika axis": 0.76,
    "calibri": 0.78,
    "roboto": 0.80,
    "lato": 0.80,
    "times new roman": 0.80,
    "segoe ui": 0.82,
    "arial": 0.82,
    "inter": 0.82,
    "trebuchet ms": 0.82,
    "tahoma": 0.84,
    "georgia": 0.84,
    "playfair display": 0.84,
    "dm sans": 0.84,
    "consolas": 0.86,
    "plus jakarta sans": 0.86,
    "outfit": 0.86,
    "space grotesk": 0.86,
    "bricolage grotesque": 0.86,
    "sora": 0.88,
    "rubik": 0.88,
    "cinzel": 0.90,
    "poppins": 0.90,
    "montserrat": 0.90,
    "verdana": 0.94,
    "the bold font": 0.94,
    "arial black": 0.96,
    "archivo black": 0.96,
    "syne": 1.00,
}


def _font_width_multiplier(font_name):
    """Return horizontal advance width factor for condensed vs wide font families."""
    fn = str(font_name or "Arial").strip().lower()
    if fn in FONT_WIDTH_FACTORS:
        return FONT_WIDTH_FACTORS[fn]
    if "condensed" in fn or "narrow" in fn or "compressed" in fn:
        return 0.60
    if "wide" in fn or "extended" in fn:
        return 1.05
    return 0.84


def _estimate_word_width_norm(txt, sz, weight_mult=1.0):
    """Accurately measure a word's normalized X width in Fusion Text+."""
    wide_chars = set("WMQGOÓ@#%&")
    narrow_chars = set("Iiljtfr1.,;:!'|()[]-")
    total = 0.0
    for ch in txt:
        if ch in wide_chars:
            total += 0.86 if ch.isupper() else 0.72
        elif ch in narrow_chars:
            total += 0.36
        elif ch.isupper():
            total += 0.68
        elif ch.isdigit():
            total += 0.60
        else:
            total += 0.54
    return total * sz * float(weight_mult)


def _compute_frame_bounds(frame_mode_idx, aspect_ratio):
    """Compute safe normalized Fusion bounds for horizontal/vertical frames."""
    idx = max(0, min(int(frame_mode_idx or 0), len(FRAME_MODES) - 1))
    mode_key = FRAME_MODES[idx][1]
    ar = max(0.25, float(aspect_ratio or 1.7778))

    if mode_key == "auto":
        if ar >= 1.05:
            return {
                "min_x": 0.10, "max_x": 0.90, "max_line_w": 0.76,
                "min_y": 0.08, "max_y": 0.92, "size_mult": 1.0,
                "inner_w": 1.0, "inner_h": 1.0,
            }
        return {
            "min_x": 0.08, "max_x": 0.92, "max_line_w": 0.80,
            "min_y": 0.16, "max_y": 0.86, "size_mult": 1.12,
            "inner_w": 1.0, "inner_h": 1.0,
        }

    if mode_key == "horiz_16_9":
        if ar >= 1.0:
            return {
                "min_x": 0.08, "max_x": 0.92, "max_line_w": 0.80,
                "min_y": 0.08, "max_y": 0.92, "size_mult": 1.0,
                "inner_w": 1.0, "inner_h": 1.0,
            }
        inner_h = _clamp(ar / (16.0 / 9.0), 0.25, 1.0)
        return {
            "min_x": 0.08, "max_x": 0.92, "max_line_w": 0.80,
            "min_y": 0.5 - inner_h * 0.42, "max_y": 0.5 + inner_h * 0.42,
            "size_mult": 1.0, "inner_w": 1.0, "inner_h": inner_h,
        }

    if mode_key == "vert_9_16":
        if ar > 0.72:
            inner_w = _clamp((9.0 / 16.0) / ar, 0.22, 1.0)
            pad_x = inner_w * 0.08
            return {
                "min_x": 0.5 - inner_w * 0.5 + pad_x,
                "max_x": 0.5 + inner_w * 0.5 - pad_x,
                "max_line_w": max(0.16, inner_w * 0.82),
                "min_y": 0.16, "max_y": 0.86,
                "size_mult": 1.12 * inner_w,
                "inner_w": inner_w, "inner_h": 1.0,
            }
        return {
            "min_x": 0.08, "max_x": 0.92, "max_line_w": 0.80,
            "min_y": 0.16, "max_y": 0.86, "size_mult": 1.12,
            "inner_w": 1.0, "inner_h": 1.0,
        }

    if mode_key == "vert_in_16_9":
        inner_w = _clamp((9.0 / 16.0) / max(ar, 9.0 / 16.0), 0.22, 1.0)
        pad_x = inner_w * 0.08
        return {
            "min_x": 0.5 - inner_w * 0.5 + pad_x,
            "max_x": 0.5 + inner_w * 0.5 - pad_x,
            "max_line_w": max(0.16, inner_w * 0.82),
            "min_y": 0.16, "max_y": 0.86,
            "size_mult": 1.12 * inner_w,
            "inner_w": inner_w, "inner_h": 1.0,
        }

    if mode_key == "feed_4_5":
        inner_w = _clamp((4.0 / 5.0) / ar, 0.30, 1.0) if ar > 0.88 else 1.0
        pad_x = inner_w * 0.09
        return {
            "min_x": 0.5 - inner_w * 0.5 + pad_x,
            "max_x": 0.5 + inner_w * 0.5 - pad_x,
            "max_line_w": max(0.22, inner_w * 0.80),
            "min_y": 0.12, "max_y": 0.88,
            "size_mult": 1.06 * inner_w,
            "inner_w": inner_w, "inner_h": 1.0,
        }

    return {
        "min_x": 0.20, "max_x": 0.80, "max_line_w": 0.56,
        "min_y": 0.10, "max_y": 0.90, "size_mult": 0.92,
        "inner_w": 0.65, "inner_h": 1.0,
    }


def _place_words_randomly(measured, bounds, aspect_ratio, layout_ctx, word_sp_mult=1.0, line_sp_mult=1.0):
    """Scatter each word randomly inside safe frame bounds with AABB collision check."""
    rng = layout_ctx.get("rng") if layout_ctx else random.Random()
    prev_anchor = layout_ctx.get("prev_anchor") if layout_ctx else None

    frame_w = max(0.08, bounds["max_x"] - bounds["min_x"])
    frame_h = max(0.10, bounds["max_y"] - bounds["min_y"])
    max_word_w = frame_w * (0.88 if len(measured) <= 2 else 0.72)
    max_word_h = frame_h * (0.48 if len(measured) <= 2 else 0.34)

    items = []
    for idx, it in enumerate(measured):
        sz = it["size"]
        w = it["w"]
        h = sz * aspect_ratio * 0.85
        shrink = 1.0
        if w > max_word_w and w > 1e-4:
            shrink = min(shrink, max_word_w / w)
        if h > max_word_h and h > 1e-4:
            shrink = min(shrink, max_word_h / h)
        items.append(
            {
                "orig_idx": idx,
                "text": it["text"],
                "role": it["role"],
                "hollow": it.get("hollow", False),
                "size": sz * shrink,
                "w": w * shrink,
                "h": h * shrink,
                "start": it["start"],
                "end": it["end"],
            }
        )

    order = sorted(range(len(items)), key=lambda i: items[i]["w"] * items[i]["h"], reverse=True)
    pad_x = max(0.010, 0.022 * bounds["inner_w"] * word_sp_mult)
    pad_y = max(0.012, 0.024 * line_sp_mult)
    placed_boxes = []
    coords = [None] * len(items)

    for oi in order:
        it = items[oi]
        hw = it["w"] * 0.5
        hh = it["h"] * 0.5
        x_lo = bounds["min_x"] + hw
        x_hi = bounds["max_x"] - hw
        y_lo = bounds["min_y"] + hh
        y_hi = bounds["max_y"] - hh
        if x_lo > x_hi:
            x_lo = x_hi = 0.5 * (bounds["min_x"] + bounds["max_x"])
        if y_lo > y_hi:
            y_lo = y_hi = 0.5 * (bounds["min_y"] + bounds["max_y"])

        valid_candidates = []
        for _ in range(95):
            cx = rng.uniform(x_lo, x_hi)
            cy = rng.uniform(y_lo, y_hi)
            collides = False
            for (bx, by, bhw, bhh) in placed_boxes:
                if abs(cx - bx) < (hw + bhw + pad_x) and abs(cy - by) < (hh + bhh + pad_y):
                    collides = True
                    break
            if not collides:
                valid_candidates.append((cx, cy))
                if len(valid_candidates) >= 8:
                    break

        if not valid_candidates:
            return None

        if placed_boxes:
            best_pt = max(
                valid_candidates,
                key=lambda pt: min(math.hypot(pt[0] - bx, pt[1] - by) for (bx, by, _, _) in placed_boxes),
            )
        elif prev_anchor is not None:
            best_pt = max(
                valid_candidates,
                key=lambda pt: math.hypot(pt[0] - prev_anchor[0], pt[1] - prev_anchor[1]),
            )
        else:
            best_pt = valid_candidates[0]

        placed_boxes.append((best_pt[0], best_pt[1], hw, hh))
        coords[oi] = best_pt

    placed = []
    sum_x = 0.0
    sum_y = 0.0
    for idx, it in enumerate(items):
        cx, cy = coords[idx]
        sum_x += cx
        sum_y += cy
        placed.append(
            {
                "text": it["text"],
                "role": it["role"],
                "hollow": it.get("hollow", False),
                "size": it["size"],
                "cx": cx,
                "cy": cy,
                "start": it["start"],
                "end": it["end"],
            }
        )

    if layout_ctx is not None and placed:
        layout_ctx["prev_anchor"] = (sum_x / len(placed), sum_y / len(placed))
    return placed


def _compute_word_layout(role_words, state, aspect_ratio, phrase_idx=0, layout_ctx=None):
    """Compute 2D Fusion coordinates across all 7 layout modes with Line & Word Spacing."""
    bounds = _compute_frame_bounds(state.get("frame_mode_idx", 0), aspect_ratio)
    layout_idx = max(0, min(int(state.get("layout_mode_idx", 0)), len(LAYOUT_MODES) - 1))
    layout_key = LAYOUT_MODES[layout_idx][1]

    g_scale = state.get("global_scale", 100) / 100.0
    small_mult = state.get("small_scale", 72) / 100.0
    line_sp = max(0.45, state.get("line_spacing", 100) / 100.0)
    word_sp = max(0.0, state.get("word_spacing", 100) / 100.0)

    base_sz = 0.052 * g_scale * bounds["size_mult"]

    case_mode = int(state.get("case_mode_idx", 0))
    base_font_w = _font_width_multiplier(state.get("base_font", "Montserrat"))
    base_w_mult = _style_width_multiplier(state.get("base_style", "Regular")) * base_font_w

    measured = []
    for rw in role_words:
        txt = rw["text"]
        role = rw["role"]
        is_h = _is_hero_role(role)
        if case_mode == 1:
            txt = txt.upper()
        elif case_mode == 0 and is_h:
            txt = txt.upper()
        elif case_mode == 3:
            txt = txt.lower()

        if is_h:
            h_font, h_style, _, h_boost_pct = _get_hero_props(state, role)
            f_w = _font_width_multiplier(h_font)
            w_mult = _style_width_multiplier(h_style) * f_w
            sz = base_sz * (h_boost_pct / 100.0)
        elif role == "small":
            sz = base_sz * small_mult
            w_mult = base_w_mult
            f_w = base_font_w
        else:
            sz = base_sz
            w_mult = base_w_mult
            f_w = base_font_w

        w_norm = _estimate_word_width_norm(txt, sz, weight_mult=w_mult)
        is_hol_w = _is_word_hollow(role, bool(rw.get("hollow", False)), state)
        if is_hol_w:
            w_norm *= 1.06
        space_norm = sz * 0.34 * f_w * word_sp
        measured.append(
            {
                "text": txt,
                "role": role,
                "hollow": bool(rw.get("hollow", False)),
                "size": sz,
                "w": w_norm,
                "sp": space_norm,
                "start": rw["start"],
                "end": rw["end"],
            }
        )

    if not measured:
        return []

    if layout_key == "random_words":
        scattered = _place_words_randomly(
            measured, bounds, aspect_ratio, layout_ctx, word_sp_mult=word_sp, line_sp_mult=line_sp
        )
        if scattered is not None:
            return scattered
        layout_key = "stacked"

    max_line_w = bounds["max_line_w"]
    hero_giant_max_w = min(0.95, bounds["inner_w"] * 0.94)
    lines = []

    if layout_key == "single_line":
        lines = [list(measured)]
    elif layout_key in ("stacked", "staircase"):
        lines = [[item] for item in measured]
    elif layout_key == "hero_break":
        cur_line = []
        cur_w = 0.0
        for item in measured:
            if _is_hero_role(item["role"]):
                if cur_line:
                    lines.append(cur_line)
                    cur_line = []
                    cur_w = 0.0
                lines.append([item])
            else:
                add_w = item["w"] + (item["sp"] if cur_line else 0.0)
                if cur_line and (cur_w + add_w > max_line_w):
                    lines.append(cur_line)
                    cur_line = [item]
                    cur_w = item["w"]
                else:
                    cur_line.append(item)
                    cur_w += add_w
        if cur_line:
            lines.append(cur_line)
    else:
        cur_line = []
        cur_w = 0.0
        for item in measured:
            add_w = item["w"] + (item["sp"] if cur_line else 0.0)
            if cur_line and (cur_w + add_w > max_line_w):
                lines.append(cur_line)
                cur_line = [item]
                cur_w = item["w"]
            else:
                cur_line.append(item)
                cur_w += add_w
        if cur_line:
            lines.append(cur_line)

    for ln in lines:
        is_dedicated_hero = (layout_key == "hero_break" and len(ln) == 1 and _is_hero_role(ln[0]["role"]))
        limit_w = hero_giant_max_w if is_dedicated_hero else max_line_w
        row_w = sum(it["w"] for it in ln) + sum(it["sp"] for it in ln[:-1])
        if row_w > limit_w and row_w > 1e-4:
            shrink = limit_w / row_w
            for it in ln:
                it["size"] *= shrink
                it["w"] *= shrink
                it["sp"] *= shrink

    line_heights = [max(it["size"] for it in ln) * aspect_ratio * 0.90 * line_sp for ln in lines]
    total_h = sum(line_heights)
    avail_h = max(0.10, bounds["max_y"] - bounds["min_y"])

    if total_h > avail_h and total_h > 1e-4:
        v_shrink = avail_h / total_h
        for ln in lines:
            for it in ln:
                it["size"] *= v_shrink
                it["w"] *= v_shrink
                it["sp"] *= v_shrink
        line_heights = [lh * v_shrink for lh in line_heights]
        total_h = sum(line_heights)

    frame_w = max(0.05, bounds["max_x"] - bounds["min_x"])
    frame_cx = 0.5 * (bounds["min_x"] + bounds["max_x"])
    max_row_w = max(
        (sum(it["w"] for it in ln) + sum(it["sp"] for it in ln[:-1])) for ln in lines
    )

    if layout_key == "random_phrase":
        rng = layout_ctx.get("rng") if layout_ctx else random.Random()
        prev_anchor = layout_ctx.get("prev_anchor") if layout_ctx else None

        ax_lo = bounds["min_x"] + max_row_w * 0.5
        ax_hi = bounds["max_x"] - max_row_w * 0.5
        ay_lo = bounds["min_y"] + total_h * 0.5
        ay_hi = bounds["max_y"] - total_h * 0.5
        if ax_lo > ax_hi:
            ax_lo = ax_hi = frame_cx
        if ay_lo > ay_hi:
            ay_lo = ay_hi = 0.5 * (bounds["min_y"] + bounds["max_y"])

        cands = [(rng.uniform(ax_lo, ax_hi), rng.uniform(ay_lo, ay_hi)) for _ in range(12)]
        if prev_anchor is not None:
            anchor_x, anchor_y = max(
                cands, key=lambda pt: math.hypot(pt[0] - prev_anchor[0], pt[1] - prev_anchor[1])
            )
        else:
            anchor_x, anchor_y = cands[0]

        if layout_ctx is not None:
            layout_ctx["prev_anchor"] = (anchor_x, anchor_y)
    else:
        pos_x_norm = state.get("pos_x", 50) / 100.0
        pos_y_norm = state.get("pos_y", 22) / 100.0
        anchor_x = 0.5 + (pos_x_norm - 0.5) * bounds["inner_w"]
        anchor_y = 0.5 + (pos_y_norm - 0.5) * bounds["inner_h"] if bounds["inner_h"] < 0.999 else pos_y_norm

    top_y = anchor_y + total_h * 0.5
    bot_y = anchor_y - total_h * 0.5
    if bot_y < bounds["min_y"]:
        top_y += (bounds["min_y"] - bot_y)
    if top_y > bounds["max_y"]:
        top_y = bounds["max_y"]

    cur_y = top_y
    placed = []
    n_lines = len(lines)

    for ln_idx, (ln, lh) in enumerate(zip(lines, line_heights)):
        row_y = cur_y - lh * 0.5
        cur_y -= lh

        row_w = sum(it["w"] for it in ln) + sum(it["sp"] for it in ln[:-1])

        if layout_key == "staircase" and n_lines > 1:
            t_step = float(ln_idx) / float(n_lines - 1)
            if phrase_idx % 2 == 1:
                t_step = 1.0 - t_step
            left_x = bounds["min_x"] + frame_w * 0.06
            right_x = bounds["max_x"] - frame_w * 0.06 - row_w
            if right_x <= left_x:
                start_x = frame_cx - row_w * 0.5
            else:
                start_x = left_x + (right_x - left_x) * t_step
        elif row_w >= frame_w:
            start_x = frame_cx - row_w * 0.5
        else:
            start_x = anchor_x - row_w * 0.5
            if start_x < bounds["min_x"]:
                start_x = bounds["min_x"]
            elif start_x + row_w > bounds["max_x"]:
                start_x = max(bounds["min_x"], bounds["max_x"] - row_w)

        cx_cursor = start_x
        for it in ln:
            word_cx = cx_cursor + it["w"] * 0.5
            placed.append(
                {
                    "text": it["text"],
                    "role": it["role"],
                    "hollow": it.get("hollow", False),
                    "size": it["size"],
                    "cx": word_cx,
                    "cy": row_y,
                    "start": it["start"],
                    "end": it["end"],
                }
            )
            cx_cursor += it["w"] + it["sp"]

    return placed


def _set_input_safe(tool, inp_id, val, t=0):
    try:
        tool.SetInput(inp_id, val, t)
    except Exception:
        try:
            tool[inp_id] = val
        except Exception:
            pass


def _norm_style_key(s):
    return re.sub(r"[\s\-_]+", "", str(s or "").strip().lower())


def get_system_font_map(fusion_obj):
    """Query DaVinci Resolve Fusion FontManager for installed font families and styles."""
    font_map = {}
    if fusion_obj is None:
        return font_map
    try:
        fm = getattr(fusion_obj, "FontManager", None)
        if fm is None:
            return font_map
        raw_list = fm.GetFontList() or {}
        if isinstance(raw_list, dict):
            for fam, styles_obj in raw_list.items():
                fam_str = str(fam or "").strip()
                if not fam_str:
                    continue
                styles_map = {}
                if isinstance(styles_obj, dict):
                    for st_name in styles_obj.keys():
                        st_str = str(st_name or "").strip()
                        if st_str:
                            styles_map[_norm_style_key(st_str)] = st_str
                elif isinstance(styles_obj, (list, tuple)):
                    for st_name in styles_obj:
                        st_str = str(st_name or "").strip()
                        if st_str:
                            styles_map[_norm_style_key(st_str)] = st_str
                font_map[fam_str.lower()] = (fam_str, styles_map)
    except Exception:
        pass
    return font_map


def resolve_font_and_style(font_name, style_name, font_map=None):
    """Resolve (font_family, font_style) against installed system fonts in Resolve."""
    fam_req = str(font_name or "Arial").strip()
    st_req = str(style_name or "Regular").strip()
    if not font_map:
        return fam_req, st_req

    candidates = STYLE_FALLBACKS.get(st_req, [st_req, "Regular"])
    fam_key = fam_req.lower()

    for cand in candidates:
        cand_low = cand.lower()
        if cand_low in ("regular", "normal", "book"):
            break
        if fam_key in font_map:
            exact_fam, st_map = font_map[fam_key]
            nk = _norm_style_key(cand)
            if nk in st_map:
                return exact_fam, st_map[nk]
        for sep in (" ", "-"):
            split_key = ("%s%s%s" % (fam_key, sep, cand_low)).strip()
            if split_key in font_map:
                split_fam, split_styles = font_map[split_key]
                want_italic = "italic" in st_req.lower()
                if want_italic and "italic" in split_styles:
                    return split_fam, split_styles["italic"]
                if "regular" in split_styles:
                    return split_fam, split_styles["regular"]
                if split_styles:
                    return split_fam, next(iter(split_styles.values()))
                return split_fam, "Regular"

    if fam_key not in font_map:
        for fb in ("segoe ui", "arial", "helvetica", "roboto", "verdana"):
            if fb in font_map:
                fam_key = fb
                break
        else:
            return fam_req, st_req

    exact_fam, st_map = font_map[fam_key]
    for cand in candidates:
        nk = _norm_style_key(cand)
        if nk in st_map:
            return exact_fam, st_map[nk]

    if "regular" in st_map:
        return exact_fam, st_map["regular"]
    if st_map:
        return exact_fam, next(iter(st_map.values()))
    return exact_fam, "Regular"


def _apply_safe_font(txt_tool, font_name, style_name, font_map=None):
    """Apply font family & weight safely with Resolve FontManager fallback."""
    resolved_font, resolved_style = resolve_font_and_style(font_name, style_name, font_map=font_map)
    _set_input_safe(txt_tool, "Font", resolved_font, 0)
    try:
        txt_tool.SetInput("Style", resolved_style, 0)
    except Exception:
        _set_input_safe(txt_tool, "Style", "Regular", 0)


def _ease_out_back_points(t0, t1, v_start, v_peak, v_end):
    dur = max(2.0, t1 - t0)
    return [
        (t0, v_start),
        (t0 + dur * 0.58, v_peak),
        (t1, v_end),
    ]


def _ease_out_cubic_points(t0, t1, v_start, v_end):
    dur = max(2.0, t1 - t0)
    pts = []
    for k in (0.0, 0.35, 0.70, 1.0):
        e = 1.0 - (1.0 - k) ** 3
        pts.append((t0 + dur * k, v_start + (v_end - v_start) * e))
    return pts


def _dedupe_time_points(points):
    by_t = {}
    for t_rel, val in points:
        by_t[round(float(t_rel), 4)] = float(val)
    return sorted(by_t.items(), key=lambda kv: kv[0])


def _attach_verified_spline(comp, tool, inp_id, points, comp_start, fallback_val=1.0):
    pts = _dedupe_time_points(points)
    if not pts:
        return
    try:
        tool.AddModifier(inp_id, "BezierSpline")
        for (t_rel, val) in pts:
            tool.SetInput(inp_id, float(val), float(comp_start + t_rel))
        last_t, last_v = pts[-1]
        chk = tool.GetInput(inp_id, float(comp_start + last_t))
        if chk is None or (abs(float(last_v) - float(fallback_val)) < 0.05 and float(chk) < 0.01 and fallback_val > 0.1):
            tool.ConnectInput(inp_id, None)
            _set_input_safe(tool, inp_id, fallback_val, 0)
    except Exception:
        try:
            tool.ConnectInput(inp_id, None)
        except Exception:
            pass
        _set_input_safe(tool, inp_id, fallback_val, 0)


def _attach_verified_slide(comp, tool, inp_id, fixed_x, y_points, comp_start, fallback_y=0.5):
    pts = _dedupe_time_points(y_points)
    if not pts:
        return
    try:
        tool.AddModifier(inp_id, "Path")
        for (t_rel, yv) in pts:
            tool.SetInput(inp_id, {1: float(fixed_x), 2: float(yv)}, float(comp_start + t_rel))
    except Exception:
        try:
            tool.ConnectInput(inp_id, None)
        except Exception:
            pass
        _set_input_safe(tool, inp_id, {1: float(fixed_x), 2: float(fallback_y)}, 0)


def _attach_verified_xy_path(comp, tool, inp_id, xy_points, comp_start, fallback_xy=(0.5, 0.5)):
    if not xy_points:
        return
    by_t = {}
    for t_rel, xv, yv in xy_points:
        by_t[round(float(t_rel), 4)] = (float(xv), float(yv))
    pts = sorted(by_t.items(), key=lambda kv: kv[0])
    try:
        tool.AddModifier(inp_id, "Path")
        for t_rel, (xv, yv) in pts:
            tool.SetInput(inp_id, {1: xv, 2: yv}, float(comp_start + t_rel))
    except Exception:
        try:
            tool.ConnectInput(inp_id, None)
        except Exception:
            pass
        _set_input_safe(tool, inp_id, {1: float(fallback_xy[0]), 2: float(fallback_xy[1])}, 0)


def build_phrase_fusion_comp(comp, phrase, state, fps, width, height, phrase_idx=0, font_map=None, layout_ctx=None):
    """Populate a DaVinci Resolve FusionComp with mixed-size animated Text+ nodes."""
    aspect = float(width) / float(max(1, height))
    local_state = dict(state)
    if state.get("dynamic_alt", False):
        local_state["pos_x"] = 34 if (phrase_idx % 2 == 0) else 66

    placed_words = _compute_word_layout(
        phrase["words"], local_state, aspect, phrase_idx=phrase_idx, layout_ctx=layout_ctx
    )
    if not placed_words:
        return

    comp.Lock()
    try:
        try:
            comp.SetPrefs(
                {
                    "Comp.FrameFormat.Width": int(width),
                    "Comp.FrameFormat.Height": int(height),
                    "Comp.FrameFormat.Rate": float(fps),
                }
            )
        except Exception:
            pass

        try:
            comp_start = float(comp.GetAttrs().get("COMPN_RenderStart", 0))
        except Exception:
            comp_start = 0.0

        media_out = comp.FindTool("MediaOut1")
        if media_out is None:
            mo_list = comp.GetToolList(False, "MediaOut") or {}
            for t in mo_list.values():
                media_out = t
                break
        if media_out is None:
            media_out = comp.AddTool("MediaOut")
        _set_input_safe(media_out, "Index", "0", 0)

        try:
            mo_name = media_out.GetAttrs().get("TOOLS_Name", "MediaOut1")
            all_tools = comp.GetToolList(False) or {}
            for tool_obj in list(all_tools.values()):
                try:
                    t_name = tool_obj.GetAttrs().get("TOOLS_Name", "")
                    if t_name != mo_name:
                        tool_obj.Delete()
                except Exception:
                    pass
        except Exception:
            pass

        bg = comp.AddTool("Background")
        _set_input_safe(bg, "UseFrameFormatSettings", 0, 0)
        _set_input_safe(bg, "Width", int(width), 0)
        _set_input_safe(bg, "Height", int(height), 0)
        _set_input_safe(bg, "TopLeftRed", 0.0, 0)
        _set_input_safe(bg, "TopLeftGreen", 0.0, 0)
        _set_input_safe(bg, "TopLeftBlue", 0.0, 0)
        _set_input_safe(bg, "TopLeftAlpha", 0.0, 0)

        prev_node = bg
        p_start = phrase["start"]
        anim_idx = int(state.get("anim_idx", 0))
        base_font = state.get("base_font", "Montserrat")
        base_style = state.get("base_style", "ExtraBold")
        base_col = state.get("base_color", [1.0, 1.0, 1.0])
        box_col = state.get("box_color", [0.92, 0.13, 0.15])
        outline_amt = state.get("outline", 25) / 100.0
        shadow_amt = state.get("shadow", 65) / 100.0
        box_hero = bool(state.get("box_hero", False))

        anim_in_frames = max(4.0, round(fps * 0.16))

        for w_idx, pw in enumerate(placed_words):
            txt = comp.AddTool("TextPlus")
            _set_input_safe(txt, "UseFrameFormatSettings", 0, 0)
            _set_input_safe(txt, "Width", int(width), 0)
            _set_input_safe(txt, "Height", int(height), 0)
            _set_input_safe(txt, "StyledText", pw["text"], 0)

            role = pw["role"]
            is_hero = _is_hero_role(role)
            if is_hero:
                w_font, w_style, col, _ = _get_hero_props(state, role)
            else:
                w_font, w_style, col = base_font, base_style, base_col

            _apply_safe_font(txt, w_font, w_style, font_map=font_map)
            _set_input_safe(txt, "Size", float(pw["size"]), 0)
            _set_input_safe(txt, "Center", {1: float(pw["cx"]), 2: float(pw["cy"])}, 0)

            is_hollow = _is_word_hollow(role, pw.get("hollow", False), state)
            hollow_thick = 0.013 + outline_amt * 0.026
            if is_hollow:
                # Sama ramka bez wypelnienia: cienki, ostry obrys (Element 2) + lekki odstep liter
                _set_input_safe(txt, "CharacterSpacing", 1.05, 0)
                _set_input_safe(txt, "Enabled1", 0, 0)
                _set_input_safe(txt, "Alpha1", 0.0, 0)
                _set_input_safe(txt, "Enabled2", 1, 0)
                _set_input_safe(txt, "ElementShape2", 1, 0)
                _set_input_safe(txt, "OutsideOnly2", 1, 0)
                _set_input_safe(txt, "JoinStyle2", 2, 0)
                _set_input_safe(txt, "Thickness2", hollow_thick, 0)
                _set_input_safe(txt, "Red2", float(col[0]), 0)
                _set_input_safe(txt, "Green2", float(col[1]), 0)
                _set_input_safe(txt, "Blue2", float(col[2]), 0)
                _set_input_safe(txt, "Alpha2", 1.0, 0)
            else:
                _set_input_safe(txt, "Enabled1", 1, 0)
                _set_input_safe(txt, "Red1", float(col[0]), 0)
                _set_input_safe(txt, "Green1", float(col[1]), 0)
                _set_input_safe(txt, "Blue1", float(col[2]), 0)
                _set_input_safe(txt, "Alpha1", 1.0, 0)

                if outline_amt > 0.02:
                    _set_input_safe(txt, "Enabled2", 1, 0)
                    _set_input_safe(txt, "Thickness2", 0.04 + outline_amt * 0.14, 0)
                    _set_input_safe(txt, "Red2", 0.04, 0)
                    _set_input_safe(txt, "Green2", 0.04, 0)
                    _set_input_safe(txt, "Blue2", 0.06, 0)
                    _set_input_safe(txt, "Alpha2", 0.95, 0)

            if shadow_amt > 0.02:
                _set_input_safe(txt, "Enabled3", 1, 0)
                if is_hollow:
                    # Dla samej ramki cien tez musi byc obrysem (ElementShape3=1), inaczej zamaluje srodek liter
                    _set_input_safe(txt, "ElementShape3", 1, 0)
                    _set_input_safe(txt, "OutsideOnly3", 1, 0)
                    _set_input_safe(txt, "Thickness3", hollow_thick, 0)
                    _set_input_safe(txt, "Alpha3", 0.25 + shadow_amt * 0.40, 0)
                else:
                    _set_input_safe(txt, "ElementShape3", 0, 0)
                    _set_input_safe(txt, "Alpha3", 0.35 + shadow_amt * 0.55, 0)
                _set_input_safe(txt, "Red3", 0.0, 0)
                _set_input_safe(txt, "Green3", 0.0, 0)
                _set_input_safe(txt, "Blue3", 0.0, 0)
                _set_input_safe(txt, "SoftnessX3", 2.0 + shadow_amt * 6.0, 0)
                _set_input_safe(txt, "SoftnessY3", 2.0 + shadow_amt * 6.0, 0)
                _set_input_safe(txt, "Offset3", {1: 0.004, 2: -0.007}, 0)

            if anim_idx == 12:
                # Karaoke Box (Przeskakujacy Prostokat): solid colored box behind active spoken word
                _set_input_safe(txt, "Enabled4", 1, 0)
                _set_input_safe(txt, "ElementShape4", 2, 0)
                _set_input_safe(txt, "Level4", 2, 0)
                _set_input_safe(txt, "ExtendHorizontal4", 0.22, 0)
                _set_input_safe(txt, "ExtendVertical4", 0.14, 0)
                _set_input_safe(txt, "Round4", 0.10, 0)
                _set_input_safe(txt, "Red4", float(box_col[0]), 0)
                _set_input_safe(txt, "Green4", float(box_col[1]), 0)
                _set_input_safe(txt, "Blue4", float(box_col[2]), 0)
                _set_input_safe(txt, "Alpha4", 0.96, 0)
            elif box_hero and is_hero:
                _set_input_safe(txt, "Enabled4", 1, 0)
                _set_input_safe(txt, "ElementShape4", 2, 0)
                _set_input_safe(txt, "Level4", 2, 0)
                _set_input_safe(txt, "ExtendHorizontal4", 0.26, 0)
                _set_input_safe(txt, "ExtendVertical4", 0.15, 0)
                _set_input_safe(txt, "Round4", 0.20, 0)
                _set_input_safe(txt, "Red4", float(box_col[0]), 0)
                _set_input_safe(txt, "Green4", float(box_col[1]), 0)
                _set_input_safe(txt, "Blue4", float(box_col[2]), 0)
                _set_input_safe(txt, "Alpha4", 0.90, 0)

            w_in = max(0.0, round((pw["start"] - p_start) * fps))
            w_out = max(w_in + 3.0, round((pw["end"] - p_start) * fps))

            xf = comp.AddTool("Transform")
            xf.ConnectInput("Input", txt)
            _set_input_safe(xf, "Center", {1: 0.5, 2: 0.5}, 0)
            _set_input_safe(xf, "Pivot", {1: float(pw["cx"]), 2: float(pw["cy"])}, 0)
            _set_input_safe(xf, "Size", 1.0, 0)
            _set_input_safe(xf, "Angle", 0.0, 0)
            _set_input_safe(xf, "Blend", 1.0, 0)
            fg_node = xf

            if anim_idx == 0:
                t_pre = max(0.0, w_in - 1.0)
                pts = _ease_out_back_points(t_pre, w_in + anim_in_frames, 0.05, 1.14 if is_hero else 1.08, 1.0)
                _attach_verified_spline(comp, xf, "Size", pts, comp_start, fallback_val=1.0)
                if w_in > 0.5:
                    _attach_verified_spline(
                        comp, xf, "Blend", [(0.0, 0.0), (t_pre, 0.0), (w_in + 1.5, 1.0)], comp_start, fallback_val=1.0
                    )

            elif anim_idx == 1:
                t_pre = max(0.0, w_in - 1.0)
                y_pts = _ease_out_cubic_points(t_pre, w_in + anim_in_frames, 0.445, 0.5)
                _attach_verified_slide(comp, xf, "Center", 0.5, y_pts, comp_start, fallback_y=0.5)
                b_pts = (
                    [(0.0, 0.0), (t_pre, 0.0), (w_in + anim_in_frames * 0.7, 1.0)]
                    if w_in > 0.5
                    else [(0.0, 0.0), (anim_in_frames * 0.7, 1.0)]
                )
                _attach_verified_spline(comp, xf, "Blend", b_pts, comp_start, fallback_val=1.0)

            elif anim_idx == 2:
                t_pre = max(0.0, w_in - 1.0)
                s_pts = [
                    (0.0, 0.94),
                    (t_pre, 0.94),
                    (w_in + 2.0, 1.16 if is_hero else 1.10),
                    (w_out, 1.12 if is_hero else 1.06),
                    (w_out + 2.5, 0.96),
                ]
                _attach_verified_spline(comp, xf, "Size", s_pts, comp_start, fallback_val=1.0)
                b_pts = [
                    (0.0, 0.48),
                    (t_pre, 0.48),
                    (w_in + 1.5, 1.0),
                    (w_out, 1.0),
                    (w_out + 2.0, 0.78),
                ]
                _attach_verified_spline(comp, xf, "Blend", b_pts, comp_start, fallback_val=1.0)

            elif anim_idx == 3:
                t_pre = max(0.0, w_in - 1.0)
                tilt_from = -8.0 if (w_idx % 2 == 0) else 8.0
                s_pts = _ease_out_back_points(t_pre, w_in + anim_in_frames, 0.1, 1.12, 1.0)
                a_pts = _ease_out_cubic_points(t_pre, w_in + anim_in_frames, tilt_from, 0.0)
                _attach_verified_spline(comp, xf, "Size", s_pts, comp_start, fallback_val=1.0)
                _attach_verified_spline(comp, xf, "Angle", a_pts, comp_start, fallback_val=0.0)
                if w_in > 0.5:
                    _attach_verified_spline(
                        comp, xf, "Blend", [(0.0, 0.0), (t_pre, 0.0), (w_in + 1.5, 1.0)], comp_start, fallback_val=1.0
                    )

            elif anim_idx == 4:
                t_pre = max(0.0, w_in - 1.0)
                b_pts = (
                    [(0.0, 0.0), (t_pre, 0.0), (w_in + anim_in_frames, 1.0)]
                    if w_in > 0.5
                    else [(0.0, 0.0), (anim_in_frames, 1.0)]
                )
                _attach_verified_spline(comp, xf, "Blend", b_pts, comp_start, fallback_val=1.0)

            elif anim_idx == 6:
                n_chars = max(1, len(pw["text"]))
                word_span = max(2.5, w_out - w_in)
                # Finish typing slightly faster so the complete word stays readable before clip ends
                type_dur = max(2.0, min(max(3.0, word_span * 0.62), n_chars * max(1.0, fps * 0.042)))
                _set_input_safe(txt, "Start", 0.0, 0)
                end_pts = (
                    [(0.0, 0.0), (w_in, 0.0), (w_in + type_dur, 1.0)]
                    if w_in > 0.5
                    else [(0.0, 0.0), (type_dur, 1.0)]
                )
                _attach_verified_spline(comp, txt, "End", end_pts, comp_start, fallback_val=1.0)
                if w_in > 0.5:
                    _attach_verified_spline(
                        comp, xf, "Blend", [(0.0, 0.0), (max(0.0, w_in - 0.5), 0.0), (w_in, 1.0)], comp_start, fallback_val=1.0
                    )

            elif anim_idx == 7:
                n_chars = max(1, len(pw["text"]))
                word_span = max(2.5, w_out - w_in)
                type_dur = max(2.0, min(max(3.0, word_span * 0.55), n_chars * max(0.85, fps * 0.034)))
                _set_input_safe(txt, "Start", 0.0, 0)
                end_pts = (
                    [(0.0, 0.0), (w_in, 0.0), (w_in + type_dur, 1.0)]
                    if w_in > 0.5
                    else [(0.0, 0.0), (type_dur, 1.0)]
                )
                _attach_verified_spline(comp, txt, "End", end_pts, comp_start, fallback_val=1.0)
                if w_in > 0.5:
                    _attach_verified_spline(
                        comp, xf, "Blend", [(0.0, 0.0), (max(0.0, w_in - 0.5), 0.0), (w_in, 1.0)], comp_start, fallback_val=1.0
                    )
                if is_hero:
                    t_pre = max(0.0, w_in - 0.5)
                    s_pts = _ease_out_back_points(t_pre, w_in + max(4.0, type_dur), 0.88, 1.15, 1.0)
                    _attach_verified_spline(comp, xf, "Size", s_pts, comp_start, fallback_val=1.0)

            elif anim_idx == 8:
                t_pre = max(0.0, w_in - 1.0)
                start_sc = 1.72 if is_hero else 1.45
                slam_dur = max(3.5, anim_in_frames * 0.85)
                s_pts = [
                    (t_pre, start_sc),
                    (t_pre + slam_dur * 0.65, 0.96),
                    (t_pre + slam_dur, 1.0),
                ]
                _attach_verified_spline(comp, xf, "Size", s_pts, comp_start, fallback_val=1.0)
                b_pts = (
                    [(0.0, 0.0), (t_pre, 0.0), (w_in + 1.5, 1.0)]
                    if w_in > 0.5
                    else [(0.0, 0.0), (1.5, 1.0)]
                )
                _attach_verified_spline(comp, xf, "Blend", b_pts, comp_start, fallback_val=1.0)

            elif anim_idx == 9:
                t_pre = max(0.0, w_in - 1.0)
                rev_dur = max(5.0, anim_in_frames * 1.35)
                b_pts = (
                    [(0.0, 0.0), (t_pre, 0.0), (w_in + rev_dur * 0.85, 1.0)]
                    if w_in > 0.5
                    else [(0.0, 0.0), (rev_dur * 0.85, 1.0)]
                )
                _attach_verified_spline(comp, xf, "Blend", b_pts, comp_start, fallback_val=1.0)
                s_pts = _ease_out_cubic_points(t_pre, w_in + rev_dur, 0.93, 1.0)
                _attach_verified_spline(comp, xf, "Size", s_pts, comp_start, fallback_val=1.0)
                try:
                    blur_node = comp.AddTool("Blur")
                    blur_node.ConnectInput("Input", xf)
                    _set_input_safe(blur_node, "LockXY", 1, 0)
                    _set_input_safe(blur_node, "XBlurSize", 0.0, 0)
                    bl_pts = _ease_out_cubic_points(t_pre, w_in + rev_dur, 16.0, 0.0)
                    _attach_verified_spline(comp, blur_node, "XBlurSize", bl_pts, comp_start, fallback_val=0.0)
                    fg_node = blur_node
                except Exception:
                    fg_node = xf

            elif anim_idx == 10:
                t_pre = max(0.0, w_in - 1.0)
                b_pts = [
                    (0.0, 0.0),
                    (t_pre, 0.0),
                    (w_in, 1.0),
                    (w_in + 1.0, 0.15),
                    (w_in + 2.0, 0.95),
                    (w_in + 3.0, 0.28),
                    (w_in + 4.0, 1.0),
                ]
                if w_in <= 0.5:
                    b_pts = [
                        (0.0, 0.15),
                        (1.0, 1.0),
                        (2.0, 0.25),
                        (3.0, 0.95),
                        (4.0, 1.0),
                    ]
                _attach_verified_spline(comp, xf, "Blend", b_pts, comp_start, fallback_val=1.0)
                j_dir = 1.0 if (w_idx % 2 == 0) else -1.0
                xy_pts = [
                    (w_in, 0.5 + 0.016 * j_dir, 0.5),
                    (w_in + 1.0, 0.5 - 0.012 * j_dir, 0.503),
                    (w_in + 2.0, 0.5 + 0.007 * j_dir, 0.498),
                    (w_in + 3.5, 0.5, 0.5),
                ]
                _attach_verified_xy_path(comp, xf, "Center", xy_pts, comp_start, fallback_xy=(0.5, 0.5))

            elif anim_idx == 11:
                if w_in > 0.5:
                    _attach_verified_spline(
                        comp, xf, "Blend", [(0.0, 0.0), (max(0.0, w_in - 0.5), 0.0), (w_in, 1.0)], comp_start, fallback_val=1.0
                    )

            elif anim_idx == 12:
                # Animate box visibility so the colored rectangle jumps cleanly word-by-word
                if w_idx + 1 < len(placed_words):
                    next_in = max(w_in + 2.0, round((placed_words[w_idx + 1]["start"] - p_start) * fps))
                else:
                    next_in = None

                try:
                    use_op4 = txt.GetInput("Opacity4", 0) is not None
                except Exception:
                    use_op4 = False
                box_inp = "Opacity4" if use_op4 else "Alpha4"
                on_val = 1.0 if use_op4 else 0.96

                if w_idx == 0 or w_in <= 0.5:
                    box_pts = [(0.0, on_val)]
                    if next_in is not None:
                        box_pts.append((max(0.5, next_in - 1.0), on_val))
                        box_pts.append((next_in, 0.0))
                else:
                    box_pts = [
                        (0.0, 0.0),
                        (max(0.0, w_in - 1.0), 0.0),
                        (w_in, on_val),
                    ]
                    if next_in is not None:
                        box_pts.append((max(w_in + 0.5, next_in - 1.0), on_val))
                        box_pts.append((next_in, 0.0))

                if len(box_pts) > 1:
                    _attach_verified_spline(
                        comp,
                        txt,
                        box_inp,
                        box_pts,
                        comp_start,
                        fallback_val=(on_val if next_in is None else 0.0),
                    )
                else:
                    _set_input_safe(txt, box_inp, on_val, 0)
            
            elif anim_idx in (13, 14, 15, 16, 17):
                t_pre = max(0.0, w_in - 1.0)
                slide_dur = max(6.0, round(fps * 0.26))
                if anim_idx == 13:
                    # Naplyw z prawej krawedzi ekranu
                    start_x, start_y = 1.65, 0.5
                elif anim_idx == 14:
                    # Naplyw z lewej krawedzi ekranu
                    start_x, start_y = -0.65, 0.5
                elif anim_idx == 15:
                    # Naprzemiennie: co drugie slowo z prawej / z lewej
                    start_x = 1.65 if (w_idx % 2 == 0) else -0.65
                    start_y = 0.5
                elif anim_idx == 16:
                    # Krotki, elegancki wjazd z prawej + zanikanie
                    start_x, start_y = 0.62, 0.5
                else:
                    # Wjazd z gory + zanikanie (anim_idx == 17)
                    start_x, start_y = 0.5, 0.56

                # Ustaw pozycje startowa od klatki 0, zeby slowo nie czekalo na docelowym miejscu
                _set_input_safe(xf, "Center", {1: float(start_x), 2: float(start_y)}, 0)
                _set_input_safe(xf, "Blend", 1.0, 0)

                if start_x != 0.5:
                    x_pts = _ease_out_cubic_points(t_pre, w_in + slide_dur, start_x, 0.5)
                    xy_pts = [(0.0, start_x, 0.5)] if t_pre > 0.5 else []
                    xy_pts.extend([(t_rel, xv, 0.5) for (t_rel, xv) in x_pts])
                    _attach_verified_xy_path(comp, xf, "Center", xy_pts, comp_start, fallback_xy=(0.5, 0.5))
                else:
                    y_pts = _ease_out_cubic_points(t_pre, w_in + slide_dur, start_y, 0.5)
                    if t_pre > 0.5:
                        y_pts = [(0.0, start_y)] + y_pts
                    _attach_verified_slide(comp, xf, "Center", 0.5, y_pts, comp_start, fallback_y=0.5)

            mrg = comp.AddTool("Merge")
            mrg.ConnectInput("Background", prev_node)
            mrg.ConnectInput("Foreground", fg_node)
            if anim_idx in (13, 14, 15, 16, 17):
                # Ukrywanie na Merge.Blend gwarantuje 100% przezroczystosci przed wjazdem
                t_pre = max(0.0, w_in - 1.0)
                slide_dur = max(6.0, round(fps * 0.26))
                fade_dur = max(2.0, slide_dur * (0.25 if anim_idx in (13, 14, 15) else 0.70))
                _set_input_safe(mrg, "Blend", 0.0, 0)
                b_pts = (
                    [(0.0, 0.0), (t_pre, 0.0), (w_in + fade_dur, 1.0)]
                    if w_in > 0.5
                    else [(0.0, 0.0), (fade_dur, 1.0)]
                )
                _attach_verified_spline(comp, mrg, "Blend", b_pts, comp_start, fallback_val=1.0)
            prev_node = mrg
        media_out.ConnectInput("Input", prev_node)
    finally:
        comp.Unlock()


def wire_ai_matte_fusion_comp(comp, matte_video_path, width, height, total_frames):
    """Connect an AI-generated grayscale matte (.mov) to MediaIn1 via BetterResize and MatteControl."""
    comp.Lock()
    try:
        try:
            comp_start = int(round(float(comp.GetAttrs().get("COMPN_RenderStart", 0))))
        except Exception:
            comp_start = 0

        mi = comp.FindTool("MediaIn1")
        if mi is None:
            mi_list = comp.GetToolList(False, "MediaIn") or {}
            for t in mi_list.values():
                mi = t
                break
        mo = comp.FindTool("MediaOut1")
        if mo is None:
            mo_list = comp.GetToolList(False, "MediaOut") or {}
            for t in mo_list.values():
                mo = t
                break
        if mi is None or mo is None:
            return False

        ldr = comp.AddTool("Loader")
        _set_input_safe(ldr, "Clip", matte_video_path, 0)
        _set_input_safe(ldr, "GlobalIn", comp_start, 0)
        _set_input_safe(ldr, "GlobalOut", comp_start + max(1, int(total_frames)) - 1, 0)
        _set_input_safe(ldr, "HoldLastFrame", 5000, 0)
        _set_input_safe(ldr, "MissingFrames", 1, 0)

        rsz = comp.AddTool("BetterResize")
        rsz.ConnectInput("Input", ldr)
        _set_input_safe(rsz, "Width", int(width), 0)
        _set_input_safe(rsz, "Height", int(height), 0)
        _set_input_safe(rsz, "KeepFrameAspect", 0, 0)

        mc = comp.AddTool("MatteControl")
        mc.ConnectInput("Background", mi)
        mc.ConnectInput("Foreground", rsz)
        _set_input_safe(mc, "MatteCombine", 4, 0)
        _set_input_safe(mc, "CombineOp", 2, 0)
        _set_input_safe(mc, "PostMultiplyImage", 1, 0)
        mo.ConnectInput("Input", mc)
        return True
    except Exception:
        return False
    finally:
        comp.Unlock()


# ==============================================================================
# 7. DAVINCI RESOLVE BRIDGE (SINGLE CLIP + WHOLE TIMELINE, V2 SUBS, V3 SUBJECT)
# ==============================================================================

def _tc_to_frames(tc_str, fps):
    parts = re.split(r"[:;]", str(tc_str or "").strip())
    if len(parts) != 4:
        return None
    try:
        h, m, s, f = [int(p) for p in parts]
        fps_i = max(1, int(round(float(fps))))
        return ((h * 3600 + m * 60 + s) * fps_i) + f
    except Exception:
        return None


def _is_fela_carrier_item(item):
    """Return True if the timeline item is a Fela/Kapi Open generated subtitle/matte clip."""
    if item is None:
        return False
    try:
        nm = str(item.GetName() or "").strip().lower()
        if any(nm.startswith(p) for p in FELA_CARRIER_PREFIXES):
            return True
        mpi = item.GetMediaPoolItem()
        if mpi is not None:
            fp = os.path.basename(str(mpi.GetClipProperty("File Path") or "")).lower()
            if any(fp.startswith(p) for p in FELA_CARRIER_PREFIXES):
                return True
    except Exception:
        pass
    return False


def _is_item_enabled(item):
    """Return False if a timeline clip is explicitly disabled in DaVinci Resolve."""
    if item is None:
        return False
    try:
        if hasattr(item, "GetClipEnabled"):
            val = item.GetClipEnabled()
            if val is not None:
                return bool(val)
    except Exception:
        pass
    return True


def _is_track_enabled(tl, track_type, track_idx):
    """Return False if a timeline track is muted/disabled in DaVinci Resolve."""
    try:
        if hasattr(tl, "GetIsTrackEnabled"):
            val = tl.GetIsTrackEnabled(track_type, track_idx)
            if val is not None:
                return bool(val)
    except Exception:
        pass
    return True


def get_resolve_context():
    g = globals()
    res = g.get("resolve")
    fus = g.get("fusion") or g.get("fu") or g.get("app")
    bmd_mod = g.get("bmd")

    if res is None and bmd_mod is not None and hasattr(bmd_mod, "scriptapp"):
        try:
            res = bmd_mod.scriptapp("Resolve")
        except Exception:
            pass
    if res is None:
        try:
            import DaVinciResolveScript as dvr
            res = dvr.scriptapp("Resolve")
        except Exception:
            pass
    if fus is None and res is not None:
        try:
            fus = res.Fusion()
        except Exception:
            pass
    if fus is None:
        try:
            import fusionscript as bmd_fs
            fus = bmd_fs.scriptapp("Fusion")
            if bmd_mod is None:
                bmd_mod = bmd_fs
        except Exception:
            pass

    ui = fus.UIManager if fus is not None else None
    disp = None
    if ui is not None:
        if bmd_mod is not None and hasattr(bmd_mod, "UIDispatcher"):
            disp = bmd_mod.UIDispatcher(ui)
        else:
            try:
                import fusionscript as bmd_fs
                disp = bmd_fs.UIDispatcher(ui)
            except Exception:
                pass
    return res, fus, ui, disp


class FelaResolveBridge:
    """Manages single-clip and whole-timeline detection, clean carrier import, V2 subtitles & V3 subject."""

    def __init__(self, resolve_obj, fusion_obj=None):
        self.resolve = resolve_obj
        self.fusion = fusion_obj
        self.font_map = get_system_font_map(fusion_obj)

    def get_timeline_info(self):
        if self.resolve is None:
            return None, None, None, "Brak polaczenia z DaVinci Resolve API."
        pm = self.resolve.GetProjectManager()
        proj = pm.GetCurrentProject() if pm else None
        if proj is None:
            return None, None, None, "Brak otwartego projektu w DaVinci Resolve."
        tl = proj.GetCurrentTimeline()
        if tl is None:
            return proj, None, None, "Brak aktywnej osi czasu (Timeline)."

        fps = float(tl.GetSetting("timelineFrameRate") or proj.GetSetting("timelineFrameRate") or 25.0)
        width = int(tl.GetSetting("timelineResolutionWidth") or proj.GetSetting("timelineResolutionWidth") or 1920)
        height = int(tl.GetSetting("timelineResolutionHeight") or proj.GetSetting("timelineResolutionHeight") or 1080)
        return proj, tl, {"fps": fps, "width": width, "height": height}, None

    def _get_playhead_frame(self, tl, fps):
        try:
            cur_tc = _tc_to_frames(tl.GetCurrentTimecode(), fps)
            start_tc = _tc_to_frames(tl.GetStartTimecode(), fps)
            start_f = int(tl.GetStartFrame() or 0)
            if cur_tc is not None and start_tc is not None:
                return start_f + (cur_tc - start_tc)
        except Exception:
            pass
        return None

    def _extract_item_meta(self, clip, fps):
        """Extract normalized timeline & source metadata from a TimelineItem."""
        mpi = clip.GetMediaPoolItem()
        media_path = ""
        src_fps = fps
        src_total_frames = 0
        if mpi is not None:
            try:
                media_path = str(mpi.GetClipProperty("File Path") or "")
            except Exception:
                media_path = ""
            try:
                raw_fps = str(mpi.GetClipProperty("FPS") or "").strip()
                if raw_fps:
                    src_fps = float(raw_fps)
            except Exception:
                src_fps = fps
            try:
                raw_fr = str(mpi.GetClipProperty("Frames") or "").strip()
                if raw_fr:
                    src_total_frames = int(float(raw_fr))
            except Exception:
                src_total_frames = 0

        tl_start = int(clip.GetStart())
        tl_end = int(clip.GetEnd())
        left_off = max(0, int(clip.GetLeftOffset() or 0))
        dur_frames = max(1, tl_end - tl_start)

        return {
            "clip": clip,
            "mpi": mpi,
            "name": clip.GetName(),
            "media_path": media_path,
            "tl_start": tl_start,
            "tl_end": tl_end,
            "left_off": left_off,
            "duration_frames": dur_frames,
            "src_fps": src_fps,
            "src_total_frames": src_total_frames,
            "start_sec": left_off / float(fps),
            "duration_sec": max(0.1, dur_frames / float(fps)),
        }

    def get_active_video_clip(self):
        proj, tl, info, err = self.get_timeline_info()
        if err:
            return None, None, None, None, err

        fps = info["fps"]
        clip = tl.GetCurrentVideoItem()

        if clip is None or _is_fela_carrier_item(clip):
            cur_frame = self._get_playhead_frame(tl, fps)
            v1_items = [
                it for it in (tl.GetItemListInTrack("video", 1) or [])
                if not _is_fela_carrier_item(it) and _is_item_enabled(it)
            ]
            picked = None
            if cur_frame is not None:
                for it in v1_items:
                    if int(it.GetStart()) <= cur_frame < int(it.GetEnd()):
                        picked = it
                        break
            if picked is None and v1_items:
                picked = v1_items[0]
            if picked is not None:
                clip = picked

        if clip is None:
            return proj, tl, info, None, "Ustaw glowice (playhead) nad klipem wideo na V1."

        meta = self._extract_item_meta(clip, fps)
        return proj, tl, info, meta, None

    def get_all_v1_video_clips(self, tl, fps):
        """Return all enabled non-Fela video clips on track V1 sorted by timeline start."""
        items = tl.GetItemListInTrack("video", 1) or []
        metas = []
        for it in items:
            if _is_fela_carrier_item(it) or not _is_item_enabled(it):
                continue
            metas.append(self._extract_item_meta(it, fps))
        metas.sort(key=lambda m: m["tl_start"])
        return metas

    def get_timeline_clips_for_scope(self, scope_key):
        """
        Collect all source media clips across the entire timeline according to scope_key:
          - 'timeline_auto': Audio track A1 if enabled & populated, else Video V1, else A2..An
          - 'timeline_v1': All enabled non-Fela clips on Video track V1
          - 'timeline_all_audio': All enabled audio tracks A1..An (fallback V1)
        """
        proj, tl, info, err = self.get_timeline_info()
        if err:
            return None, None, None, None, err

        fps = info["fps"]
        origin_frame = int(tl.GetStartFrame() or 0)

        def _collect_track(track_type, track_idx):
            if not _is_track_enabled(tl, track_type, track_idx):
                return []
            out = []
            for it in (tl.GetItemListInTrack(track_type, track_idx) or []):
                if _is_fela_carrier_item(it) or not _is_item_enabled(it):
                    continue
                m = self._extract_item_meta(it, fps)
                if m["media_path"] and os.path.isfile(m["media_path"]):
                    out.append(m)
            out.sort(key=lambda x: x["tl_start"])
            return out

        a_cnt = int(tl.GetTrackCount("audio") or 0)
        clips = []
        source_desc = ""

        if scope_key == "timeline_v1":
            clips = _collect_track("video", 1)
            source_desc = "V1"
        elif scope_key == "timeline_all_audio":
            for ti in range(1, a_cnt + 1):
                clips.extend(_collect_track("audio", ti))
            clips.sort(key=lambda x: x["tl_start"])
            source_desc = "Audio A1-A%d" % max(1, a_cnt)
            if not clips:
                clips = _collect_track("video", 1)
                source_desc = "V1 (fallback)"
        else:
            # timeline_auto: prefer A1 (clean dialogue, ignores A2 music), fallback to V1, then A2..An
            if a_cnt >= 1:
                clips = _collect_track("audio", 1)
                source_desc = "Audio A1"
            if not clips:
                clips = _collect_track("video", 1)
                source_desc = "V1"
            if not clips and a_cnt > 1:
                for ti in range(2, a_cnt + 1):
                    found = _collect_track("audio", ti)
                    if found:
                        clips = found
                        source_desc = "Audio A%d" % ti
                        break

        if not clips:
            return (
                proj,
                tl,
                info,
                None,
                "Nie znaleziono na osi czasu klipow z plikami zrodlowymi na dysku (np. Compound Clip wymaga Decompose in Place).",
            )

        min_clip_start = min(c["tl_start"] for c in clips)
        max_clip_end = max(c["tl_end"] for c in clips)
        origin_frame = min(origin_frame, min_clip_start)

        tl_meta = {
            "clips": clips,
            "origin_frame": origin_frame,
            "end_frame": max_clip_end,
            "duration_sec": max(0.1, float(max_clip_end - origin_frame) / max(1.0, float(fps))),
            "source_desc": source_desc,
        }
        return proj, tl, info, tl_meta, None

    def _get_or_import_carrier(self, proj, fps, width, height, duration_sec=30):
        mp = proj.GetMediaPool()
        root = mp.GetRootFolder()

        target_bin = None
        for sub in (root.GetSubFolderList() or []):
            if sub.GetName() == "FelaOpen_Assets":
                target_bin = sub
                break
        if target_bin is None:
            target_bin = mp.AddSubFolder(root, "FelaOpen_Assets") or root

        is_video = False
        try:
            carrier_path = ensure_video_carrier_mp4(fps=fps, duration_sec=duration_sec)
            is_video = True
        except Exception:
            carrier_path = ensure_transparent_png(width=width, height=height)
            is_video = False

        fname = os.path.basename(carrier_path)
        for existing in (target_bin.GetClipList() or []):
            try:
                if existing.GetName() == fname or str(existing.GetClipProperty("File Path") or "") == carrier_path:
                    return existing, is_video
            except Exception:
                pass

        prev_bin = mp.GetCurrentFolder()
        try:
            mp.SetCurrentFolder(target_bin)
            imported = mp.ImportMedia([carrier_path])
            if imported and len(imported) > 0:
                return imported[0], is_video
        finally:
            if prev_bin:
                try:
                    mp.SetCurrentFolder(prev_bin)
                except Exception:
                    pass
        return None, is_video

    def _ensure_video_tracks(self, tl, min_track):
        cur_cnt = int(tl.GetTrackCount("video") or 1)
        while cur_cnt < min_track:
            tl.AddTrack("video")
            cur_cnt += 1

    def _clear_old_fela_clips_in_range(self, tl, track_idx, range_start, range_end, only_fela=True):
        """Remove previous overlapping generated clips on track_idx inside [range_start, range_end]."""
        if not hasattr(tl, "DeleteClips"):
            return
        try:
            items = tl.GetItemListInTrack("video", track_idx) or []
            to_delete = []
            for it in items:
                s = int(it.GetStart())
                e = int(it.GetEnd())
                if e <= range_start or s >= range_end:
                    continue
                if (not only_fela) or _is_fela_carrier_item(it):
                    to_delete.append(it)
            if to_delete:
                tl.DeleteClips(to_delete, False)
        except Exception:
            pass

    def _create_visible_fusion_comp(self, ti, base_comp_path):
        """Attach a Fusion comp via ImportFusionComp() so it displays on the Edit page."""
        old_names = list(ti.GetFusionCompNameList() or [])
        comp = None
        used_import = False

        if base_comp_path and os.path.isfile(base_comp_path):
            try:
                comp = ti.ImportFusionComp(base_comp_path)
                if comp is not None:
                    used_import = True
            except Exception:
                comp = None

        if comp is None:
            comp = ti.GetFusionCompByIndex(1) if (ti.GetFusionCompCount() or 0) > 0 else ti.AddFusionComp()
            used_import = False

        active_name = None
        try:
            new_names = list(ti.GetFusionCompNameList() or [])
            added_names = [n for n in new_names if n not in old_names]
            if added_names:
                active_name = added_names[-1]
            elif new_names:
                active_name = new_names[-1]

            if used_import and active_name:
                try:
                    ti.LoadFusionCompByName(active_name)
                except Exception:
                    pass
                for old_n in old_names:
                    if old_n != active_name:
                        try:
                            ti.DeleteFusionCompByName(old_n)
                        except Exception:
                            pass
        except Exception:
            pass

        return comp, active_name, used_import

    def _finalize_comp_for_edit_page(self, ti, active_name, used_import):
        """Ensure the modified Fusion comp is active & rendered on the Edit page."""
        if used_import:
            if active_name:
                try:
                    ti.LoadFusionCompByName(active_name)
                except Exception:
                    pass
            return

        tmp_path = None
        try:
            old_names = list(ti.GetFusionCompNameList() or [])
            comp_cnt = int(ti.GetFusionCompCount() or 0)
            if comp_cnt < 1:
                return
            fd, tmp_path = tempfile.mkstemp(prefix="fela_reimp_", suffix=".comp")
            os.close(fd)
            if ti.ExportFusionComp(tmp_path, comp_cnt):
                new_comp = ti.ImportFusionComp(tmp_path)
                if new_comp is not None:
                    new_names = list(ti.GetFusionCompNameList() or [])
                    added = [n for n in new_names if n not in old_names]
                    if added:
                        ti.LoadFusionCompByName(added[-1])
                        for old_n in old_names:
                            if old_n != added[-1]:
                                try:
                                    ti.DeleteFusionCompByName(old_n)
                                except Exception:
                                    pass
        except Exception:
            pass
        finally:
            if tmp_path and os.path.isfile(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

    def _populate_v3_behind_layer(self, mp, tl, target_metas, v3_track, behind_idx, fps, width, height, status_cb=None):
        """Duplicate one or multiple V1 video clips onto V3 for Behind-Subject Magic Mask / AI Cutout."""
        if not target_metas:
            return " (brak klipow wideo na V1 do skopiowania na V%d)" % v3_track

        total_v3 = len(target_metas)
        copied_cnt = 0
        ai_ok_cnt = 0
        ai_frames_total = 0
        ai_errors = []

        for c_idx, meta in enumerate(target_metas, 1):
            if meta.get("mpi") is None:
                continue

            self._clear_old_fela_clips_in_range(tl, v3_track, meta["tl_start"], meta["tl_end"], only_fela=False)

            src_fps = float(meta.get("src_fps") or fps)
            src_start = max(0, int(round(meta["start_sec"] * src_fps)))
            src_end = src_start + max(1, int(round(meta["duration_sec"] * src_fps))) - 1
            src_total = int(meta.get("src_total_frames") or 0)
            if src_total > 1:
                src_start = min(src_start, src_total - 2)
                src_end = min(src_end, src_total - 1)

            v3_info = {
                "mediaPoolItem": meta["mpi"],
                "startFrame": src_start,
                "endFrame": max(src_start + 1, src_end),
                "trackIndex": v3_track,
                "recordFrame": meta["tl_start"],
                "mediaType": 1,
            }
            v3_added = mp.AppendToTimeline([v3_info])
            if not v3_added or not v3_added[0]:
                continue

            v3_item = v3_added[0]
            copied_cnt += 1
            try:
                v3_item.SetClipColor("Violet")
            except Exception:
                pass

            if behind_idx == 2:
                if status_cb:
                    status_cb(
                        "Maska postaci AI (klip %d/%d: %s) dla V%d... prosze czekac..."
                        % (c_idx, total_v3, meta.get("name", ""), v3_track)
                    )
                try:
                    matte_name = "FelaMatte_%d_%d.mov" % (int(time.time()), c_idx)
                    matte_path = os.path.join(mattes_folder(), matte_name)
                    _, written_frames = generate_ai_subject_matte_video(
                        meta["media_path"], meta["start_sec"], meta["duration_sec"], fps, matte_path
                    )
                    v3_comp = (
                        v3_item.GetFusionCompByIndex(1)
                        if (v3_item.GetFusionCompCount() or 0) > 0
                        else v3_item.AddFusionComp()
                    )
                    if v3_comp and wire_ai_matte_fusion_comp(v3_comp, matte_path, width, height, written_frames):
                        self._finalize_comp_for_edit_page(v3_item, None, used_import=False)
                        ai_ok_cnt += 1
                        ai_frames_total += written_frames
                    else:
                        ai_errors.append(meta.get("name", "klip"))
                except Exception as exc:
                    ai_errors.append(str(exc))

        if behind_idx == 1:
            if copied_cnt == 1:
                return " + Warstwa V%d gotowa pod Magic Mask (Color -> Magic Mask -> Alpha Out)." % v3_track
            return " + Warstwa V%d (%d klipow) gotowa pod Magic Mask (Color -> Magic Mask -> Alpha Out)." % (
                v3_track, copied_cnt
            )

        if behind_idx == 2:
            if ai_ok_cnt > 0 and not ai_errors:
                return " + Automatyczna maska AI MediaPipe (%d klip., %d kl.) podpieta na V%d!" % (
                    ai_ok_cnt, ai_frames_total, v3_track
                )
            if ai_ok_cnt > 0:
                return " + Maska AI podpieta dla %d/%d klipow na V%d (bledy: %d)." % (
                    ai_ok_cnt, copied_cnt, v3_track, len(ai_errors)
                )
            err_sample = ai_errors[0] if ai_errors else "brak danych"
            return " + Blad auto-maski AI (%s) - warstwa V%d (%d klip.) nadal gotowa pod Magic Mask." % (
                err_sample, v3_track, copied_cnt
            )

        return ""

    def generate_subtitles_on_timeline(self, phrases, state, status_cb=None, origin_frame_override=None):
        """
        Generate animated Fusion subtitles either for the single active clip OR
        simultaneously across the entire timeline (all cut clips at once).
        """
        if not phrases:
            return False, "Brak fraz do wygenerowania. Najpierw uruchom transkrypcje lub wstaw Demo PL."

        s_idx = max(0, min(len(TIMELINE_SCOPES) - 1, int(state.get("scope_idx", 0))))
        scope_key = TIMELINE_SCOPES[s_idx][1]
        is_whole_tl = (scope_key != "single_clip")

        v2_track = int(state.get("v2_track", 2))
        v3_track = int(state.get("v3_track", 3))
        behind_idx = int(state.get("behind_mode_idx", 0))
        hold_sec = max(0.0, float(state.get("hold_ms", 650)) / 1000.0)
        min_dur_sec = max(0.20, float(state.get("min_dur_ms", 900)) / 1000.0)

        single_meta = None
        if is_whole_tl:
            proj, tl, info, err = self.get_timeline_info()
            if err:
                return False, err
            fps = info["fps"]
            width = info["width"]
            height = info["height"]
            tl_start_f = int(tl.GetStartFrame() or 0)
            base_frame = int(origin_frame_override) if origin_frame_override is not None else tl_start_f
            max_end_sec = max(
                max(float(p["end"]) + hold_sec, float(p["start"]) + min_dur_sec)
                for p in phrases
            )
            last_phrase_end_f = base_frame + max(4, int(round(max_end_sec * fps)))
            tl_end_f = max(int(tl.GetEndFrame() or base_frame), last_phrase_end_f)
            clear_start = min(tl_start_f, base_frame)
            clear_end = tl_end_f + int(round(fps * 10.0))
            clamp_end_frame = None
        else:
            proj, tl, info, single_meta, err = self.get_active_video_clip()
            if err:
                return False, err
            fps = info["fps"]
            width = info["width"]
            height = info["height"]
            base_frame = single_meta["tl_start"]
            clear_start = single_meta["tl_start"]
            clear_end = single_meta["tl_end"]
            clamp_end_frame = single_meta["tl_end"]

        need_tracks = max(v2_track, v3_track if behind_idx > 0 else v2_track)
        self._ensure_video_tracks(tl, need_tracks)

        self._clear_old_fela_clips_in_range(tl, v2_track, clear_start, clear_end, only_fela=True)

        max_phrase_sec = max(
            max(float(p["end"]) - float(p["start"]) + hold_sec, min_dur_sec)
            for p in phrases
        )
        carrier_dur_sec = max(30, int(math.ceil(max_phrase_sec)) + 10)

        carrier_mpi, _ = self._get_or_import_carrier(
            proj, fps, width, height, duration_sec=carrier_dur_sec
        )
        if carrier_mpi is None:
            return False, "Nie udalo sie zaimportowac przezroczystego nosnika do Media Pool."

        base_sub_comp = ensure_base_fusion_comp_file(width, height, fps)

        mp = proj.GetMediaPool()
        created_count = 0
        total_p = len(phrases)
        layout_ctx = {"rng": random.Random(), "prev_anchor": None}
        sub_intervals = []
        last_placed_end = -1

        for idx, ph in enumerate(phrases):
            rec_frame = base_frame + int(round(ph["start"] * fps))
            if last_placed_end > 0 and rec_frame < last_placed_end:
                rec_frame = last_placed_end

            desired_end_sec = max(float(ph["end"]) + hold_sec, float(ph["start"]) + min_dur_sec)
            dur_frames = max(4, int(round((desired_end_sec - float(ph["start"])) * fps)))

            if idx + 1 < total_p:
                next_rec = base_frame + int(round(phrases[idx + 1]["start"] * fps))
                if rec_frame + dur_frames > next_rec - 1:
                    dur_frames = max(3, next_rec - rec_frame - 1)
            elif clamp_end_frame is not None:
                if clamp_end_frame > rec_frame + 4 and (rec_frame + dur_frames) > clamp_end_frame:
                    dur_frames = max(4, clamp_end_frame - rec_frame)

            clip_info = {
                "mediaPoolItem": carrier_mpi,
                "startFrame": 0,
                "endFrame": dur_frames - 1,
                "trackIndex": v2_track,
                "recordFrame": rec_frame,
                "mediaType": 1,
            }
            added = mp.AppendToTimeline([clip_info])
            if not added or not added[0]:
                continue

            ti = added[0]
            last_placed_end = rec_frame + dur_frames
            sub_intervals.append((rec_frame, last_placed_end))
            try:
                ti.SetClipColor("Orange")
            except Exception:
                pass

            comp, active_name, used_import = self._create_visible_fusion_comp(ti, base_sub_comp)
            if comp is not None:
                build_phrase_fusion_comp(
                    comp,
                    ph,
                    state,
                    fps,
                    width,
                    height,
                    phrase_idx=idx,
                    font_map=self.font_map,
                    layout_ctx=layout_ctx,
                )
                self._finalize_comp_for_edit_page(ti, active_name, used_import)
                created_count += 1

        behind_note = ""
        if behind_idx > 0:
            if is_whole_tl:
                all_v1 = self.get_all_v1_video_clips(tl, fps)
                # Duplicate only V1 video clips that overlap at least one generated subtitle
                target_v3_metas = []
                for cm in all_v1:
                    if any(se > cm["tl_start"] and ss < cm["tl_end"] for (ss, se) in sub_intervals):
                        target_v3_metas.append(cm)
                behind_note = self._populate_v3_behind_layer(
                    mp, tl, target_v3_metas, v3_track, behind_idx, fps, width, height, status_cb=status_cb
                )
            elif single_meta is not None:
                behind_note = self._populate_v3_behind_layer(
                    mp, tl, [single_meta], v3_track, behind_idx, fps, width, height, status_cb=status_cb
                )

        fm_idx = max(0, min(int(state.get("frame_mode_idx", 0)), len(FRAME_MODES) - 1))
        fm_label = FRAME_MODES[fm_idx][0]
        lm_idx = max(0, min(int(state.get("layout_mode_idx", 0)), len(LAYOUT_MODES) - 1))
        lm_label = LAYOUT_MODES[lm_idx][0]
        scope_tag = "CALY TIMELINE" if is_whole_tl else "KLIP"
        return True, "Wygenerowano %d/%d napisow [%s] (%dx%d | Uklad: %s | Hold: +%.2fs | Ramka: %s) na V%d!%s" % (
            created_count, total_p, scope_tag, width, height, lm_label, hold_sec, fm_label, v2_track, behind_note
        )


# ==============================================================================
# 8. LIVE VISUAL HTML TYPOGRAPHY RENDERER & UI MANAGER STUDIO PANEL
# ==============================================================================

STYLE_PRIMARY_BTN = (
    "QPushButton { background-color: #d97706; color: #ffffff; font-weight: bold; "
    "border: 1px solid #f59e0b; border-radius: 5px; padding: 6px 12px; }"
    "QPushButton:hover { background-color: #f59e0b; }"
)
STYLE_AI_BTN = (
    "QPushButton { background-color: #0284c7; color: #ffffff; font-weight: bold; "
    "border: 1px solid #38bdf8; border-radius: 5px; padding: 6px 10px; }"
    "QPushButton:hover { background-color: #0ea5e9; }"
)
STYLE_SECONDARY_BTN = (
    "QPushButton { background-color: #27272a; color: #f4f4f5; font-weight: bold; "
    "border: 1px solid #52525b; border-radius: 5px; padding: 4px 8px; }"
    "QPushButton:hover { background-color: #3f3f46; }"
)
STYLE_TAB_ACTIVE = (
    "QPushButton { background-color: #f59e0b; color: #111114; font-weight: bold; font-size: 11px; "
    "border: 1px solid #fbbf24; border-radius: 5px; padding: 5px 10px; }"
)
STYLE_TAB_INACTIVE = (
    "QPushButton { background-color: #1f1f26; color: #a1a1aa; font-weight: bold; font-size: 11px; "
    "border: 1px solid #3f3f46; border-radius: 5px; padding: 5px 10px; }"
    "QPushButton:hover { background-color: #2c2c35; color: #ffffff; }"
)
STYLE_CAT_ACTIVE = (
    "QPushButton { background-color: #0284c7; color: #ffffff; font-weight: bold; font-size: 10px; "
    "border: 1px solid #38bdf8; border-radius: 4px; padding: 3px 6px; }"
)
STYLE_CAT_INACTIVE = (
    "QPushButton { background-color: #1e1e24; color: #a1a1aa; font-weight: bold; font-size: 10px; "
    "border: 1px solid #383842; border-radius: 4px; padding: 3px 6px; }"
    "QPushButton:hover { background-color: #2b2b34; color: #ffffff; }"
)
STYLE_CARD_PREVIEW_IDLE = (
    "QLabel { background-color: #111116; border: 1px solid #2e2e3a; "
    "border-top-left-radius: 6px; border-top-right-radius: 6px; padding: 4px 6px; }"
)
STYLE_CARD_PREVIEW_ACTIVE = (
    "QLabel { background-color: #16141a; border: 2px solid #f59e0b; "
    "border-bottom: 1px solid #f59e0b; border-top-left-radius: 6px; border-top-right-radius: 6px; padding: 4px 6px; }"
)
STYLE_CARD_BTN_IDLE = (
    "QPushButton { background-color: #1f1f27; color: #e4e4e7; font-size: 10px; font-weight: bold; "
    "border: 1px solid #2e2e3a; border-top: none; border-bottom-left-radius: 6px; "
    "border-bottom-right-radius: 6px; padding: 3px 6px; }"
    "QPushButton:hover { background-color: #2e2e3d; color: #ffffff; }"
)
STYLE_CARD_BTN_ACTIVE = (
    "QPushButton { background-color: #d97706; color: #ffffff; font-size: 10px; font-weight: bold; "
    "border: 2px solid #f59e0b; border-top: none; border-bottom-left-radius: 6px; "
    "border-bottom-right-radius: 6px; padding: 3px 6px; }"
)
STYLE_LIVE_PREVIEW_BOX = (
    "QLabel { background-color: #0c0c11; border: 1px solid #3f3f46; "
    "border-radius: 6px; padding: 6px 10px; }"
)
STYLE_SECTION = "QLabel { color: #f59e0b; font-weight: bold; font-size: 11px; }"
STYLE_STATUS = (
    "QTextEdit { background-color: #18181b; color: #e4e4e7; border: 1px solid #3f3f46; "
    "border-radius: 4px; padding: 4px 6px; font-size: 11px; }"
)

SLIDER_SPECS = [
    ("global_scale", "Global Size", 50, 220, 96, lambda v: "%d%%" % v),
    ("hero_boost", "Hero Boost", 100, 300, 130, lambda v: "%d%%" % v),
    ("small_scale", "Small Scale", 45, 100, 82, lambda v: "%d%%" % v),
    ("max_words", "Max Words", 1, 8, 4, lambda v: "%d" % v),
    ("hold_ms", "Czas +Hold", 0, 2000, 650, lambda v: "+%.2fs" % (v / 1000.0)),
    ("min_dur_ms", "Min. Czas", 200, 2500, 900, lambda v: "%.2fs" % (v / 1000.0)),
    ("line_spacing", "Line Space", 55, 180, 100, lambda v: "%d%%" % v),
    ("word_spacing", "Word Space", 0, 200, 100, lambda v: "%d%%" % v),
    ("pos_x", "Position X", 10, 90, 50, lambda v: "%d%%" % v),
    ("pos_y", "Position Y", 8, 90, 18, lambda v: "%d%%" % v),
    ("outline", "Outline", 0, 100, 25, lambda v: "%d%%" % v),
    ("shadow", "Shadow", 0, 100, 65, lambda v: "%d%%" % v),
]


def _esc_html(s):
    return (
        str(s or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _rgb_to_hex(rgb):
    r = max(0, min(255, int(round(float(rgb[0]) * 255.0))))
    g = max(0, min(255, int(round(float(rgb[1]) * 255.0))))
    b = max(0, min(255, int(round(float(rgb[2]) * 255.0))))
    return "#%02x%02x%02x" % (r, g, b)


def _style_to_css(style_name):
    st = str(style_name or "Regular").lower()
    weight = 400
    if "black" in st or "heavy" in st:
        weight = 900
    elif "extrabold" in st or "extra bold" in st:
        weight = 800
    elif "semibold" in st or "semi bold" in st:
        weight = 600
    elif "bold" in st:
        weight = 700
    elif "medium" in st:
        weight = 500
    elif "light" in st:
        weight = 300
    italic = "italic" if "italic" in st else "normal"
    return weight, italic


def build_live_preview_html(state, editor_text=""):
    """Render a live Qt Rich Text HTML preview of the current style & first editor phrase."""
    sample_words = None
    if editor_text and editor_text.strip():
        parsed = editor_text_to_phrases(editor_text)
        if parsed and parsed[0]["words"]:
            sample_words = parsed[0]["words"][:5]

    if not sample_words:
        sample_words = [
            {"text": "KTORE", "role": "normal", "hollow": False},
            {"text": "TERAZ", "role": "hero1", "hollow": False},
            {"text": "WIDZISZ", "role": "hero2", "hollow": False},
        ]

    base_font = _esc_html(state.get("base_font", "Montserrat"))
    base_w, base_it = _style_to_css(state.get("base_style", "ExtraBold"))
    base_hex = _rgb_to_hex(state.get("base_color", [1.0, 1.0, 1.0]))
    box_hex = _rgb_to_hex(state.get("box_color", [0.92, 0.13, 0.15]))

    case_mode = int(state.get("case_mode_idx", 1))
    mixed = bool(state.get("mixed_sizing", True))
    box_hero = bool(state.get("box_hero", False))
    g_sc = float(state.get("global_scale", 100)) / 100.0
    s_sc = float(state.get("small_scale", 82)) / 100.0
    l_idx = max(0, min(int(state.get("layout_mode_idx", 0)), len(LAYOUT_MODES) - 1))
    l_key = LAYOUT_MODES[l_idx][1]
    a_idx = max(0, min(int(state.get("anim_idx", 0)), len(ANIMATION_STYLES) - 1))
    h_idx = max(0, min(int(state.get("hollow_mode_idx", 0)), len(HOLLOW_MODES) - 1))

    base_pt = max(8, min(14, int(round(10.5 * g_sc))))
    small_pt = max(7, min(base_pt, int(round(base_pt * (s_sc if mixed else 1.0)))))
    kbox_active_idx = len(sample_words) - 1

    def _fmt_word(w, w_i=0):
        txt = w["text"]
        raw_role = w["role"]
        role = raw_role if (mixed or raw_role in ("hero2", "hero3")) else "normal"
        is_h = _is_hero_role(role)
        if case_mode == 1:
            txt = txt.upper()
        elif case_mode == 0 and is_h:
            txt = txt.upper()
        elif case_mode == 3:
            txt = txt.lower()
        safe = _esc_html(txt)
        is_kbox_lit = (a_idx == 12 and w_i == kbox_active_idx)
        is_hol = _is_word_hollow(role, w.get("hollow", False), state)
        hol_tag = "&#9633;" if is_hol else ""

        if is_h:
            hf, hs, hcol, hboost = _get_hero_props(state, role)
            h_font = _esc_html(hf)
            h_w, h_it = _style_to_css(hs)
            h_hex = _rgb_to_hex(hcol)
            h_pt = max(base_pt, min(22, int(round(base_pt * (hboost / 100.0)))))
            show_box = box_hero or is_kbox_lit
            bg_css = (" background-color:%s;" % box_hex) if show_box else (" background-color:#181822;" if is_hol else "")
            pad = "&nbsp;" if (show_box or is_hol) else ""
            return (
                "<span style=\"font-family:'%s','Arial'; font-size:%dpt; font-weight:%d; "
                "font-style:%s; color:%s;%s\">%s%s%s%s</span>"
                % (h_font, h_pt, h_w, h_it, h_hex, bg_css, pad, hol_tag, safe, pad)
            )
        pt = small_pt if role == "small" else base_pt
        bg_css = (" background-color:%s;" % box_hex) if is_kbox_lit else (" background-color:#181822;" if is_hol else "")
        pad = "&nbsp;" if (is_kbox_lit or is_hol) else ""
        return (
            "<span style=\"font-family:'%s','Arial'; font-size:%dpt; font-weight:%d; "
            "font-style:%s; color:%s;%s\">%s%s%s%s</span>"
            % (base_font, pt, base_w, base_it, base_hex, bg_css, pad, hol_tag, safe, pad)
        )

    lines_html = []
    if l_key == "hero_break":
        cur = []
        for idx_w, w in enumerate(sample_words):
            if _is_hero_role(w["role"]):
                if cur:
                    lines_html.append(" ".join(_fmt_word(x, xi) for (xi, x) in cur))
                    cur = []
                lines_html.append(_fmt_word(w, idx_w))
            else:
                cur.append((idx_w, w))
        if cur:
            lines_html.append(" ".join(_fmt_word(x, xi) for (xi, x) in cur))
    elif l_key == "stacked":
        for i, w in enumerate(sample_words[:3]):
            lines_html.append(_fmt_word(w, i))
    elif l_key == "staircase":
        for i, w in enumerate(sample_words[:3]):
            pad_l = "&nbsp;" * (i * 5)
            pad_r = "&nbsp;" * ((2 - i) * 5)
            lines_html.append(pad_l + _fmt_word(w, i) + pad_r)
    elif l_key == "random_words":
        for i, w in enumerate(sample_words[:3]):
            pad = "&nbsp;" * (8 if i == 1 else (2 if i == 0 else 12))
            lines_html.append(pad + _fmt_word(w, i))
    else:
        lines_html.append(" ".join(_fmt_word(w, i) for i, w in enumerate(sample_words)))

    body = "<br/>".join(lines_html)
    anim_short = _esc_html(ANIMATION_STYLES[a_idx].split("(")[0].strip())
    layout_short = _esc_html(LAYOUT_MODES[l_idx][0].split("(")[0].strip())
    hold_s = float(state.get("hold_ms", 650)) / 1000.0
    hol_note = (" &nbsp;|&nbsp; &#9633; %s" % _esc_html(HOLLOW_MODES[h_idx][0])) if h_idx > 0 else ""
    meta_line = (
        "<div style=\"margin-top:3px; font-size:8pt; color:#71717a;\">"
        "%s &nbsp;|&nbsp; %s &nbsp;|&nbsp; Hold: +%.2fs &nbsp;|&nbsp; Linie: %d%%%s"
        "</div>"
        % (anim_short, layout_short, hold_s, int(state.get("line_spacing", 100)), hol_note)
    )
    return "<div align='center'>%s%s</div>" % (body, meta_line)


def _make_slider_cell(ui, key, lbl, mn, mx, cur, fmt):
    """Build one compact slider cell for the 2-column manual settings grid."""
    return ui.HGroup(
        {"Weight": 1, "Spacing": 4},
        [
            ui.Label({"Text": lbl, "Weight": 0, "MinimumSize": [78, 20], "MaximumSize": [78, 20]}),
            ui.Slider(
                {
                    "ID": "SL_" + key,
                    "Minimum": mn,
                    "Maximum": mx,
                    "Value": cur,
                    "Weight": 1,
                    "Events": {"ValueChanged": True, "SliderReleased": True},
                }
            ),
            ui.Label(
                {
                    "ID": "VAL_" + key,
                    "Text": fmt(cur),
                    "Alignment": {"AlignRight": True, "AlignVCenter": True},
                    "Weight": 0,
                    "MinimumSize": [46, 20],
                    "MaximumSize": [46, 20],
                }
            ),
        ],
    )


def _make_slider_pair_row(ui, left_spec, right_spec, state):
    """Place two slider controls side-by-side so the window stays compact."""
    lk, ll, lmn, lmx, ldv, lfmt = left_spec
    rk, rl, rmn, rmx, rdv, rfmt = right_spec
    return ui.HGroup(
        {"Weight": 0, "Spacing": 12},
        [
            _make_slider_cell(ui, lk, ll, lmn, lmx, state.get(lk, ldv), lfmt),
            _make_slider_cell(ui, rk, rl, rmn, rmx, state.get(rk, rdv), rfmt),
            ui.HGap(10),
        ],
    )


def _make_preset_card(ui, slot_idx):
    """Build one visual preset card (Rich-HTML preview + clickable button)."""
    return ui.VGroup(
        {"Spacing": 0, "Weight": 1},
        [
            ui.Label(
                {
                    "ID": "CARD_LBL_%d" % slot_idx,
                    "Text": "",
                    "Alignment": {"AlignHCenter": True, "AlignVCenter": True},
                    "StyleSheet": STYLE_CARD_PREVIEW_IDLE,
                    "MinimumSize": [180, 64],
                    "MaximumSize": [16777215, 70],
                    "Weight": 0,
                }
            ),
            ui.Button(
                {
                    "ID": "CARD_BTN_%d" % slot_idx,
                    "Text": "Styl %d" % (slot_idx + 1),
                    "StyleSheet": STYLE_CARD_BTN_IDLE,
                    "MinimumSize": [180, 23],
                    "MaximumSize": [16777215, 25],
                    "Weight": 0,
                }
            ),
        ],
    )


def launch_fela_panel():
    res, fus, ui, disp = get_resolve_context()
    if ui is None or disp is None:
        print("[Fela Open 1.0] ERROR: DaVinci Resolve UIManager / UIDispatcher not found.")
        return

    existing = ui.FindWindow(WIN_ID)
    if existing:
        existing.Show()
        existing.Raise()
        return

    bridge = FelaResolveBridge(res, fus)
    state = default_state()
    mem = {"words": [], "phrases": [], "origin_frame": None}
    syncing = {"active": False}
    gallery_state = {"cat_idx": 0, "slot_presets": [0, 1, 2, 3, 4, 5]}

    # --- LEFT COLUMN: AI TRANSCRIPTION + TIMELINE SCOPE + SUBTITLE EDITOR ---
    left_col = ui.VGroup(
        {"Spacing": 5, "Weight": 9},
        [
            ui.HGroup(
                {"Weight": 0, "Spacing": 6},
                [
                    ui.Label({"Text": "1. AI TRANSKRYPCJA (LOCAL WHISPER)", "StyleSheet": STYLE_SECTION, "Weight": 1}),
                    ui.Button({"ID": "BTN_InstallAI", "Text": "Install AI", "StyleSheet": STYLE_SECONDARY_BTN, "Weight": 0}),
                    ui.Button({"ID": "BTN_CheckAI", "Text": "Check", "StyleSheet": STYLE_SECONDARY_BTN, "Weight": 0}),
                ],
            ),
            ui.Label({"ID": "LBL_AIStatus", "Text": "Sprawdzanie pakietow AI...", "Weight": 0}),
            ui.HGroup(
                {"Weight": 0, "Spacing": 5},
                [
                    ui.Label({"Text": "Zakres:", "Weight": 0, "MinimumSize": [44, 22], "MaximumSize": [44, 22]}),
                    ui.ComboBox({"ID": "CB_Scope", "Weight": 1}),
                ],
            ),
            ui.HGroup(
                {"Weight": 0, "Spacing": 5},
                [
                    ui.Label({"Text": "Jezyk:", "Weight": 0, "MinimumSize": [44, 22], "MaximumSize": [44, 22]}),
                    ui.ComboBox({"ID": "CB_Lang", "Weight": 1}),
                    ui.Label({"Text": "Model:", "Weight": 0, "MinimumSize": [44, 22], "MaximumSize": [44, 22]}),
                    ui.ComboBox({"ID": "CB_Model", "Weight": 2}),
                ],
            ),
            ui.HGroup(
                {"Weight": 0, "Spacing": 5},
                [
                    ui.Label({"Text": "Sprzet:", "Weight": 0, "MinimumSize": [44, 22], "MaximumSize": [44, 22]}),
                    ui.ComboBox({"ID": "CB_Device", "Weight": 1}),
                    ui.Label({"Text": "Auto Hero:", "Weight": 0, "MinimumSize": [60, 22], "MaximumSize": [60, 22]}),
                    ui.ComboBox({"ID": "CB_AutoHero", "Weight": 1}),
                ],
            ),
            ui.HGroup(
                {"Weight": 0, "Spacing": 5},
                [
                    ui.Button({"ID": "BTN_Transcribe", "Text": "1. AI Transkrybuj Caly Timeline", "StyleSheet": STYLE_AI_BTN, "Weight": 2}),
                    ui.Button({"ID": "BTN_LoadSRT", "Text": "Wczytaj .SRT", "StyleSheet": STYLE_SECONDARY_BTN, "Weight": 1}),
                    ui.Button({"ID": "BTN_Regroup", "Text": "Przelicz Frazy", "StyleSheet": STYLE_SECONDARY_BTN, "Weight": 1}),
                ],
            ),
            ui.Label({"Text": "2. EDYTOR NAPISOW (*H1*  **H2**  ***H3***  |  _male_  |  ~sama ramka~)", "StyleSheet": STYLE_SECTION, "Weight": 0}),
            ui.TextEdit(
                {
                    "ID": "TE_Editor",
                    "PlaceholderText": (
                        "Wybierz 'Caly Timeline' lub 'Tylko Aktywny Klip', a potem kliknij Transkrybuj.\n"
                        "Znaczniki: *HERO1*  **HERO2**  ***HERO3***  _male_  ~sama ramka~\n"
                        "[00.00 - 01.60] KTORE TERAZ *WIDZISZ* ~RAMKA~\n"
                        "[01.65 - 03.20] _ale_ **FELA OPEN** _robi to_ ***AUTOMATYCZNIE***"
                    ),
                    "Events": {"TextChanged": True},
                    "Weight": 1,
                }
            ),
            ui.HGroup(
                {"Weight": 0, "Spacing": 6},
                [
                    ui.Button({"ID": "BTN_DemoPL", "Text": "Wstaw Demo PL", "StyleSheet": STYLE_SECONDARY_BTN, "Weight": 1}),
                    ui.Button({"ID": "BTN_ExportSRT", "Text": "Eksportuj .SRT", "StyleSheet": STYLE_SECONDARY_BTN, "Weight": 1}),
                ],
            ),
        ],
    )

    # --- RIGHT PAGE 0: VISUAL PRESET GALLERY ---
    gallery_page = ui.VGroup(
        {"ID": "PAGE_Gallery", "Spacing": 5, "Weight": 1},
        [
            ui.HGroup(
                {"Weight": 0, "Spacing": 5},
                [
                    ui.Button({"ID": "BTN_Cat_0", "Text": GALLERY_CATEGORIES[0][0], "StyleSheet": STYLE_CAT_ACTIVE, "Weight": 1}),
                    ui.Button({"ID": "BTN_Cat_1", "Text": GALLERY_CATEGORIES[1][0], "StyleSheet": STYLE_CAT_INACTIVE, "Weight": 1}),
                    ui.Button({"ID": "BTN_Cat_2", "Text": GALLERY_CATEGORIES[2][0], "StyleSheet": STYLE_CAT_INACTIVE, "Weight": 1}),
                    ui.Button({"ID": "BTN_Cat_3", "Text": GALLERY_CATEGORIES[3][0], "StyleSheet": STYLE_CAT_INACTIVE, "Weight": 1}),
                    ui.HGap(10),
                ],
            ),
            ui.HGroup({"Weight": 0, "Spacing": 8}, [_make_preset_card(ui, 0), _make_preset_card(ui, 1), ui.HGap(10)]),
            ui.HGroup({"Weight": 0, "Spacing": 8}, [_make_preset_card(ui, 2), _make_preset_card(ui, 3), ui.HGap(10)]),
            ui.HGroup({"Weight": 0, "Spacing": 8}, [_make_preset_card(ui, 4), _make_preset_card(ui, 5), ui.HGap(10)]),
            ui.VGap(2),
            ui.Label({"Text": "SZYBKIE USTAWIENIA (WIECEJ W ZAKLADCE 'USTAWIENIA RECZNE')", "StyleSheet": STYLE_SECTION, "Weight": 0}),
            ui.HGroup(
                {"Weight": 0, "Spacing": 5},
                [
                    ui.Label({"Text": "Uklad:", "Weight": 0, "MinimumSize": [52, 22], "MaximumSize": [52, 22]}),
                    ui.ComboBox({"ID": "CB_QuickLayout", "Weight": 1}),
                    ui.Label({"Text": "Ramka:", "Weight": 0, "MinimumSize": [48, 22], "MaximumSize": [48, 22]}),
                    ui.ComboBox({"ID": "CB_QuickFrame", "Weight": 1}),
                    ui.HGap(10),
                ],
            ),
            ui.HGroup(
                {"Weight": 0, "Spacing": 5},
                [
                    ui.Label({"Text": "Za Post.:", "Weight": 0, "MinimumSize": [52, 22], "MaximumSize": [52, 22]}),
                    ui.ComboBox({"ID": "CB_QuickBehind", "Weight": 1}),
                    ui.Label({"Text": "Wypeln.:", "Weight": 0, "MinimumSize": [50, 22], "MaximumSize": [50, 22]}),
                    ui.ComboBox({"ID": "CB_QuickHollow", "Weight": 1}),
                    ui.Button({"ID": "BTN_GoManual", "Text": "Suwaki ->", "StyleSheet": STYLE_SECONDARY_BTN, "Weight": 0}),
                    ui.HGap(10),
                ],
            ),
            ui.HGroup(
                {"Weight": 0, "Spacing": 5},
                [
                    ui.Label({"Text": "Czas +Hold:", "Weight": 0, "MinimumSize": [68, 20], "MaximumSize": [68, 20]}),
                    ui.Slider(
                        {
                            "ID": "SL_QuickHold",
                            "Minimum": 0,
                            "Maximum": 2000,
                            "Value": state.get("hold_ms", 650),
                            "Weight": 1,
                            "Events": {"ValueChanged": True},
                        }
                    ),
                    ui.Label(
                        {
                            "ID": "VAL_QuickHold",
                            "Text": "+%.2fs" % (state.get("hold_ms", 650) / 1000.0),
                            "Alignment": {"AlignRight": True, "AlignVCenter": True},
                            "Weight": 0,
                            "MinimumSize": [48, 20],
                            "MaximumSize": [48, 20],
                        }
                    ),
                    ui.HGap(10),
                ],
            ),
            ui.VGap(0, 1),
        ],
    )

    # --- RIGHT PAGE 1: FULL MANUAL SETTINGS & SLIDERS ---
    manual_rows = [
        ui.HGroup(
            {"Weight": 0, "Spacing": 5},
            [
                ui.Label({"Text": "Preset:", "Weight": 0, "MinimumSize": [52, 20], "MaximumSize": [52, 20]}),
                ui.ComboBox({"ID": "CB_Preset", "Weight": 1}),
                ui.HGap(10),
            ],
        ),
        ui.HGroup(
            {"Weight": 0, "Spacing": 5},
            [
                ui.Label({"Text": "Animacja:", "Weight": 0, "MinimumSize": [52, 20], "MaximumSize": [52, 20]}),
                ui.ComboBox({"ID": "CB_Anim", "Weight": 1}),
                ui.Label({"Text": "Uklad:", "Weight": 0, "MinimumSize": [42, 20], "MaximumSize": [42, 20]}),
                ui.ComboBox({"ID": "CB_LayoutMode", "Weight": 1}),
                ui.HGap(10),
            ],
        ),
        ui.HGroup(
            {"Weight": 0, "Spacing": 5},
            [
                ui.Label({"Text": "Ramka:", "Weight": 0, "MinimumSize": [52, 20], "MaximumSize": [52, 20]}),
                ui.ComboBox({"ID": "CB_FrameMode", "Weight": 1}),
                ui.Label({"Text": "Pozyc.:", "Weight": 0, "MinimumSize": [42, 20], "MaximumSize": [42, 20]}),
                ui.ComboBox({"ID": "CB_PosPreset", "Weight": 1}),
                ui.HGap(10),
            ],
        ),
        ui.HGroup(
            {"Weight": 0, "Spacing": 5},
            [
                ui.Label({"Text": "Edytuj:", "Weight": 0, "MinimumSize": [42, 20], "MaximumSize": [42, 20]}),
                ui.ComboBox({"ID": "CB_HeroSlot", "Weight": 1}),
                ui.Label({"Text": "Wypeln.:", "Weight": 0, "MinimumSize": [48, 20], "MaximumSize": [48, 20]}),
                ui.ComboBox({"ID": "CB_HollowMode", "Weight": 1}),
                ui.HGap(10),
            ],
        ),
        ui.HGroup(
            {"Weight": 0, "Spacing": 5},
            [
                ui.Label({"Text": "Font:", "Weight": 0, "MinimumSize": [42, 20], "MaximumSize": [42, 20]}),
                ui.ComboBox({"ID": "CB_BaseFont", "Weight": 1}),
                ui.Label({"ID": "LBL_HeroFont", "Text": "Hero 1:", "Weight": 0, "MinimumSize": [46, 20], "MaximumSize": [46, 20]}),
                ui.ComboBox({"ID": "CB_HeroFont", "Weight": 1}),
                ui.HGap(10),
            ],
        ),
        ui.HGroup(
            {"Weight": 0, "Spacing": 5},
            [
                ui.Label({"Text": "Grub.:", "Weight": 0, "MinimumSize": [42, 20], "MaximumSize": [42, 20]}),
                ui.ComboBox({"ID": "CB_BaseStyle", "Weight": 1}),
                ui.Label({"ID": "LBL_HeroStyle", "Text": "Hero 1:", "Weight": 0, "MinimumSize": [46, 20], "MaximumSize": [46, 20]}),
                ui.ComboBox({"ID": "CB_HeroStyle", "Weight": 1}),
                ui.HGap(10),
            ],
        ),
        ui.HGroup(
            {"Weight": 0, "Spacing": 5},
            [
                ui.Label({"Text": "Kolor:", "Weight": 0, "MinimumSize": [42, 20], "MaximumSize": [42, 20]}),
                ui.ComboBox({"ID": "CB_BaseColor", "Weight": 1}),
                ui.Label({"ID": "LBL_HeroColor", "Text": "H1:", "Weight": 0, "MinimumSize": [26, 20], "MaximumSize": [26, 20]}),
                ui.ComboBox({"ID": "CB_HeroColor", "Weight": 1}),
                ui.Label({"Text": "Tlo:", "Weight": 0, "MinimumSize": [28, 20], "MaximumSize": [28, 20]}),
                ui.ComboBox({"ID": "CB_BoxColor", "Weight": 1}),
                ui.HGap(10),
            ],
        ),
        ui.HGroup(
            {"Weight": 0, "Spacing": 5},
            [
                ui.Label({"Text": "Litery:", "Weight": 0, "MinimumSize": [42, 20], "MaximumSize": [42, 20]}),
                ui.ComboBox({"ID": "CB_CaseMode", "Weight": 2}),
                ui.CheckBox({"ID": "CHK_MixedSize", "Text": "Rozny rozm.", "Checked": True, "Weight": 1}),
                ui.CheckBox({"ID": "CHK_BoxHero", "Text": "Tlo Hero", "Checked": False, "Weight": 1}),
                ui.HGap(10),
            ],
        ),
    ]
    for s_idx in range(0, len(SLIDER_SPECS), 2):
        manual_rows.append(_make_slider_pair_row(ui, SLIDER_SPECS[s_idx], SLIDER_SPECS[s_idx + 1], state))

    manual_rows.extend(
        [
            ui.VGap(3),
            ui.Label({"Text": "4. TEKST ZA POSTACIA (V3) & WLASNE PRESETY (.JSON)", "StyleSheet": STYLE_SECTION, "Weight": 0}),
            ui.HGroup(
                {"Weight": 0, "Spacing": 5},
                [
                    ui.Label({"Text": "Za Postacia:", "Weight": 0, "MinimumSize": [70, 20], "MaximumSize": [70, 20]}),
                    ui.ComboBox({"ID": "CB_BehindMode", "Weight": 2}),
                    ui.Label({"Text": "V2:", "Weight": 0, "MinimumSize": [22, 20], "MaximumSize": [22, 20]}),
                    ui.ComboBox({"ID": "CB_V2Track", "Weight": 0}),
                    ui.Label({"Text": "V3:", "Weight": 0, "MinimumSize": [22, 20], "MaximumSize": [22, 20]}),
                    ui.ComboBox({"ID": "CB_V3Track", "Weight": 0}),
                    ui.HGap(10),
                ],
            ),
            ui.HGroup(
                {"Weight": 0, "Spacing": 5},
                [
                    ui.LineEdit({"ID": "LE_PresetName", "Text": "Moj_Styl_Fela", "MinimumSize": [80, 22], "Weight": 1}),
                    ui.Button({"ID": "BTN_SavePreset", "Text": "Zapisz", "StyleSheet": STYLE_SECONDARY_BTN, "MinimumSize": [64, 22], "Weight": 0}),
                    ui.Button({"ID": "BTN_LoadPreset", "Text": "Wczytaj", "StyleSheet": STYLE_SECONDARY_BTN, "MinimumSize": [70, 22], "Weight": 0}),
                    ui.HGap(10),
                ],
            ),
            ui.VGap(0, 1),
        ]
    )

    manual_page = ui.VGroup({"ID": "PAGE_Manual", "Spacing": 3, "Weight": 1}, manual_rows)

    # --- RIGHT COLUMN CONTAINER (TABS + LIVE PREVIEW + STACK) ---
    right_col = ui.VGroup(
        {"Spacing": 5, "Weight": 13},
        [
            ui.HGroup(
                {"Weight": 0, "Spacing": 6},
                [
                    ui.Button({"ID": "BTN_TabGallery", "Text": "GALERIA STYLOW (Podglad 24)", "StyleSheet": STYLE_TAB_ACTIVE, "Weight": 1}),
                    ui.Button({"ID": "BTN_TabManual", "Text": "USTAWIENIA RECZNE (Suwaki)", "StyleSheet": STYLE_TAB_INACTIVE, "Weight": 1}),
                    ui.HGap(10),
                ],
            ),
            ui.HGroup(
                {"Weight": 0, "Spacing": 0},
                [
                    ui.Label(
                        {
                            "ID": "LBL_LivePreview",
                            "Text": "",
                            "Alignment": {"AlignHCenter": True, "AlignVCenter": True},
                            "StyleSheet": STYLE_LIVE_PREVIEW_BOX,
                            "MinimumSize": [260, 74],
                            "MaximumSize": [16777215, 84],
                            "Weight": 1,
                        }
                    ),
                    ui.HGap(10),
                ],
            ),
            ui.Stack(
                {"ID": "RightStack", "Weight": 1, "CurrentIndex": 1},
                [
                    gallery_page,
                    manual_page,
                ],
            ),
        ],
    )

    layout = ui.VGroup(
        {"Spacing": 6, "Margin": 12},
        [
            ui.HGroup(
                {"Weight": 0, "Spacing": 8},
                [
                    ui.Label(
                        {
                            "Text": "FELA OPEN 1.0 (v%s)  -  AI Kinetic Subtitles & Whole Timeline Studio" % APP_VERSION,
                            "StyleSheet": "QLabel { color: #ffffff; font-weight: bold; font-size: 15px; }",
                            "Weight": 1,
                        }
                    ),
                ],
            ),
            ui.HGroup({"Weight": 1, "Spacing": 14}, [left_col, right_col]),
            ui.Button(
                {
                    "ID": "BTN_Generate",
                    "Text": "2. GENERUJ ANIMOWANE NAPISY NA CALYM TIMELINE (V2 + V3)",
                    "StyleSheet": STYLE_PRIMARY_BTN,
                    "Weight": 0,
                }
            ),
            ui.TextEdit(
                {
                    "ID": "LBL_Status",
                    "ReadOnly": True,
                    "StyleSheet": STYLE_STATUS,
                    "MinimumSize": [200, 48],
                    "MaximumSize": [16777215, 58],
                    "Weight": 0,
                }
            ),
            ui.VGap(2),
        ],
    )

    win = disp.AddWindow(
        {
            "ID": WIN_ID,
            "WindowTitle": "%s (v%s)" % (APP_NAME, APP_VERSION),
            "Geometry": [35, 20, 1260, 835],
            "MinimumSize": [1120, 745],
        },
        layout,
    )

    itm = win.GetItems()

    def set_status(msg):
        try:
            itm["LBL_Status"].PlainText = str(msg)
        except Exception:
            itm["LBL_Status"].Text = str(msg)

    set_status(
        "Gotowy (Fela Open v%s - obsluga CALEGO POCIETEGO TIMELINE!). "
        "Domyslnie wybrany jest 'Caly Timeline (Auto: A1 / V1 - wszystkie ciecia)' — kliknij '1. AI Transkrybuj Caly Timeline', a potem '2. GENERUJ'." % APP_VERSION
    )

    def refresh_ai_badge():
        st = check_ai_packages()
        w_str = "OK (faster-whisper + PyAV)" if (st["whisper"] and st["av"]) else "BRAK - kliknij 'Install AI'"
        m_str = (
            "OK (MediaPipe %s)" % st["mediapipe_mode"]
            if (st["mediapipe"] and st["cv2"])
            else "Opcjonalnie (Install AI)"
        )
        itm["LBL_AIStatus"].Text = "Whisper AI: %s  |  Auto Cutout: %s" % (w_str, m_str)

    # Populate ComboBoxes
    for lbl, _ in TIMELINE_SCOPES:
        itm["CB_Scope"].AddItem(lbl)
    for lbl, _ in HERO_SLOTS:
        itm["CB_HeroSlot"].AddItem(lbl)
    for lbl, _ in AUTO_HERO_MODES:
        itm["CB_AutoHero"].AddItem(lbl)
    for lbl, _ in HOLLOW_MODES:
        itm["CB_HollowMode"].AddItem(lbl)
        itm["CB_QuickHollow"].AddItem(lbl)
    for lbl, _ in LANGUAGES:
        itm["CB_Lang"].AddItem(lbl)
    for lbl, _ in WHISPER_MODELS:
        itm["CB_Model"].AddItem(lbl)
    for lbl, _ in DEVICES:
        itm["CB_Device"].AddItem(lbl)
    for pn in PRESET_NAMES:
        itm["CB_Preset"].AddItem(pn)
    for an in ANIMATION_STYLES:
        itm["CB_Anim"].AddItem(an)
    for llbl, _ in LAYOUT_MODES:
        itm["CB_LayoutMode"].AddItem(llbl)
        itm["CB_QuickLayout"].AddItem(llbl)
    for flbl, _ in FRAME_MODES:
        itm["CB_FrameMode"].AddItem(flbl)
        itm["CB_QuickFrame"].AddItem(flbl)
    for plbl, _, _, _ in POSITION_PRESETS:
        itm["CB_PosPreset"].AddItem(plbl)
    for ff in FONT_FAMILIES:
        itm["CB_BaseFont"].AddItem(ff)
        itm["CB_HeroFont"].AddItem(ff)
    for fs in FONT_STYLES:
        itm["CB_BaseStyle"].AddItem(fs)
        itm["CB_HeroStyle"].AddItem(fs)
    for clbl, _ in COLOR_SWATCHES:
        itm["CB_BaseColor"].AddItem(clbl)
        itm["CB_HeroColor"].AddItem(clbl)
        itm["CB_BoxColor"].AddItem(clbl)
    for cm in CASE_MODES:
        itm["CB_CaseMode"].AddItem(cm)
    for bm in BEHIND_MODES:
        itm["CB_BehindMode"].AddItem(bm)
        itm["CB_QuickBehind"].AddItem(bm)
    for ti in range(2, 10):
        itm["CB_V2Track"].AddItem("V%d" % ti)
        itm["CB_V3Track"].AddItem("V%d" % ti)

    def _font_idx(name):
        try:
            return FONT_FAMILIES.index(name)
        except ValueError:
            return 0

    def _style_idx(name):
        try:
            return FONT_STYLES.index(name)
        except ValueError:
            return 0

    def _closest_color_idx(rgb):
        best_ci = 0
        best_d = 999.0
        for ci, (_, sc) in enumerate(COLOR_SWATCHES):
            d = sum((rgb[k] - sc[k]) ** 2 for k in range(3))
            if d < best_d:
                best_d = d
                best_ci = ci
        return best_ci

    def update_scope_button_labels():
        s_idx = max(0, min(len(TIMELINE_SCOPES) - 1, int(state.get("scope_idx", 0))))
        is_whole = (TIMELINE_SCOPES[s_idx][1] != "single_clip")
        if is_whole:
            itm["BTN_Transcribe"].Text = "1. AI Transkrybuj Caly Timeline"
            itm["BTN_Generate"].Text = "2. GENERUJ ANIMOWANE NAPISY NA CALYM TIMELINE (V2 + V3)"
        else:
            itm["BTN_Transcribe"].Text = "1. AI Transkrybuj Klip"
            itm["BTN_Generate"].Text = "2. GENERUJ ANIMOWANE NAPISY NA KLIP (V2 + V3)"

    def update_live_preview():
        try:
            ed_txt = str(itm["TE_Editor"].PlainText or "")
        except Exception:
            ed_txt = ""
        try:
            itm["LBL_LivePreview"].Text = build_live_preview_html(state, ed_txt)
        except Exception:
            pass

    def refresh_gallery_cards():
        cat_idx = gallery_state["cat_idx"]
        cat_key = GALLERY_CATEGORIES[cat_idx][1]

        for ci in range(len(GALLERY_CATEGORIES)):
            itm["BTN_Cat_%d" % ci].StyleSheet = STYLE_CAT_ACTIVE if ci == cat_idx else STYLE_CAT_INACTIVE

        matching = [
            i for i, pname in enumerate(PRESET_NAMES)
            if BUILTIN_PRESETS[pname].get("category") == cat_key
        ]
        while len(matching) < 6:
            matching.append(0)
        gallery_state["slot_presets"] = matching[:6]

        active_p = int(state.get("preset_idx", 0))
        for slot in range(6):
            p_idx = gallery_state["slot_presets"][slot]
            pname = PRESET_NAMES[p_idx]
            pdict = BUILTIN_PRESETS[pname]
            is_act = (p_idx == active_p)
            sub = pdict.get("subtitle", "")
            itm["CARD_LBL_%d" % slot].Text = pdict.get("preview_html", pname)
            itm["CARD_LBL_%d" % slot].StyleSheet = STYLE_CARD_PREVIEW_ACTIVE if is_act else STYLE_CARD_PREVIEW_IDLE
            btn_lbl = ("* " if is_act else "") + pname.split("(")[0].strip()
            itm["CARD_BTN_%d" % slot].Text = btn_lbl
            itm["CARD_BTN_%d" % slot].ToolTip = "%s — %s" % (pname, sub)
            itm["CARD_BTN_%d" % slot].StyleSheet = STYLE_CARD_BTN_ACTIVE if is_act else STYLE_CARD_BTN_IDLE

    def set_right_tab(tab_idx):
        tab_idx = int(tab_idx)
        try:
            itm["RightStack"].CurrentIndex = tab_idx
        except Exception:
            pass
        try:
            itm["PAGE_Gallery"].Hidden = (tab_idx != 0)
            itm["PAGE_Manual"].Hidden = (tab_idx != 1)
        except Exception:
            pass
        itm["BTN_TabGallery"].StyleSheet = STYLE_TAB_ACTIVE if tab_idx == 0 else STYLE_TAB_INACTIVE
        itm["BTN_TabManual"].StyleSheet = STYLE_TAB_ACTIVE if tab_idx == 1 else STYLE_TAB_INACTIVE
        try:
            win.RecalcLayout()
        except Exception:
            pass

    def _report_font_selection(role_label, font_name, style_name):
        fmap = bridge.font_map
        if not fmap:
            return
        res_f, res_s = resolve_font_and_style(font_name, style_name, font_map=fmap)
        if font_name.lower() not in fmap and not any(
            k.startswith(font_name.lower() + " ") or k.startswith(font_name.lower() + "-") for k in fmap
        ):
            set_status(
                "Uwaga (%s): czcionka '%s' nie jest zainstalowana w systemie -> fallback '%s' (%s). "
                "Pobierz '%s' za darmo z Google Fonts i zrestartuj Resolve."
                % (role_label, font_name, res_f, res_s, font_name)
            )
        else:
            set_status("Czcionka (%s): %s  |  Grubosc w Resolve: %s (%s)" % (role_label, font_name, res_f, res_s))

    def _hero_slot_keys():
        """Return state keys (font, style, color_idx, color, boost) for active Hero slot 1/2/3."""
        s = int(state.get("hero_slot_idx", 0))
        if s == 1:
            return "hero2_font", "hero2_style", "hero2_color_idx", "hero2_color", "hero2_boost", 2
        if s == 2:
            return "hero3_font", "hero3_style", "hero3_color_idx", "hero3_color", "hero3_boost", 3
        return "hero_font", "hero_style", "hero_color_idx", "hero_color", "hero_boost", 1

    def _get_auto_hero_mode():
        idx = max(0, min(len(AUTO_HERO_MODES) - 1, int(state.get("auto_hero_mode_idx", 1))))
        return AUTO_HERO_MODES[idx][1]

    def sync_ui():
        syncing["active"] = True
        try:
            itm["CB_Scope"].CurrentIndex = max(0, min(len(TIMELINE_SCOPES) - 1, int(state.get("scope_idx", 0))))
            h_slot_i = max(0, min(len(HERO_SLOTS) - 1, int(state.get("hero_slot_idx", 0))))
            ah_i = max(0, min(len(AUTO_HERO_MODES) - 1, int(state.get("auto_hero_mode_idx", 1))))
            hol_i = max(0, min(len(HOLLOW_MODES) - 1, int(state.get("hollow_mode_idx", 0))))
            itm["CB_HeroSlot"].CurrentIndex = h_slot_i
            itm["CB_AutoHero"].CurrentIndex = ah_i
            itm["CB_HollowMode"].CurrentIndex = hol_i
            itm["CB_QuickHollow"].CurrentIndex = hol_i
            itm["CB_Lang"].CurrentIndex = int(state.get("lang_idx", 0))
            itm["CB_Model"].CurrentIndex = int(state.get("model_idx", 0))
            itm["CB_Device"].CurrentIndex = int(state.get("device_idx", 0))
            itm["CB_Preset"].CurrentIndex = max(0, min(len(PRESET_NAMES) - 1, int(state.get("preset_idx", 0))))
            itm["CB_Anim"].CurrentIndex = int(state.get("anim_idx", 0))
            lm_i = int(state.get("layout_mode_idx", 0))
            fm_i = int(state.get("frame_mode_idx", 0))
            bm_i = int(state.get("behind_mode_idx", 0))
            itm["CB_LayoutMode"].CurrentIndex = lm_i
            itm["CB_QuickLayout"].CurrentIndex = lm_i
            itm["CB_FrameMode"].CurrentIndex = fm_i
            itm["CB_QuickFrame"].CurrentIndex = fm_i
            itm["CB_BehindMode"].CurrentIndex = bm_i
            itm["CB_QuickBehind"].CurrentIndex = bm_i
            itm["CB_PosPreset"].CurrentIndex = int(state.get("pos_preset_idx", 0))
            itm["CB_BaseFont"].CurrentIndex = _font_idx(state.get("base_font", "Montserrat"))
            itm["CB_BaseStyle"].CurrentIndex = _style_idx(state.get("base_style", "ExtraBold"))
            itm["CB_BaseColor"].CurrentIndex = int(state.get("base_color_idx", 1))

            hf_k, hs_k, hci_k, _, hb_k, h_num = _hero_slot_keys()
            itm["LBL_HeroFont"].Text = "Hero %d:" % h_num
            itm["LBL_HeroStyle"].Text = "Hero %d:" % h_num
            itm["LBL_HeroColor"].Text = "H%d:" % h_num
            itm["CB_HeroFont"].CurrentIndex = _font_idx(state.get(hf_k, "Montserrat"))
            itm["CB_HeroStyle"].CurrentIndex = _style_idx(state.get(hs_k, "ExtraBold"))
            itm["CB_HeroColor"].CurrentIndex = max(0, min(len(COLOR_SWATCHES) - 1, int(state.get(hci_k, 1))))

            itm["CB_BoxColor"].CurrentIndex = max(0, min(len(COLOR_SWATCHES) - 1, int(state.get("box_color_idx", 12))))
            itm["CB_CaseMode"].CurrentIndex = int(state.get("case_mode_idx", 1))
            itm["CB_V2Track"].CurrentIndex = max(0, int(state.get("v2_track", 2)) - 2)
            itm["CB_V3Track"].CurrentIndex = max(0, int(state.get("v3_track", 3)) - 2)

            itm["CHK_MixedSize"].Checked = bool(state.get("mixed_sizing", True))
            itm["CHK_BoxHero"].Checked = bool(state.get("box_hero", False))

            for key, _, mn, mx, dv, fmt in SLIDER_SPECS:
                st_key = hb_k if key == "hero_boost" else key
                val = int(max(mn, min(mx, state.get(st_key, dv))))
                state[st_key] = val
                itm["SL_" + key].Value = val
                itm["VAL_" + key].Text = fmt(val)
            itm["SL_QuickHold"].Value = int(state.get("hold_ms", 650))
            itm["VAL_QuickHold"].Text = "+%.2fs" % (int(state.get("hold_ms", 650)) / 1000.0)
        finally:
            syncing["active"] = False
        update_scope_button_labels()
        refresh_gallery_cards()
        update_live_preview()

    def apply_preset_by_index(idx):
        idx = max(0, min(int(idx), len(PRESET_NAMES) - 1))
        state["preset_idx"] = idx
        pname = PRESET_NAMES[idx]
        pdict = BUILTIN_PRESETS[pname]
        for k, v in pdict.items():
            if k not in ("category", "subtitle", "preview_html"):
                state[k] = list(v) if isinstance(v, list) else v
        _, _, _, dyn = POSITION_PRESETS[int(state.get("pos_preset_idx", 0))]
        state["dynamic_alt"] = dyn
        state["base_color_idx"] = _closest_color_idx(pdict.get("base_color", [1.0, 1.0, 1.0]))
        state["hero_color_idx"] = _closest_color_idx(pdict.get("hero_color", [1.0, 0.78, 0.16]))
        if "box_color" in pdict:
            state["box_color"] = list(pdict["box_color"])
            state["box_color_idx"] = _closest_color_idx(pdict["box_color"])
        elif pdict.get("box_hero", False):
            state["box_color"] = [0.10, 0.10, 0.12]
            state["box_color_idx"] = _closest_color_idx(state["box_color"])
        if pdict.get("uppercase_all", False):
            state["case_mode_idx"] = 1
        elif pdict.get("uppercase_hero", True):
            state["case_mode_idx"] = 0
        else:
            state["case_mode_idx"] = 2

        cat_key = pdict.get("category", "reels")
        for ci, (_, ck) in enumerate(GALLERY_CATEGORIES):
            if ck == cat_key:
                gallery_state["cat_idx"] = ci
                break
        sync_ui()
        set_status("Wybrano styl: %s — %s" % (pname, pdict.get("subtitle", "")))

    sync_ui()
    refresh_ai_badge()
    set_right_tab(0)

    def on_close(ev):
        disp.ExitLoop()

    win.On[WIN_ID].Close = on_close

    # Tab & Category Switching
    win.On["BTN_TabGallery"].Clicked = lambda ev: set_right_tab(0)
    win.On["BTN_TabManual"].Clicked = lambda ev: set_right_tab(1)
    win.On["BTN_GoManual"].Clicked = lambda ev: set_right_tab(1)

    for ci in range(len(GALLERY_CATEGORIES)):
        def _bind_cat(c_i):
            def _on_cat(ev):
                gallery_state["cat_idx"] = c_i
                refresh_gallery_cards()
            win.On["BTN_Cat_%d" % c_i].Clicked = _on_cat
        _bind_cat(ci)

    for slot in range(6):
        def _bind_card(s_i):
            def _on_card(ev):
                p_idx = gallery_state["slot_presets"][s_i]
                apply_preset_by_index(p_idx)
            win.On["CARD_BTN_%d" % s_i].Clicked = _on_card
        _bind_card(slot)

    def on_editor_changed(ev):
        if not syncing["active"]:
            update_live_preview()

    win.On["TE_Editor"].TextChanged = on_editor_changed

    def on_install_ai(ev):
        _, msg = launch_ai_installer_terminal()
        set_status(msg)

    def on_check_ai(ev):
        refresh_ai_badge()
        set_status("Sprawdzono status lokalnych pakietow AI.")

    win.On["BTN_InstallAI"].Clicked = on_install_ai
    win.On["BTN_CheckAI"].Clicked = on_check_ai

    def on_scope_chg(ev):
        if not syncing["active"]:
            idx = max(0, min(len(TIMELINE_SCOPES) - 1, int(itm["CB_Scope"].CurrentIndex)))
            state["scope_idx"] = idx
            mem["origin_frame"] = None
            update_scope_button_labels()
            lbl, key = TIMELINE_SCOPES[idx]
            if key == "single_clip":
                set_status("Zakres: %s — napisy zostana wygenerowane tylko dla klipu pod glowica." % lbl)
            else:
                set_status("Zakres: %s — transkrypcja i napisy obejma wszystkie pociete klipy na osi czasu naraz!" % lbl)

    def on_lang_chg(ev):
        if not syncing["active"]:
            state["lang_idx"] = int(itm["CB_Lang"].CurrentIndex)

    def on_model_chg(ev):
        if not syncing["active"]:
            state["model_idx"] = int(itm["CB_Model"].CurrentIndex)

    def on_device_chg(ev):
        if not syncing["active"]:
            state["device_idx"] = int(itm["CB_Device"].CurrentIndex)

    def on_auto_hero_chg(ev):
        if not syncing["active"]:
            idx = max(0, min(len(AUTO_HERO_MODES) - 1, int(itm["CB_AutoHero"].CurrentIndex)))
            state["auto_hero_mode_idx"] = idx
            lbl = AUTO_HERO_MODES[idx][0]
            _regroup_from_available_words(auto_trigger=True)
            set_status("Tryb Auto Hero: %s — przeliczono poziomy *H1* / **H2** / ***H3***!" % lbl)

    def on_preset_chg(ev):
        if not syncing["active"]:
            apply_preset_by_index(int(itm["CB_Preset"].CurrentIndex))

    def on_anim_chg(ev):
        if not syncing["active"]:
            state["anim_idx"] = int(itm["CB_Anim"].CurrentIndex)
            update_live_preview()

    def _set_layout_mode(idx):
        state["layout_mode_idx"] = idx
        sync_ui()
        lbl, key = LAYOUT_MODES[max(0, min(idx, len(LAYOUT_MODES) - 1))]
        tips = {
            "inline_wrap": "Slowa obok siebie z automatycznym zawijaniem do nowej linii.",
            "single_line": "Wszystkie slowa frazy scisle obok siebie w jednej linii.",
            "stacked": "Kazde slowo w osobnej linii jedno pod drugim (pionowy stos).",
            "random_words": "Kazde slowo laduje w losowym miejscu ekranu bez nakladania!",
            "random_phrase": "Cala fraza jest czytelnie zgrupowana, ale losowo przeskakuje po ekranie!",
            "staircase": "Slowa ukladaja sie schodkowo (kaskada Fela).",
            "hero_break": "Zwykle slowa w gornej linii (np. KTORE TERAZ), a *HERO* w osobnej ogromnej linii pod spodem!",
        }
        set_status("Uklad napisow: %s — %s" % (lbl, tips.get(key, "")))

    def on_layout_mode_chg(ev):
        if not syncing["active"]:
            _set_layout_mode(int(itm["CB_LayoutMode"].CurrentIndex))

    def on_quick_layout_chg(ev):
        if not syncing["active"]:
            _set_layout_mode(int(itm["CB_QuickLayout"].CurrentIndex))

    def _set_frame_mode(idx):
        state["frame_mode_idx"] = idx
        lbl, key = FRAME_MODES[max(0, min(idx, len(FRAME_MODES) - 1))]
        if key in ("vert_9_16", "vert_in_16_9") and int(state.get("pos_y", 18)) < 22:
            state["pos_y"] = 26
        sync_ui()
        set_status("Wybrano ramke napisow: %s." % lbl)

    def on_frame_mode_chg(ev):
        if not syncing["active"]:
            _set_frame_mode(int(itm["CB_FrameMode"].CurrentIndex))

    def on_quick_frame_chg(ev):
        if not syncing["active"]:
            _set_frame_mode(int(itm["CB_QuickFrame"].CurrentIndex))

    def on_pos_preset_chg(ev):
        if syncing["active"]:
            return
        idx = int(itm["CB_PosPreset"].CurrentIndex)
        state["pos_preset_idx"] = idx
        _, px, py, dyn = POSITION_PRESETS[max(0, min(idx, len(POSITION_PRESETS) - 1))]
        state["pos_x"] = px
        state["pos_y"] = py
        state["dynamic_alt"] = dyn
        sync_ui()

    def on_base_font_chg(ev):
        if not syncing["active"]:
            state["base_font"] = FONT_FAMILIES[int(itm["CB_BaseFont"].CurrentIndex)]
            _report_font_selection("Tekst", state["base_font"], state.get("base_style", "Regular"))
            update_live_preview()

    def on_hero_font_chg(ev):
        if not syncing["active"]:
            hf_k, hs_k, _, _, _, h_num = _hero_slot_keys()
            state[hf_k] = FONT_FAMILIES[int(itm["CB_HeroFont"].CurrentIndex)]
            _report_font_selection("HERO %d" % h_num, state[hf_k], state.get(hs_k, "Bold"))
            update_live_preview()

    def on_base_style_chg(ev):
        if not syncing["active"]:
            state["base_style"] = FONT_STYLES[int(itm["CB_BaseStyle"].CurrentIndex)]
            _report_font_selection("Tekst", state.get("base_font", "Montserrat"), state["base_style"])
            update_live_preview()

    def on_hero_style_chg(ev):
        if not syncing["active"]:
            hf_k, hs_k, _, _, _, h_num = _hero_slot_keys()
            state[hs_k] = FONT_STYLES[int(itm["CB_HeroStyle"].CurrentIndex)]
            _report_font_selection("HERO %d" % h_num, state.get(hf_k, "Montserrat"), state[hs_k])
            update_live_preview()

    def on_base_col_chg(ev):
        if not syncing["active"]:
            ci = int(itm["CB_BaseColor"].CurrentIndex)
            state["base_color_idx"] = ci
            state["base_color"] = list(COLOR_SWATCHES[ci][1])
            update_live_preview()

    def on_hero_col_chg(ev):
        if not syncing["active"]:
            _, _, hci_k, hc_k, _, _ = _hero_slot_keys()
            ci = int(itm["CB_HeroColor"].CurrentIndex)
            state[hci_k] = ci
            state[hc_k] = list(COLOR_SWATCHES[ci][1])
            update_live_preview()

    def on_hero_slot_chg(ev):
        if not syncing["active"]:
            idx = max(0, min(len(HERO_SLOTS) - 1, int(itm["CB_HeroSlot"].CurrentIndex)))
            state["hero_slot_idx"] = idx
            sync_ui()
            lbl, h_num = HERO_SLOTS[idx]
            set_status("Edytujesz ustawienia dla %s (czcionka, grubosc, kolor i Hero Boost)." % lbl)

    def _set_hollow_mode(idx):
        idx = max(0, min(len(HOLLOW_MODES) - 1, int(idx)))
        state["hollow_mode_idx"] = idx
        sync_ui()
        lbl, key = HOLLOW_MODES[idx]
        if key == "off":
            set_status("Wypelnienie: %s (napisy wypelnione kolorem; pojedyncze slowo nadal mozesz dac w ~ramka~)." % lbl)
        else:
            set_status("Tryb samej ramki (bez wypelnienia): %s — grubosc obrysu regulujesz suwakiem 'Outline'!" % lbl)

    def on_hollow_mode_chg(ev):
        if not syncing["active"]:
            _set_hollow_mode(int(itm["CB_HollowMode"].CurrentIndex))

    def on_quick_hollow_chg(ev):
        if not syncing["active"]:
            _set_hollow_mode(int(itm["CB_QuickHollow"].CurrentIndex))

    def on_box_col_chg(ev):
        if not syncing["active"]:
            ci = int(itm["CB_BoxColor"].CurrentIndex)
            state["box_color_idx"] = ci
            state["box_color"] = list(COLOR_SWATCHES[ci][1])
            update_live_preview()

    def on_case_mode_chg(ev):
        if not syncing["active"]:
            cm = int(itm["CB_CaseMode"].CurrentIndex)
            state["case_mode_idx"] = cm
            state["uppercase_all"] = (cm == 1)
            state["uppercase_hero"] = (cm == 0)
            update_live_preview()

    def _set_behind_mode(idx):
        state["behind_mode_idx"] = idx
        sync_ui()

    def on_behind_chg(ev):
        if not syncing["active"]:
            _set_behind_mode(int(itm["CB_BehindMode"].CurrentIndex))

    def on_quick_behind_chg(ev):
        if not syncing["active"]:
            _set_behind_mode(int(itm["CB_QuickBehind"].CurrentIndex))

    def on_v2_chg(ev):
        if not syncing["active"]:
            state["v2_track"] = int(itm["CB_V2Track"].CurrentIndex) + 2

    def on_v3_chg(ev):
        if not syncing["active"]:
            state["v3_track"] = int(itm["CB_V3Track"].CurrentIndex) + 2

    win.On["CB_Scope"].CurrentIndexChanged = on_scope_chg
    win.On["CB_HeroSlot"].CurrentIndexChanged = on_hero_slot_chg
    win.On["CB_HollowMode"].CurrentIndexChanged = on_hollow_mode_chg
    win.On["CB_QuickHollow"].CurrentIndexChanged = on_quick_hollow_chg
    win.On["CB_Lang"].CurrentIndexChanged = on_lang_chg
    win.On["CB_Model"].CurrentIndexChanged = on_model_chg
    win.On["CB_Device"].CurrentIndexChanged = on_device_chg
    win.On["CB_AutoHero"].CurrentIndexChanged = on_auto_hero_chg
    win.On["CB_Preset"].CurrentIndexChanged = on_preset_chg
    win.On["CB_Anim"].CurrentIndexChanged = on_anim_chg
    win.On["CB_LayoutMode"].CurrentIndexChanged = on_layout_mode_chg
    win.On["CB_QuickLayout"].CurrentIndexChanged = on_quick_layout_chg
    win.On["CB_FrameMode"].CurrentIndexChanged = on_frame_mode_chg
    win.On["CB_QuickFrame"].CurrentIndexChanged = on_quick_frame_chg
    win.On["CB_PosPreset"].CurrentIndexChanged = on_pos_preset_chg
    win.On["CB_BaseFont"].CurrentIndexChanged = on_base_font_chg
    win.On["CB_HeroFont"].CurrentIndexChanged = on_hero_font_chg
    win.On["CB_BaseStyle"].CurrentIndexChanged = on_base_style_chg
    win.On["CB_HeroStyle"].CurrentIndexChanged = on_hero_style_chg
    win.On["CB_BaseColor"].CurrentIndexChanged = on_base_col_chg
    win.On["CB_HeroColor"].CurrentIndexChanged = on_hero_col_chg
    win.On["CB_BoxColor"].CurrentIndexChanged = on_box_col_chg
    win.On["CB_CaseMode"].CurrentIndexChanged = on_case_mode_chg
    win.On["CB_BehindMode"].CurrentIndexChanged = on_behind_chg
    win.On["CB_QuickBehind"].CurrentIndexChanged = on_quick_behind_chg
    win.On["CB_V2Track"].CurrentIndexChanged = on_v2_chg
    win.On["CB_V3Track"].CurrentIndexChanged = on_v3_chg

    def on_chk_mixed(ev):
        state["mixed_sizing"] = bool(itm["CHK_MixedSize"].Checked)
        update_live_preview()

    def on_chk_box(ev):
        state["box_hero"] = bool(itm["CHK_BoxHero"].Checked)
        update_live_preview()

    win.On["CHK_MixedSize"].Clicked = on_chk_mixed
    win.On["CHK_BoxHero"].Clicked = on_chk_box

    def _regroup_from_available_words(auto_trigger=False):
        """Regroup phrases using stored Whisper words, or fall back to editor words."""
        source_words = mem["words"]
        if not source_words:
            raw_ed = str(itm["TE_Editor"].PlainText or "")
            ed_phrases = editor_text_to_phrases(raw_ed)
            flat = []
            for ep in ed_phrases:
                for w in ep["words"]:
                    flat.append({"text": w["text"], "start": w["start"], "end": w["end"]})
            source_words = flat

        if not source_words:
            if not auto_trigger:
                set_status("Brak slow do przeliczenia. Najpierw uruchom transkrypcje lub wstaw Demo PL.")
            return

        mem["phrases"] = group_words_into_phrases(
            source_words,
            max_words=int(state["max_words"]),
            mixed_sizing=bool(state["mixed_sizing"]),
            min_dur_sec=float(state.get("min_dur_ms", 900)) / 1000.0,
            auto_hero_mode=_get_auto_hero_mode(),
        )
        syncing["active"] = True
        try:
            itm["TE_Editor"].PlainText = phrases_to_editor_text(mem["phrases"])
        finally:
            syncing["active"] = False
        update_live_preview()
        set_status(
            "Przeliczono podzial na %d fraz (Max Words: %d | Min. Czas: %.2fs). Kliknij '2. GENERUJ'!"
            % (len(mem["phrases"]), int(state["max_words"]), float(state.get("min_dur_ms", 900)) / 1000.0)
        )

    def on_quick_hold_chg(ev):
        if syncing["active"]:
            return
        v = int(itm["SL_QuickHold"].Value)
        state["hold_ms"] = v
        txt = "+%.2fs" % (v / 1000.0)
        itm["VAL_QuickHold"].Text = txt
        syncing["active"] = True
        try:
            itm["SL_hold_ms"].Value = v
            itm["VAL_hold_ms"].Text = txt
        finally:
            syncing["active"] = False
        update_live_preview()

    win.On["SL_QuickHold"].ValueChanged = on_quick_hold_chg

    for key, _, _, _, _, fmt in SLIDER_SPECS:
        def _bind_sl(k, f):
            def _on_v(ev):
                if syncing["active"]:
                    return
                v = int(itm["SL_" + k].Value)
                if k == "hero_boost":
                    _, _, _, _, hb_k, _ = _hero_slot_keys()
                    state[hb_k] = v
                else:
                    state[k] = v
                itm["VAL_" + k].Text = f(v)
                if k == "hold_ms":
                    syncing["active"] = True
                    try:
                        itm["SL_QuickHold"].Value = v
                        itm["VAL_QuickHold"].Text = f(v)
                    finally:
                        syncing["active"] = False
                if k in ("global_scale", "hero_boost", "small_scale", "line_spacing", "hold_ms"):
                    update_live_preview()

            def _on_rel(ev):
                if syncing["active"]:
                    return
                if k in ("max_words", "min_dur_ms"):
                    _regroup_from_available_words(auto_trigger=True)

            win.On["SL_" + k].ValueChanged = _on_v
            win.On["SL_" + k].SliderReleased = _on_rel
        _bind_sl(key, fmt)

    def on_transcribe(ev):
        ai_st = check_ai_packages()
        if not (ai_st["whisper"] and ai_st["av"]):
            set_status("Brak faster-whisper lub PyAV. Kliknij najpierw 'Install AI' w prawym gornym rogu lewej kolumny.")
            return

        lang_code = LANGUAGES[state["lang_idx"]][1]
        model_name = WHISPER_MODELS[state["model_idx"]][1]
        dev_name = DEVICES[state["device_idx"]][1]
        s_idx = max(0, min(len(TIMELINE_SCOPES) - 1, int(state.get("scope_idx", 0))))
        scope_key = TIMELINE_SCOPES[s_idx][1]

        if scope_key == "single_clip":
            _, _, _, meta, err = bridge.get_active_video_clip()
            if err:
                set_status(err)
                return
            if not meta["media_path"] or not os.path.isfile(meta["media_path"]):
                set_status("Nie znaleziono pliku zrodlowego na dysku dla klipu '%s'." % meta["name"])
                return

            set_status("Transkrypcja AI (%s, %s) klipu '%s' (%.1fs)... prosze czekac..." % (
                model_name, dev_name, meta["name"], meta["duration_sec"]
            ))
            try:
                t0 = time.time()
                words, det_lang, used_dev = run_whisper_transcription(
                    meta["media_path"], meta["start_sec"], meta["duration_sec"], lang_code, model_name, dev_name
                )
                if not words:
                    set_status("Whisper nie wykryl mowy w tym fragmencie klipu.")
                    return
                mem["origin_frame"] = None
                mem["words"] = words
                mem["phrases"] = group_words_into_phrases(
                    words,
                    max_words=int(state["max_words"]),
                    mixed_sizing=bool(state["mixed_sizing"]),
                    min_dur_sec=float(state.get("min_dur_ms", 900)) / 1000.0,
                    auto_hero_mode=_get_auto_hero_mode(),
                )
                itm["TE_Editor"].PlainText = phrases_to_editor_text(mem["phrases"])
                update_live_preview()
                set_status("Transkrypcja GOTOWA (%.1fs, %s, jezyk: %s): %d slow -> %d fraz. Kliknij '2. GENERUJ'!" % (
                    time.time() - t0, used_dev, det_lang, len(words), len(mem["phrases"])
                ))
            except Exception as exc:
                set_status("Blad transkrypcji AI: %s" % str(exc))
            return

        # Whole Timeline / Cut Timeline transcription across all clips simultaneously
        _, _, info, tl_meta, err = bridge.get_timeline_clips_for_scope(scope_key)
        if err:
            set_status(err)
            return

        clips = tl_meta["clips"]
        set_status(
            "Transkrypcja AI CALEGO TIMELINE (%s, %s | zrodlo: %s | %d ciec/klipow | %.1fs)... prosze czekac..."
            % (model_name, dev_name, tl_meta["source_desc"], len(clips), tl_meta["duration_sec"])
        )
        try:
            t0 = time.time()
            words, det_lang, used_dev, used_clips, skipped_clips = run_whisper_timeline_transcription(
                clips,
                tl_meta["origin_frame"],
                tl_meta["end_frame"],
                info["fps"],
                lang_code,
                model_name,
                dev_name,
            )
            if not words:
                set_status("Whisper nie wykryl mowy na osi czasu (%s)." % tl_meta["source_desc"])
                return
            mem["origin_frame"] = tl_meta["origin_frame"]
            mem["words"] = words
            mem["phrases"] = group_words_into_phrases(
                words,
                max_words=int(state["max_words"]),
                mixed_sizing=bool(state["mixed_sizing"]),
                min_dur_sec=float(state.get("min_dur_ms", 900)) / 1000.0,
                auto_hero_mode=_get_auto_hero_mode(),
            )
            itm["TE_Editor"].PlainText = phrases_to_editor_text(mem["phrases"])
            update_live_preview()
            skip_note = (" (pominieto %d bez audio)" % skipped_clips) if skipped_clips > 0 else ""
            set_status(
                "Transkrypcja CALEGO TIMELINE GOTOWA (%.1fs, %s, jezyk: %s | %d klipow z %s%s): "
                "%d slow -> %d fraz. Kliknij '2. GENERUJ'!"
                % (
                    time.time() - t0,
                    used_dev,
                    det_lang,
                    used_clips,
                    tl_meta["source_desc"],
                    skip_note,
                    len(words),
                    len(mem["phrases"]),
                )
            )
        except Exception as exc:
            set_status("Blad transkrypcji calego timeline: %s" % str(exc))

    def on_regroup(ev):
        _regroup_from_available_words(auto_trigger=False)

    def on_load_srt(ev):
        try:
            picked = fus.RequestFile(os.path.expanduser("~"))
            if not picked:
                return
            phrases = parse_srt_file(
                str(picked),
                mixed_sizing=bool(state["mixed_sizing"]),
                auto_hero_mode=_get_auto_hero_mode(),
            )
            if not phrases:
                set_status("Plik .SRT byl pusty lub niepoprawny.")
                return
            mem["words"] = []
            mem["origin_frame"] = None
            mem["phrases"] = phrases
            itm["TE_Editor"].PlainText = phrases_to_editor_text(phrases)
            update_live_preview()
            set_status("Wczytano %d fraz z pliku %s." % (len(phrases), os.path.basename(str(picked))))
        except Exception as exc:
            set_status("Blad wczytywania .SRT: %s" % str(exc))

    def on_demo_pl(ev):
        demo_txt = (
            "[00.00 - 01.70] KTORE TERAZ *WIDZISZ* ~RAMKA~\n"
            "[01.75 - 03.40] _ale_ **FELA OPEN** _robi to_ ***AUTOMATYCZNIE***\n"
            "[03.45 - 05.20] _animuje_ *TEKST* _i chowa go_ ~**ZA POSTACIA**~"
        )
        itm["TE_Editor"].PlainText = demo_txt
        mem["words"] = []
        mem["origin_frame"] = None
        mem["phrases"] = editor_text_to_phrases(demo_txt)
        update_live_preview()
        set_status("Wstawiono Demo PL z *HERO 1*, **HERO 2**, ***HERO 3*** i ~sama ramka~. Kliknij '2. GENERUJ'!")

    def on_export_srt(ev):
        raw = str(itm["TE_Editor"].PlainText or "")
        phrases = editor_text_to_phrases(raw, orig_words=mem["words"])
        if not phrases:
            set_status("Brak fraz do eksportu .SRT.")
            return
        base = "".join(c if (c.isalnum() or c in "_-") else "_" for c in str(itm["LE_PresetName"].Text or "Fela_Subtitles"))
        out_srt = os.path.join(_base_doc_dir(), base + ".srt")
        try:
            export_phrases_to_srt(phrases, out_srt)
            set_status("Wyeksportowano .SRT: %s" % out_srt)
        except Exception as exc:
            set_status("Blad eksportu .SRT: %s" % str(exc))

    def on_generate(ev):
        raw = str(itm["TE_Editor"].PlainText or "")
        phrases = editor_text_to_phrases(raw, orig_words=mem["words"])
        if not phrases:
            set_status("Edytor napisow jest pusty. Kliknij '1. AI Transkrybuj Caly Timeline' lub 'Wstaw Demo PL'.")
            return
        s_idx = max(0, min(len(TIMELINE_SCOPES) - 1, int(state.get("scope_idx", 0))))
        scope_label = "calym timeline" if TIMELINE_SCOPES[s_idx][1] != "single_clip" else "aktywnym klipie"
        set_status("Generowanie %d kinetycznych klipow napisow na %s..." % (len(phrases), scope_label))
        try:
            ok, msg = bridge.generate_subtitles_on_timeline(
                phrases,
                state,
                status_cb=set_status,
                origin_frame_override=mem.get("origin_frame"),
            )
            set_status(msg)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            set_status("Blad generowania napisow: %s" % str(exc))

    def on_save_preset(ev):
        raw_name = str(itm["LE_PresetName"].Text or "Moj_Styl_Fela").strip()
        clean = "".join(c if (c.isalnum() or c in "_- ") else "_" for c in raw_name).replace(" ", "_") or "Moj_Styl_Fela"
        path = os.path.join(presets_folder(), clean + ".json")
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2)
            set_status("Zapisano preset stylu: %s" % path)
        except Exception as exc:
            set_status("Blad zapisu presetu: %s" % str(exc))

    def on_load_preset(ev):
        try:
            picked = fus.RequestFile(presets_folder())
            if not picked:
                return
            with open(str(picked), "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                for k, v in loaded.items():
                    if k in state:
                        state[k] = v
                sync_ui()
                set_status("Wczytano wlasny preset: %s" % os.path.basename(str(picked)))
        except Exception as exc:
            set_status("Blad wczytywania presetu: %s" % str(exc))

    win.On["BTN_Transcribe"].Clicked = on_transcribe
    win.On["BTN_Regroup"].Clicked = on_regroup
    win.On["BTN_LoadSRT"].Clicked = on_load_srt
    win.On["BTN_DemoPL"].Clicked = on_demo_pl
    win.On["BTN_ExportSRT"].Clicked = on_export_srt
    win.On["BTN_Generate"].Clicked = on_generate
    win.On["BTN_SavePreset"].Clicked = on_save_preset
    win.On["BTN_LoadPreset"].Clicked = on_load_preset

    win.Show()
    # Workaround for DaVinci Resolve UIManager ui.Stack initial overlap bug:
    # force a real index toggle (1 -> 0) and layout pass AFTER the window is shown.
    set_right_tab(1)
    set_right_tab(0)
    disp.RunLoop()
    win.Hide()


if __name__ == "__main__" or "resolve" in globals() or "fusion" in globals() or "fu" in globals():
    try:
        launch_fela_panel()
    except Exception:
        import traceback
        traceback.print_exc()