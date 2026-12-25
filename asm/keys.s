@ The letters page of the name entry. The game drew each key at the left of its 12 px, which only a full-width letter
@ fills; the English letters go in the middle, each by its own width. Assembled after vwf.s (string_width).

@ instead of the drawing call (02007db8) at 0202aa14: r0 = x, r1 = y, r2 = colours, r3 = the letter, two words on the
@ stack for that call
key_draw:
    push {r0, r1, r2, r3, r4, lr}
    mov r0, r3
    mov r2, #1
    bl string_width
    rsb r4, r0, #13             @ a letter's width has 1 px of space at its right
    ldr r0, [sp]
    add r0, r0, r4, asr #1
    str r0, [sp]
    pop {r0, r1, r2, r3, r4, lr}
    ldr pc, lit_key_draw

lit_key_draw: .word 0x02007db8
