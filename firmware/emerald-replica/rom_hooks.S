/* Hooks for the PC's own in-memory copy of the cartridge image (never the console, never written to disk).
   They let the PC keep the emulated game on the console's schedule: which VBlanks found the game still working,
   where the shared random generator stood then, and the console's clock. Assembled by tools/build_replica_hooks.py,
   appended after the 16 MB image. Italian Emerald BPEI rev 0 addresses. */
.syntax unified
.cpu arm7tdmi
.thumb
.text
.equ BOX,0x0203cf80      /* unused by the game; on the console the resident lives here */
.equ WAITING,0           /* the game is in WaitForVBlank */
.equ HOLD,4              /* the console was still working at this VBlank: do not let the wait end */
.equ SKIP,8              /* extra time for the game: its VBlank, HBlank and VCount handlers do nothing */
.equ ANCHOR,12           /* on/off, generator state */
.equ BUSY,20             /* the console's game did not finish this frame */
.equ RTC,24
.equ GMAIN,0x030022c0

.global wait_hook,random_hook,vblank_hook,hblank_hook,vcount_hook,rtc_hook,flash_hook
.align 2
.thumb_func
wait_hook:
 ldr r2,=GMAIN
 ldrh r1,[r2,#28]
 movs r0,#1
 bics r1,r0
 strh r1,[r2,#28]
 ldr r3,=BOX
 str r0,[r3,#WAITING]
1: ldrh r1,[r2,#28]
 lsrs r1,r1,#1
 bcc 1b
 ldr r1,[r3,#HOLD]
 cmp r1,#0
 beq 2f
 movs r1,#0
 str r1,[r3,#HOLD]
 ldrh r1,[r2,#28]
 bics r1,r0
 strh r1,[r2,#28]
 b 1b
2: movs r1,#0
 str r1,[r3,#WAITING]
 bx lr

.align 2
.thumb_func
random_hook:
 /* The console took a VBlank with the generator in this state while the game was working: the game's next draw
    comes after that VBlank's own draws. Calls made by the VBlank handler itself (one, two in battle) pass: the game's
    interrupt dispatcher keeps VBlank off in IE while it runs. */
 ldr r3,=BOX
 ldr r0,[r3,#ANCHOR]
 cmp r0,#0
 beq 3f
 ldr r0,=0x04000200
 ldrh r0,[r0]
 lsrs r0,r0,#1
 bcc 3f
 ldr r2,=0x03005d80
 ldr r0,[r2]
 ldr r1,[r3,#ANCHOR+4]
 cmp r0,r1
 bne 3f
 ldr r2,=GMAIN
 ldr r1,[r2,#32]
1: ldr r0,[r2,#32]
 cmp r0,r1
 beq 1b
 movs r0,#0
 str r0,[r3,#ANCHOR]
3: ldr r2,=0x03005d80
 ldr r1,[r2]
 ldr r0,=0x41c64e6d
 muls r0,r1
 ldr r1,=0x6073
 adds r0,r0,r1
 str r0,[r2]
 ldr r2,=0x020249c0
 ldr r1,[r2]
 adds r1,#1
 str r1,[r2]
 lsrs r0,r0,#16
 bx lr

.align 2
.thumb_func
vblank_hook:
 ldr r0,=BOX
 ldr r0,[r0,#SKIP]
 cmp r0,#0
 bne skipped
 push {r4,lr}
 ldr r0,=0x030030fc
 ldrb r0,[r0]
 ldr r1,=0x08000741
 cmp r0,#0
 bx r1
.align 2
.thumb_func
hblank_hook:
 ldr r0,=BOX
 ldr r0,[r0,#SKIP]
 cmp r0,#0
 bne skipped
 push {r4,lr}
 ldr r4,=GMAIN
 ldr r0,[r4,#16]
 ldr r1,=0x0800081d
 cmp r0,#0
 bx r1
.align 2
.thumb_func
vcount_hook:
 ldr r0,=BOX
 ldr r0,[r0,#SKIP]
 cmp r0,#0
 bne skipped
 push {r4,lr}
 ldr r4,=GMAIN
 ldr r0,[r4,#20]
 ldr r1,=0x0800084d
 cmp r0,#0
 bx r1
skipped: bx lr

.align 2
.thumb_func
rtc_hook:
 /* RtcGetRawInfo(dest): the console's own last reading, copied from the mailbox */
 ldr r1,=BOX+RTC
 ldrh r2,[r1]
 strh r2,[r0]
 ldrh r2,[r1,#2]
 strh r2,[r0,#2]
 ldrh r2,[r1,#4]
 strh r2,[r0,#4]
 ldrh r2,[r1,#6]
 strh r2,[r0,#6]
 bx lr

.align 2
.thumb_func
flash_hook:
 /* ProgramFlashSectorAndVerify(sector, data): the console's flash chip takes seconds and the emulated one does not,
    so the game would go on, and change the picture, long before the console's. It waits here for the console's frame
    to end. Nothing is written: this copy's save memory is not a save. Returns 0, success. */
 ldr r2,=BOX
1: ldr r3,[r2,#BUSY]
 cmp r3,#0
 bne 1b
 movs r0,#0
 bx lr
.ltorg
