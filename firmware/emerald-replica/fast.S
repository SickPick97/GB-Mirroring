.syntax unified
.cpu arm7tdmi
.arm
.text
/* Unrolled sender: low/data then rising edge. Return clock low. (Same waveform as emerald-stream 0.13.0-0.16.0.) */
.global sd_send_fast
.type sd_send_fast, %function
sd_send_fast:
 push {r4,r5,lr}
 ldr r2, =0x04000134
 ldr r3, =0x8030
 cmp r1, #0
 beq 3f
1: ldrh r4, [r0], #2
 mov r5,#4
2:
 .irp bit,15,14,13,12
 mov r12, r3
 tst r4, #(1 << \bit)
 orrne r12, r12, #2
 strh r12, [r2]
 orr r12, r12, #1
 strh r12, [r2]
 .endr
 lsl r4,r4,#4
 subs r5,r5,#1
 bne 2b
 subs r1, r1, #1
 bne 1b
 strh r3, [r2]
3: pop {r4,r5,lr}
 bx lr
 .ltorg

/* r0=halfwords, r1=count: CRC-32 (reflected, poly 0xedb88320) of the little-endian halfwords, four bits a step. */
.global crc32_arm
.type crc32_arm, %function
crc32_arm:
 push {r4,lr}
 mvn r2,#0
 adr r3,crc_nibbles
 subs r1,r1,#0
 beq 2f
1:
 ldrh r4,[r0],#2
 eor r2,r2,r4
 .rept 4
 and r4,r2,#15
 ldr r4,[r3,r4,lsl #2]
 eor r2,r4,r2,lsr #4
 .endr
 subs r1,r1,#1
 bne 1b
2:
 mvn r0,r2
 pop {r4,lr}
 bx lr
crc_nibbles:
 .word 0,0x1db71064,0x3b6e20c8,0x26d930ac,0x76dc4190,0x6b6b51f4,0x4db26158,0x5005713c
 .word 0xedb88320,0xf00f9344,0xd6d6a3e8,0xcb61b38c,0x9b64c2b0,0x86d3d2d4,0xa00ae278,0xbdbdf21c

/* r0=words, r1=groups of eight: 32-bit content hash of a page. The PC computes the same (native/replica/replica.c). */
.global page_hash
.type page_hash, %function
page_hash:
 push {r4-r11,lr}
 mov r2,#0
 mov r3,#0
 ldr lr,=0x9e3779b1
1:
 ldmia r0!,{r4-r11}
 .irp reg,r4,r5,r6,r7,r8,r9,r10,r11
 eor r2,r2,\reg
 mul r2,lr,r2
 add r3,\reg,r3,ror #25
 .endr
 eor r2,r2,r2,lsr #15
 add r3,r3,r3,lsl #7
 subs r1,r1,#1
 bne 1b
 mul r1,lr,r3
 eor r0,r2,r1
 pop {r4-r11,lr}
 bx lr
.ltorg
