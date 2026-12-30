.syntax unified
.cpu arm7tdmi
.arm
.section .entry,"ax"
.global resident_entry,original_irq
resident_entry: b wrapper
original_irq: .word 0
/* Entered from the BIOS interrupt handler, which saved r0-r3, r12 and the return address ([sp,#20] is the
   interrupted pc + 4). Nothing runs before the game's own handler: HBlank, VCount, serial and timer interrupts go
   straight to it, and VBlank only after a flag is copied. */
wrapper:
 mov r12,#0x04000000
 ldr r12,[r12,#0x200]
 and r12,r12,r12,lsr #16
 tst r12,#1
 bne vblank
 cmp r12,#0x10
 beq timer1
 push {lr}
 ldr r3,original_irq
 mov lr,pc
 bx r3
 pop {lr}
 /* VBlank may have come after the comparison above and have been served by the game together with this interrupt.
    While the game's VBlank handler is running (this one interrupted it) VBlank is off in IE: then the outer call
    records it. What the game was doing is told by the interrupted address, the flag being already set. */
 mov r3,#0x04000000
 ldr r3,[r3,#0x200]
 tst r3,#1
 bxeq lr
 ldr r0,=0x030022e0
 ldr r0,[r0]
 ldr r1,=recorded
 ldr r1,[r1]
 cmp r0,r1
 bxeq lr
 ldr r0,[sp,#20]
 ldr r1,=0x080008ca
 sub r0,r0,r1
 cmp r0,#8
 /* bit 16: the generator before the handler was not seen */
 movls r0,#0x10000
 ldrhi r0,=0x10001
 ldr r1,=irq_intr
 str r0,[r1]
 b served
vblank:
 /* gMain.intrCheck: the game clears its VBlank bit only when it starts waiting for VBlank and its handler sets it
    again, so before the handler a clear bit means that the frame's work was done. The interrupted address does not
    tell: during the battle transition VBlank comes inside the game's HBlank handler. */
 ldr r0,=0x030022dc
 ldrh r0,[r0]
 ldr r1,=irq_intr
 /* and the random generator as the frame left it: the handler draws once or, in battle, twice */
 ldr r2,=0x03005d80
 ldr r2,[r2]
 stmia r1,{r0,r2}
 push {lr}
 ldr r3,original_irq
 mov lr, pc
 bx r3
 pop {lr}
served:
 ldr r0, original_irq
 ldr r1, =0x03002750
 cmp r0,r1
 bxne lr
 ldr r0,=__hot_load__
 ldr r1,=__hot_start__
 ldr r2,[r0]
 ldr r3,[r1]
 cmp r2,r3
 bne copy_hot
 ldr r2,=__hot_end__-4
 ldr r2,[r2]
 ldr r3,=0x354d4247
 cmp r2,r3
 beq ready
copy_hot:
 ldr r2,=__hot_end__
1: ldr r3,[r0],#4
 str r3,[r1],#4
 cmp r1,r2
 blo 1b
ready:
 /* Every VBlank is recorded, also those that come while the resident is working. */
 push {lr}
 bl record
 pop {lr}
 ldr r12,=tick
 b nested
/* Timer 1 is only ever enabled by the resident. Idle means: interrupted inside the game's WaitForVBlank loop
   (0x080008c6-0x080008ce: Emerald spins on gMain.intrCheck instead of halting in the BIOS) with the VBlank flag
   still clear, i.e. the frame's work is done and the game waits for the next VBlank. */
timer1:
 mov r1,#0x04000000
 add r1,r1,#0x200
 mov r0,#0x10
 strh r0,[r1,#2]
 ldr r0,[sp,#20]
 ldr r1,=0x080008ca
 sub r2,r0,r1
 cmp r2,#8
 bxhi lr
 /* No VBlank since the last tick: the frame's work is done and the game waits for the next one. */
 ldr r0,=0x030022e0
 ldr r0,[r0]
 ldr r1,=last_vblank
 ldr r1,[r1]
 cmp r0,r1
 bxne lr
 ldr r12,=idle
/* Runs r12 in system mode on the interrupted context's stack with interrupts enabled, so the game's interrupts are
   serviced (through this wrapper and the game handler) while the resident works. Never re-entered. */
nested:
 ldr r0,=in_work
 ldr r1,[r0]
 cmp r1,#0
 beq 3f
 ldr r0,=tick
 cmp r12,r0
 ldreq r0,=tick_owed
 moveq r1,#1
 streq r1,[r0]
 cmp r1,#0
3:
 bxne lr
 mov r1,#1
 str r1,[r0]
 mrs r0,spsr
 push {r0,lr}
 mrs r0,cpsr
 bic r0,r0,#0xdf
 orr r0,r0,#0x1f
 msr cpsr_c,r0
 push {lr}
 mov lr,pc
 bx r12
 pop {lr}
 mrs r0,cpsr
 orr r0,r0,#0x80
 msr cpsr_c,r0
 bic r0,r0,#0x1f
 orr r0,r0,#0x12
 msr cpsr_c,r0
 pop {r0,lr}
 msr spsr_fsxc,r0
 ldr r0,=in_work
 mov r1,#0
 str r1,[r0]
 bx lr
.ltorg
