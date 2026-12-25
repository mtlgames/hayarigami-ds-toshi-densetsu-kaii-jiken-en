@ Variable-width text. Linked at the start of the extra autoload block (tools/hooks.py), called from the patch
@ sites listed there. Notes: docs/re/text-engine.md.
@
@ A "unit" is what the engine draws as one glyph record: a halfword whose low byte comes first in the string.
@ Double-byte character = one unit. Two ASCII letters = one unit (the SDK draws both). A lone ASCII letter = its
@ byte with a zero high byte.
@ Text object (lit_text): font slot n is 12 bytes at +4 + 12 * n: the file, then the SDK's NNSG2dFont (two words).

@ r0 = unit, r1 = NNSG2dFont* -> r0 = pixels
unit_width:
    push {r4, lr}
    sub sp, sp, #8
    lsl r0, r0, #16
    lsr r0, r0, #16
    str r0, [sp]
    mov r0, r1
    mov r1, #0
    mov r2, sp
    mov r3, #0
    ldr r12, lit_string_width
    blx r12
    add sp, sp, #8
    pop {r4, pc}

@ replaces "font cell width" (02001f48): r0 = text object, r1 = unit, r3 = font slot -> r0 = pixels. The game passes
@ unit 0 where it wants the height of a line: that stays the cell's size.
glyph_width:
    mov r2, #12
    mla r2, r3, r2, r0
    add r2, r2, #8
    tst r1, #0xff
    ldreq r0, [r2]
    ldreq r0, [r0, #8]
    ldrbeq r0, [r0]
    bxeq lr
    mov r0, r1
    mov r1, r2
    b unit_width

@ stands in for the width call of a message character just stored: r0, r1, r2 = its arguments, r3 = 12 * the
@ character's index. ASCII also waits half as long (frames at +6): English has about twice the letters.
char_width:
    push {r4, lr}
    ldr r12, lit_message
    add r12, r12, r3
    cmp r0, #0x80
    ldrblo r4, [r12, #6]
    addlo r4, r4, #1
    lsrlo r4, r4, #1
    strblo r4, [r12, #6]
    ldr r12, lit_width
    blx r12
    pop {r4, pc}

@ r0 = string -> r1 = next unit (0 at the end), r0 = the string after it
next_unit:
    ldrb r1, [r0]
    cmp r1, #0
    bxeq lr
    cmp r1, #0x0a
    beq unit_single
    ldrb r2, [r0, #1]
    cmp r1, #0x80
    blo unit_ascii
    cmp r1, #0xa0
    blo unit_double
    cmp r1, #0xe0
    bhs unit_double
unit_single:
    add r0, r0, #1
    bx lr
unit_ascii:
    cmp r2, #0
    beq unit_single
    cmp r2, #0x80
    bhs unit_single
unit_double:
    orr r1, r1, r2, lsl #8
    add r0, r0, #2
    bx lr

@ replaces the string width (020023dc): r0 = string (at most 64 bytes are read, as in the original), r2 = font slot
@ -> r0 = pixels
string_width:
    push {r4, r5, r6, r7, lr}
    mov r4, r0
    and r2, r2, #0xff
    ldr r5, lit_text
    mov r1, #12
    mla r5, r2, r1, r5
    add r5, r5, #8
    mov r6, #0
    add r7, r0, #0x40
width_loop:
    cmp r4, r7
    bhs width_done
    mov r0, r4
    bl next_unit
    cmp r1, #0
    beq width_done
    mov r4, r0
    mov r0, r1
    mov r1, r5
    bl unit_width
    add r6, r6, r0
    b width_loop
width_done:
    mov r0, r6
    pop {r4, r5, r6, r7, pc}

@ stands in for strlen where the game takes 6 px a byte to centre a string:
@ r0 = string -> r0 = its width in units of 6 px, rounded up
six_pixels:
    push {r4, lr}
    mov r2, #1
    bl string_width
    add r0, r0, #5
    mov r1, #0x2a00
    add r1, r1, #0xab
    mul r2, r0, r1
    lsr r0, r2, #16
    pop {r4, pc}

@ the same where the game halves the result to count 12 px cells: rounded up to an even number
cell_bytes:
    push {r4, lr}
    bl six_pixels
    add r0, r0, #1
    bic r0, r0, #1
    pop {r4, pc}

@ the same for the frame around a placed keyword, with 3 px to spare: "bullying" is 36 px and stood on both edges
frame_bytes:
    push {r4, lr}
    mov r2, #1
    bl string_width
    add r0, r0, #8
    mov r1, #0x2a00
    add r1, r1, #0xab
    mul r2, r0, r1
    lsr r0, r2, #16
    add r0, r0, #1
    bic r0, r0, #1
    pop {r4, pc}

@ replaces the string drawing (02001ddc): r0 = text object, r1 = string (s32 x, y, z; char *text at +0xc; bytes at
@ +0x15, +0x17..+0x1b that go into each glyph's record), r2 = font slot (NNSG2dFont at +4), r3 and [sp] passed on.
@ A '>' is the engine's own code: the byte after it is pixels to skip.
draw_string:
    push {r3, r4, r5, r6, r7, r8, r9, r10, r11, lr}
    sub sp, sp, #0x28
    mov r10, r0
    mov r9, r1
    mov r11, r2
    ldr r6, [r9]
    ldr r7, [r9, #0xc]
    ldr r8, [sp, #0x50]
draw_loop:
    ldrb r0, [r7]
    cmp r0, #0x3e
    bne draw_unit
    ldrb r0, [r7, #1]
    add r6, r6, r0
    add r7, r7, #2
draw_unit:
    mov r0, r7
    bl next_unit
    movs r4, r1
    beq draw_done
    mov r7, r0
    str r6, [sp, #8]
    ldr r0, [r9, #4]
    str r0, [sp, #0xc]
    ldr r0, [r9, #8]
    str r0, [sp, #0x10]
    mov r0, #0
    str r0, [sp, #0x14]
    str r0, [sp, #0x18]
    str r0, [sp, #0x1c]
    strh r4, [sp, #0x18]
    ldrb r0, [r9, #0x15]
    strb r0, [sp, #0x1e]
    ldrb r0, [r9, #0x17]
    strb r0, [sp, #0x20]
    ldrb r0, [r9, #0x18]
    strb r0, [sp, #0x21]
    ldrb r0, [r9, #0x19]
    strb r0, [sp, #0x22]
    ldrb r0, [r9, #0x1a]
    strb r0, [sp, #0x23]
    ldrb r0, [r9, #0x1b]
    strb r0, [sp, #0x24]
    str r8, [sp]
    mov r0, r10
    add r1, sp, #8
    mov r2, r11
    ldr r3, [sp, #0x28]
    ldr r12, lit_draw_unit
    blx r12
    mov r0, r4
    add r1, r11, #4
    bl unit_width
    add r6, r6, r0
    b draw_loop
draw_done:
    add sp, sp, #0x28
    pop {r3, r4, r5, r6, r7, r8, r9, r10, r11, pc}

@ message preview (save slots): append character r1/r2 (r2 = 0 for a single byte) at r7 + r4
preview_put:
    strb r1, [r7, r4]
    add r4, r4, #1
    cmp r2, #0
    strbne r2, [r7, r4]
    addne r4, r4, #1
    bx lr

@ pop-up: the game sized the window by every line but the last. r9 = window (text at +0x18, width at +0x14), r0 = where
@ the last line starts in the text.
last_line:
    add r0, r9, r0
    add r0, r0, #0x18
    mov r2, #1
    bl string_width
    ldrsh r1, [r9, #0x14]
    cmp r1, r0
    strhlt r0, [r9, #0x14]
    ldr pc, lit_popup

@ name entry, "default": r0 = cells (u16 each; their number is at -2), r1 = string -> r0 = where the cursor goes
name_cells:
    push {r4, r5, lr}
    mov r4, r0
    mov r5, #0
    ldrsh r12, [r4, #-2]
cells_loop:
    cmp r5, r12
    bge cells_done
    ldrb r2, [r1], #1
    cmp r2, #0
    beq cells_done
    cmp r2, #0x81
    ldrbhs r3, [r1], #1
    orrhs r2, r2, r3, lsl #8
    add r3, r4, r5, lsl #1
    strh r2, [r3]
    add r5, r5, #1
    b cells_loop
cells_done:
    sub r12, r12, #1
    cmp r5, r12
    movgt r5, r12
    mov r0, r5
    pop {r4, r5, pc}

lit_text: .word 0x02084b80
lit_message: .word 0x020c05d4
lit_popup: .word 0x020089a0
lit_width: .word 0x02008044
lit_string_width: .word 0x020441b8
lit_draw_unit: .word 0x020015f8
