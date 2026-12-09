"""Scene Studio template — the scene engine (from the user).

``business_profile.py`` turns a business into profile.json; ``scene_renderer.py``
is a Blender script that renders the 34 story scenes as 8-bit pixel art
from that profile. ``scene_studio.py`` (the Gradio demo app) is deliberately
NOT included — our own GUI already does onboarding. ``character_creator.py``
builds the player's own shopkeeper; when the profile carries a "character",
the renderer stamps that character into every scene instead of the default owner.

Used through ``lunchrush.render_scenes`` (the bridge), never imported
directly by the app: scene_renderer.py only ever runs inside Blender.
"""

from . import business_profile

__all__ = ["business_profile"]
