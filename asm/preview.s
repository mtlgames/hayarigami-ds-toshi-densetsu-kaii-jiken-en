@ The save list's preview of a message holds 36 letters and stopped in the middle of a word. It now ends after its last
@ whole word. Assembled after log.s. Notes: docs/re/text-engine.md.

@ instead of `add sp, sp, #0xa0` where the buffer is full (02015d94): r7 = buffer, r4 = letters in it, r5 = the last
@ character read from the script, whose letters are stored inverted
preview_end:
    ldrb r0, [r5, #1]
    cmp r0, #0xdf               @ a space: the word is whole
    cmpne r0, #0xff             @ a command
    cmpne r0, #0                @ the padding in front of one
    beq preview_out
    mov r1, r4
preview_back:
    subs r1, r1, #1
    ble preview_out             @ one long word: as it is
    ldrb r0, [r7, r1]
    cmp r0, #0x20
    bne preview_back
    mov r0, #0
preview_wipe:
    strb r0, [r7, r1]
    add r1, r1, #1
    cmp r1, r4
    blt preview_wipe
preview_out:
    add sp, sp, #0xa0
    bx lr
