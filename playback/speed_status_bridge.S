.syntax unified
.cpu cortex-m3
.thumb
.text
.global playback_speed_status_bridge
.type playback_speed_status_bridge,%function
.thumb_func
playback_speed_status_bridge:
    push {r0-r3,r12,lr}
    mrs r0,APSR
    push {r0,r4}
    ldr r0,[r7,#12]
    movw    r12, #:lower16:playback_speed_owns
    movt    r12, #:upper16:playback_speed_owns
    blx     r12
    cbz r0,native
    pop {r0,r4}
    msr APSR_nzcvq,r0
    pop {r0-r3,r12,lr}
    .align 2
    ldr pc,[pc,#0]
    .word 0x030695e9
native:
    pop {r0,r4}
    msr APSR_nzcvq,r0
    pop {r0-r3,r12,lr}
    .align 2
    ldr pc,[pc,#0]
    .word 0x030697e3
.size playback_speed_status_bridge,.-playback_speed_status_bridge
