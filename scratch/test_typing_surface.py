import sys
import time
import os
import pygame

# Initialize pygame headless
os.environ["SDL_VIDEODRIVER"] = "dummy"
sys.path.insert(0, ".")
pygame.init()

from font_loader import FontManager
from model import CharState, InputMode, WordGenerator, WordData
from engine import TypingEngine, GameState
from renderer import Renderer

def test_font_manager():
    print("Testing FontManager...")
    fm = FontManager()
    assert fm.font_test is not None, "Font test surface should not be None"
    advance_a = fm.get_glyph_advance("a", 48, 0.06)
    advance_b = fm.get_glyph_advance("b", 48, 0.06)
    print(f"Monospaced check: 'a' advance = {advance_a}, 'b' advance = {advance_b}")
    assert advance_a == advance_b, "JetBrains Mono glyph advances must be strictly monospaced!"
    print("FontManager PASSED.")

def test_word_generator():
    print("Testing WordGenerator...")
    gen = WordGenerator(use_punctuation=True, use_numbers=True)
    block = gen.generate_block(50)
    assert len(block) == 50, "Should generate 50 words"
    for i in range(len(block) - 1):
        assert block[i].target_text != block[i+1].target_text, "Adjacent words must never be identical"
    print("WordGenerator PASSED.")

def test_typing_engine_modes():
    print("Testing TypingEngine input modes...")
    
    # Mode B (Default: on_error = off)
    eng_b = TypingEngine(duration_sec=15, input_mode=InputMode.MODE_B)
    first_char = eng_b.words[0].target_text[0]
    eng_b.process_key(first_char)
    assert eng_b.state == GameState.RUNNING, "Engine should transition to RUNNING state on first key"
    assert eng_b.words[0].chars[0].state == CharState.CORRECT, "First char should be CORRECT"
    
    # Type wrong char in Mode B
    eng_b.process_key("z" if first_char != "z" else "x")
    assert eng_b.words[0].chars[1].state == CharState.INCORRECT, "Second char should be INCORRECT"
    assert eng_b.current_char_idx == 2, "Index should advance in Mode B even on error"

    # Mode A (stop_on_error)
    eng_a = TypingEngine(duration_sec=15, input_mode=InputMode.MODE_A)
    target_c = eng_a.words[0].target_text[0]
    wrong_c = "z" if target_c != "z" else "x"
    eng_a.process_key(wrong_c)
    assert eng_a.words[0].chars[0].state == CharState.INCORRECT, "Char state should be INCORRECT"
    assert eng_a.current_char_idx == 0, "Index should NOT advance on wrong char in Mode A"

    print("TypingEngine input modes PASSED.")

def test_renderer_frame():
    print("Testing Renderer frame draw...")
    screen = pygame.display.set_mode((1280, 720))
    eng = TypingEngine(duration_sec=15)
    ren = Renderer(screen)
    
    nav_opts = {'duration': 15, 'mode': InputMode.MODE_B, 'punct': False, 'nums': False}
    
    # Render several frames to test caret physics and layout calculation
    for _ in range(10):
        ren.render(eng, nav_opts)
        pygame.display.flip()
        time.sleep(0.016)

    # Type several characters and render frames
    for ch in "the quick brown fox":
        if ch == " ":
            eng.process_key("space")
        else:
            eng.process_key(ch)
        ren.render(eng, nav_opts)
        pygame.display.flip()
        time.sleep(0.016)

    print("Renderer frame draw PASSED.")

if __name__ == "__main__":
    test_font_manager()
    test_word_generator()
    test_typing_engine_modes()
    test_renderer_frame()
    print("ALL UNIT & RENDER SURF TESTS PASSED SUCCESSFULLY!")
