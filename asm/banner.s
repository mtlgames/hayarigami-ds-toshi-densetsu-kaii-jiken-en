@ The F.O.A.F. File banner (command 0579) kept 30 letters of its text: the record's next byte is a colour. The whole
@ text now stands in banner_text, one line for each of the 8 records. Notes: docs/re/text-engine.md.

@ instead of `bl strlen` in the function that raises a banner (0200a3e4): r0 = r7 = text, r8 = record
banner_keep:
    ldr r1, lit_banner_text
    add r1, r1, r8, lsl #6
    mov r2, #63
banner_copy:
    ldrb r3, [r0], #1
    strb r3, [r1], #1
    cmp r3, #0
    beq banner_kept
    subs r2, r2, #1
    bne banner_copy
    strb r2, [r1]               @ 63 letters at most
banner_kept:
    mov r0, r7
    ldr pc, lit_banner_len

@ instead of `bl 0x2007e40`, which draws a banner (0200a318): r3 = r5 = record, its text first
banner_draw:
    push {r0, r1, r2, r4}
    ldr r0, lit_banner_records  @ 0x4e bytes each
    ldr r1, lit_banner_text
banner_find:
    cmp r0, r5
    addne r0, r0, #0x4e
    addne r1, r1, #64
    bne banner_find
    mov r2, #0
banner_same:                    @ a record that came from a save has no text here: draw its own
    ldrb r0, [r5, r2]
    cmp r0, #0
    beq banner_go               @ the record holds it all, or its first 30 letters are the same
    ldrb r4, [r1, r2]
    cmp r0, r4
    bne banner_go
    add r2, r2, #1
    cmp r2, #30
    blt banner_same
    mov r3, r1
banner_go:
    pop {r0, r1, r2, r4}
    ldr pc, lit_banner_draw
lit_banner_text: .word banner_text
lit_banner_len: .word 0x02059ac0
lit_banner_draw: .word 0x02007e40
lit_banner_records: .word 0x020a2350
banner_text:
    .space 512
