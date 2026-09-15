
import pygame
from layout import KEYBOARD_LAYOUT

PYGAME_TO_LAYOUT = {
    pygame.K_a: 'A', pygame.K_b: 'B', pygame.K_c: 'C', pygame.K_d: 'D',
    pygame.K_e: 'E', pygame.K_f: 'F', pygame.K_g: 'G', pygame.K_h: 'H',
    pygame.K_i: 'I', pygame.K_j: 'J', pygame.K_k: 'K', pygame.K_l: 'L',
    pygame.K_m: 'M', pygame.K_n: 'N', pygame.K_o: 'O', pygame.K_p: 'P',
    pygame.K_q: 'Q', pygame.K_r: 'R', pygame.K_s: 'S', pygame.K_t: 'T',
    pygame.K_u: 'U', pygame.K_v: 'V', pygame.K_w: 'W', pygame.K_x: 'X',
    pygame.K_y: 'Y', pygame.K_z: 'Z',
    pygame.K_SPACE: 'Space', pygame.K_RETURN: 'Enter', pygame.K_BACKSPACE: 'Backspace',
    pygame.K_0: '0', pygame.K_1: '1', pygame.K_2: '2', pygame.K_3: '3',
    pygame.K_4: '4', pygame.K_5: '5', pygame.K_6: '6', pygame.K_7: '7',
    pygame.K_8: '8', pygame.K_9: '9',
    pygame.K_MINUS: '-', pygame.K_EQUALS: '=',
    pygame.K_LEFTBRACKET: '[', pygame.K_RIGHTBRACKET: ']', pygame.K_BACKSLASH: '\\',
    pygame.K_SEMICOLON: ';', pygame.K_QUOTE: "'",
    pygame.K_COMMA: ',', pygame.K_PERIOD: '.', pygame.K_SLASH: '/',
    pygame.K_LSHIFT: 'Shift', pygame.K_RSHIFT: 'Shift'
}

class InputController:
    def __init__(self, engine, view):
        self.engine = engine
        self.view = view

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            key_name = PYGAME_TO_LAYOUT.get(event.key)
            if key_name:
                # Ignore non-character action keys for lesson input check, but show pressed state
                if key_name in ['Shift', 'Backspace', 'Enter']:
                    self.view.set_key_state(key_name, 'pressed')
                    # If backspace is pressed, we could handle it later
                    return key_name, 'keydown'
                
                # Check input matching
                result = self.engine.process_input(key_name)
                if result == 'correct':
                    self.view.set_key_state(key_name, 'correct')
                elif result == 'wrong':
                    self.view.set_key_state(key_name, 'wrong')
                else:
                    self.view.set_key_state(key_name, 'pressed')
                return key_name, result
        
        elif event.type == pygame.KEYUP:
            key_name = PYGAME_TO_LAYOUT.get(event.key)
            if key_name:
                # Release the pressed state immediately
                current_state = self.view.key_states.get(key_name)
                if current_state == 'pressed':
                    self.view.set_key_state(key_name, 'default')
                return key_name, 'keyup'
                
        return None, None

