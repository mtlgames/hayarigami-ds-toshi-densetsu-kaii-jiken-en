@ Messages the build split over several pages, in the log and in the read flags. The game keeps (label, message number)
@ for both, and every page of a message has the same number: the log showed the first page again for each of them, and
@ the first page marked the whole message as read. Assembled after vwf.s. Notes: docs/re/text-engine.md.
@
@ The page end the build adds is `ff 08 04 00 <page number, 1..>`; a message's own is `ff 04 04 00`. A log entry's
@ label has the page number in its top byte, 0 for the last page (and for every message of one page).
@ Script context: +0xc offset of its label, +0x10 position from there.

@ instead of log_add (02015374) at the end of a page: r0 = label, r1 = number, r4 = context, already past the 0004
log_page:
    ldr r2, lit_script
    ldr r2, [r2]
    ldr r3, [r4, #0xc]
    add r2, r2, r3
    ldr r3, [r4, #0x10]
    add r2, r2, r3
    ldr r3, [r2, #-8]
    ldr r12, lit_page_end
    cmp r3, r12
    ldreq r3, [r2, #-4]
    orreq r0, r0, r3, lsl #24
    ldr pc, lit_log_add

@ instead of set_read (02019224) there: r0 = label, r1 = number, r2 = 1. Only the last page marks the message.
page_read:
    ldr r3, lit_script
    ldr r3, [r3]
    ldr r12, [r4, #0xc]
    add r3, r3, r12
    ldr r12, [r4, #0x10]
    add r3, r3, r12
    ldr r3, [r3, #-8]
    ldr r12, lit_page_end
    cmp r3, r12
    bxeq lr
    ldr pc, lit_set_read

@ r5 = context at a page's 0003. Another page of the same message after it: r0 = 1 and the context at its 0003.
@ Otherwise r0 = 0 and the context as it was.
page_next:
    push {r4, r6, r7, lr}
    ldr r6, [r5, #0x10]
    mov r7, #0
page_next_loop:
    mov r0, r5
    ldr r12, lit_command
    blx r12
    ldrh r1, [r0, #2]
    ldrb r2, [r0, #1]
    cmp r1, #3
    cmpeq r7, #1
    beq page_next_none
    mov r7, #1
    ldr r3, [r5, #0x10]
    add r3, r3, r2
    str r3, [r5, #0x10]
    cmp r1, #4
    bne page_next_loop
    cmp r2, #8
    moveq r0, #1
    popeq {r4, r6, r7, pc}
page_next_none:
    str r6, [r5, #0x10]
    mov r0, #0
    pop {r4, r6, r7, pc}

@ the log opens an entry, instead of message_at (02014648): r0 = context number (7), r1 = entry, r2 = message number
log_seek:
    push {r4, r5, r6, lr}
    lsr r4, r1, #24
    bic r1, r1, #0xff000000
    ldr r12, lit_message_at
    blx r12
    ldr r5, lit_context_7
log_seek_loop:
    subs r4, r4, #1
    beq log_seek_done
    bl page_next
    cmp r0, #0
    bne log_seek_loop
log_seek_done:
    pop {r4, r5, r6, pc}

@ the log goes back to the message on the screen: r0 = 7, r1 = label, r2 = message number. Its page is the last one
@ that starts before the main context's position.
log_present:
    push {r4, r5, r6, lr}
    ldr r12, lit_message_at
    blx r12
    ldr r5, lit_context_7
    ldr r4, lit_context_0
    ldr r0, [r4, #0xc]
    ldr r1, [r5, #0xc]
    cmp r0, r1
    popne {r4, r5, r6, pc}
    ldr r4, [r4, #0x10]
log_present_loop:
    ldr r6, [r5, #0x10]
    bl page_next
    cmp r0, #0
    beq log_present_done
    ldr r1, [r5, #0x10]
    cmp r1, r4
    blo log_present_loop
    str r6, [r5, #0x10]
log_present_done:
    pop {r4, r5, r6, pc}

lit_script: .word 0x020a27f8
lit_page_end: .word 0x000408ff
lit_log_add: .word 0x02015374
lit_set_read: .word 0x02019224
lit_command: .word 0x0200aa44
lit_message_at: .word 0x02014648
lit_context_0: .word 0x020a27fc
lit_context_7: .word 0x020a29a0
