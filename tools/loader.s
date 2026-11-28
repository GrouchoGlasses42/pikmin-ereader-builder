.syntax unified
.cpu arm7tdmi
.arm
.text
.global _start
.equ BASE, 0x08800000
.equ STATE, 0x08810000
_start:
    msr cpsr_c, #0xd3
    ldr sp, =0x03007f00
    mov r0, #0x04000000
    mov r1, #0
    ldr r9, =0x208
    strh r1, [r0, r9]
    strh r1, [r0, #0xba]
    strh r1, [r0, #0xc6]
    strh r1, [r0, #0xd2]
    strh r1, [r0, #0xde]
    ldr r9, =0x102
    strh r1, [r0, r9]
    ldr r9, =0x106
    strh r1, [r0, r9]
    ldr r9, =0x10a
    strh r1, [r0, r9]
    ldr r9, =0x10e
    strh r1, [r0, r9]
    mov r1, #0x80
    strh r1, [r0]
    bl .Lsave_init
    mov r0, #0x04000000
    // Mode 3 selector, independent of the game's tile and window setup.
    mov r1, #0
    str r1, [r0, #0x28]
    str r1, [r0, #0x2c]
    strh r1, [r0, #0x22]
    strh r1, [r0, #0x24]
    strh r1, [r0, #0x50]
    mov r1, #0x100
    strh r1, [r0, #0x20]
    strh r1, [r0, #0x26]
    ldr r1, =0x0403
    strh r1, [r0]
    mov r4, #0
    ldr r5, =0x3ff
.Lmenu_draw:
    ldr r0, =0x08fa4000
    mov r1, #0x06000000
    ldr r2, =76800
    bl .Lcopy
    bl .Lprogress_draw
    mov r7, r4
    mov r8, #8
    cmp r7, #10
    subge r7, r7, #10
    addge r8, r8, #120
    add r7, r7, r7, lsl #2
    mov r7, r7, lsl #1
    add r7, r7, #37
    rsb r7, r7, r7, lsl #4
    add r7, r8, r7, lsl #4
    mov r0, #0x06000000
    add r0, r0, r7, lsl #1
    ldr r3, =0x3fe0
    mov r2, #5
.Lcursor_row:
    mov r1, #5
.Lcursor_pixel:
    strh r3, [r0], #2
    subs r1, r1, #1
    bne .Lcursor_pixel
    add r0, r0, #480
    sub r0, r0, #10
    subs r2, r2, #1
    bne .Lcursor_row
.Lmenu_wait:
    mov r0, #0x04000000
.Lwait_visible:
    ldrh r1, [r0, #6]
    cmp r1, #160
    bhs .Lwait_visible
.Lwait_vblank:
    ldrh r1, [r0, #6]
    cmp r1, #160
    blo .Lwait_vblank
    add r0, r0, #0x100
    ldrh r1, [r0, #0x30]
    mvn r1, r1
    ldr r2, =0x3ff
    and r1, r1, r2
    bic r6, r1, r5
    mov r5, r1
    tst r6, #9
    bne .Llaunch
    tst r6, #0x40
    subne r4, r4, #1
    tst r6, #0x80
    addne r4, r4, #1
    tst r6, #0x30
    beq .Lbounds
    cmp r4, #10
    addlt r4, r4, #10
    subge r4, r4, #10
.Lbounds:
    cmp r4, #0
    movlt r4, #19
    cmp r4, #20
    movge r4, #0
    tst r6, #0xf0
    bne .Lmenu_draw
    b .Lmenu_wait
.Llaunch:
    mov r0, #0x04000000
    mov r1, #0x80
    strh r1, [r0]
    ldr r10, =STATE
    ldr r0, =0x61000
    mla r10, r4, r0, r10
restore:
    add r0, r10, #0x21000
    mov r1, #0x02000000
    mov r2, #0x40000
    bl .Lcopy
    bl .Lprogress_load
    add r0, r10, #0x19000
    mov r1, #0x03000000
    mov r2, #0x8000
    bl .Lcopy
    add r0, r10, #0x1000
    mov r1, #0x06000000
    mov r2, #0x18000
    bl .Lcopy
    add r0, r10, #0x800
    mov r1, #0x05000000
    mov r2, #0x400
    bl .Lcopy
    add r0, r10, #0xc00
    mov r1, #0x07000000
    mov r2, #0x400
    bl .Lcopy
    // Video registers except read-only VCOUNT and DISPSTAT flags.
    add r0, r10, #0x400
    mov r1, #0x04000000
    mov r2, #8
1:  ldrh r3, [r0, r2]
    strh r3, [r1, r2]
    add r2, r2, #2
    cmp r2, #0x56
    blo 1b
    ldrh r3, [r0, #4]
    bic r3, r3, #7
    strh r3, [r1, #4]
    // Enable sound before restoring its registers.
    mov r3, #0x80
    strh r3, [r1, #0x84]
    mov r2, #0x60
2:  ldrh r3, [r0, r2]
    strh r3, [r1, r2]
    add r2, r2, #2
    cmp r2, #0x84
    blo 2b
    ldrh r3, [r0, #0x88]
    strh r3, [r1, #0x88]
    // Restore DMA sources before starting sound DMA.
    mov r2, #0xb0
3:  ldrh r3, [r0, r2]
    strh r3, [r1, r2]
    add r2, r2, #2
    cmp r2, #0xe0
    blo 3b
    mov r2, #0x100
4:  ldrh r3, [r0, r2]
    strh r3, [r1, r2]
    add r2, r2, #2
    cmp r2, #0x110
    blo 4b
    ldr r9, =0x204
    ldrh r3, [r0, r9]
    ldr r9, =0x204
    strh r3, [r1, r9]
    ldr r9, =0x200
    ldrh r3, [r0, r9]
    ldr r9, =0x200
    strh r3, [r1, r9]
    mvn r3, #0
    ldr r9, =0x202
    strh r3, [r1, r9]
    ldrh r3, [r0]
    strh r3, [r1]
    // Restore the two exception stacks and status registers.
    msr cpsr_c, #0xd2
    ldr sp, [r10, #0xa8]
    ldr lr, [r10, #0xac]
    ldr r2, [r10, #0x120]
    msr spsr_cxsf, r2
    msr cpsr_c, #0xd3
    ldr sp, [r10, #0xc4]
    ldr r2, [r10, #0x60]
    msr spsr_cxsf, r2
    ldr lr, [r10, #0x5c]
    tst r2, #0x20
    subne lr, lr, #2
    subeq lr, lr, #4
    ldr r9, =0x208
    ldrh r3, [r0, r9]
    ldr r9, =0x208
    strh r3, [r1, r9]
    add r12, r10, #0x20
    ldmia r12, {r0-r14}^
    nop
    movs pc, lr
.Lcopy:
    ldr r3, [r0], #4
    str r3, [r1], #4
    subs r2, r2, #4
    bne .Lcopy
    bx lr
.ltorg

// SRAM layout: four-byte game/version identity, then 60 clear bytes at +16.
// Byte writes are required by the cartridge SRAM bus.
.Lsave_init:
    push {r0-r4, lr}
    ldr r0, =0x0e007000
    ldr r1, =BASE + 0x100c
    mov r2, #0
1:  ldrb r3, [r0, r2]
    ldrb r4, [r1, r2]
    cmp r3, r4
    bne 2f
    add r2, r2, #1
    cmp r2, #4
    blo 1b
    pop {r0-r4, pc}
2:  mov r3, #0
    mov r2, #16
3:  strb r3, [r0, r2]
    add r2, r2, #1
    cmp r2, #76
    blo 3b
    mov r2, #0
4:  ldrb r3, [r1, r2]
    strb r3, [r0, r2]
    add r2, r2, #1
    cmp r2, #4
    blo 4b
    pop {r0-r4, pc}

.Lprogress_load:
    push {r0-r8, lr}
    mov r8, #1
    b .Lprogress_common
.Lprogress_save:
    push {r0-r8, lr}
    mov r8, #0
.Lprogress_common:
    ldr r0, =BASE + 0x1000
    ldmia r0, {r4-r6}
    ldr r1, =0x0e007010
    mov r2, #0
1:  cmp r6, #1
    moveq r7, r2
    movne r7, r2, lsr #3
    and r3, r2, #7
    mov r0, #1
    mov r0, r0, lsl r3
    cmp r6, #1
    moveq r0, #1
    cmp r8, #0
    bne 3f
    ldrb r3, [r4, r7]
    and r3, r3, r0
    cmp r3, #0
    beq 5f
    ldrb r3, [r1, r2]
    cmp r3, #1
    movne r3, #1
    strbne r3, [r1, r2]
    b 5f
3:  ldrb r3, [r1, r2]
    cmp r3, #1
    bne 5f
    ldrb r3, [r4, r7]
    orr r3, r3, r0
    strb r3, [r4, r7]
    // Serialized mirror is always an eight-byte bitset.
    cmp r5, #0
    beq 5f
    mov r7, r2, lsr #3
    and r3, r2, #7
    mov r0, #1
    mov r0, r0, lsl r3
    ldrb r3, [r5, r7]
    orr r3, r3, r0
    strb r3, [r5, r7]
5:  add r2, r2, #1
    cmp r2, #60
    blo 1b
    pop {r0-r8, pc}

// Three dots per pack, left-to-right in level order; green means cleared.
.Lprogress_draw:
    push {r0-r8, lr}
    ldr r0, =0x0e007010
    mov r1, #0
    mov r2, #0
1:  mov r3, r2
    mov r4, #92
    cmp r3, #10
    subge r3, r3, #10
    addge r4, r4, #120
    add r3, r3, r3, lsl #2
    mov r3, r3, lsl #1
    add r3, r3, #37
    mov r5, #240
    mla r3, r5, r3, r4
    mov r4, #0x06000000
    add r4, r4, r3, lsl #1
    mov r5, #3
2:  ldrb r6, [r0, r1]
    cmp r6, #1
    ldreq r6, =0x3fe0
    ldrne r6, =0x294a
    mov r7, #3
3:  strh r6, [r4]
    strh r6, [r4, #2]
    strh r6, [r4, #4]
    add r4, r4, #480
    subs r7, r7, #1
    bne 3b
    sub r4, r4, #1440
    add r4, r4, #12
    add r1, r1, #1
    subs r5, r5, #1
    bne 2b
    add r2, r2, #1
    cmp r2, #20
    blo 1b
    pop {r0-r8, pc}
.ltorg

// Firmware VBlankIntrWait replacement. L+R+Select returns to the selector.
.org 0xc00
.thumb
.thumb_func
return_hook:
    push {r0-r3, lr}
    ldr r3, .Lsync_address
    bx r3
.Lsync_return:
    pop {r0-r3}
    pop {r3}
    mov lr, r3
    push {r0, r1}
    ldr r0, .Lkeys
    ldrh r0, [r0]
    ldr r1, .Lcombo
    tst r0, r1
    beq .Lreturn_menu
    pop {r0, r1}
    movs r2, #0
    svc #5
    bx lr
.Lreturn_menu:
    pop {r0, r1}
    ldr r3, .Lmenu_address
    bx r3
.align 2
.Lkeys: .word 0x04000130
.Lcombo: .word 0x304
.Lmenu_address: .word BASE
.Lsync_address: .word BASE + 0xd00
.org 0xd00
.arm
    bl .Lprogress_save
    ldr r3, =BASE + (.Lsync_return - _start) + 1
    bx r3
.ltorg
.org 0x1000
// Builder supplies native flags, serialized flags, representation, save ID.
    .word 0, 0, 0, 0
    .ascii "SRAM_V113"
