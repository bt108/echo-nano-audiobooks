.syntax unified
.thumb
.section .text
.global browser_sort_native_count
.thumb_func
browser_sort_native_count:
    push {r4,r5,r6,lr}
    mov r4,r1
    .align 2
    ldr pc,[pc,#0]
    .word 0x03079753
.global browser_sort_select_bridge
.thumb_func
browser_sort_select_bridge:
    mov r0,r4
    bl browser_sort_select
    cmp r0,#0
    beq 1f
    cmp r0,#2
    beq 2f
    ldrb.w r5,[r4,#78]
    .align 2
    ldr pc,[pc,#0]
    .word 0x0307acfd
1:  .align 2
    ldr pc,[pc,#0]
    .word 0x0307af41

2:  .align 2
    ldr pc,[pc,#0]
    .word 0x0307b077

/* Same frame and continuations as the resident navigation_event_bridge.
 * browser_book_event runs cold preparation before the resident dispatcher. */
.global browser_book_event_bridge
.thumb_func
browser_book_event_bridge:
    push {r0-r3,r12,lr}
    ldr r0,[sp,#56]
    bl browser_book_event
    cmp r0,#0
    beq 3f
    subs r4,r0,#1
    pop {r0-r3,r12,lr}
    .align 2
    ldr pc,[pc,#0]
    .word 0x0307b759
3:  pop {r0-r3,r12,lr}
    ldr r0,[sp,#32]
    ldr r10,=0x0300d164
    .align 2
    ldr pc,[pc,#0]
    .word 0x0307b321
